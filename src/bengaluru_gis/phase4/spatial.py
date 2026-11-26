"""Fixed-origin aggregation, coastline and margin diagnostics, and descriptive hotspots."""

from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.windows import Window
from scipy.ndimage import convolve
from shapely.geometry import box

from ..recovery.common import Study
from ..validation.raster import pixel_center_mask
from .common import CAVEAT, FAMILIES, YEARS, finish, linked, run_dir, verify
from .core import (
    AREA,
    CODES,
    FAMILY_MASK,
    STRATA,
    _source_files,
    indicators,
    score_stratum,
    settings_config,
)
from .integrity import tile_window, validate_source

COMPASS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
EVENT_NAMES = ("built_old", "built_new", "gain", "loss", "persistence", "change")


def sector(x, y, cx, cy):
    azimuth = np.degrees(np.arctan2(x - cx, y - cy))
    return (np.floor((azimuth + 22.5) / 45).astype("int32") % 8).astype("uint8")


def labels_for_cells(transform, shape, spacing):
    py = transform.f + (np.arange(shape[0]) + 0.5) * transform.e
    px = transform.c + (np.arange(shape[1]) + 0.5) * transform.a
    return np.stack(
        np.broadcast_arrays(
            (px // spacing).astype("int32")[None, :], (py // spacing).astype("int32")[:, None]
        ),
        axis=-1,
    )


def metrics(values, valid, category):
    result = {"valid": valid, "exact_transition_agreement": (category == 1) | (category == 2)}
    for fam, (old, new) in zip(FAMILIES, (values[:2], values[2:]), strict=True):
        result.update(
            {f"{fam}_{name}": valid & event for name, event in indicators(old, new).items()}
        )
    return result


def aggregate_cells(indices, inside, raw_data):
    cells, inv = np.unique(indices[inside], axis=0, return_inverse=True)
    sizes = np.bincount(inv, minlength=len(cells))
    packed = {"bbmp_centers": sizes}
    for key, layer in raw_data.items():
        packed[key] = np.bincount(
            inv, weights=layer[inside].astype("uint8"), minlength=len(cells)
        ).astype("int64")
    return cells, packed


def edge(array, cls):
    """Four-neighbour class boundary only where both adjacent centres are valid."""
    chosen = array == cls
    valid = array != 0
    edge_flags = np.zeros(array.shape, dtype=bool)
    vertical = (chosen[:-1] != chosen[1:]) & valid[:-1] & valid[1:]
    horizon = (chosen[:, :-1] != chosen[:, 1:]) & valid[:, :-1] & valid[:, 1:]
    edge_flags[:-1] |= vertical
    edge_flags[1:] |= vertical
    edge_flags[:, :-1] |= horizon
    edge_flags[:, 1:] |= horizon
    return edge_flags


def mixed_vegetation(array):
    box9 = np.ones((3, 3), dtype="uint8")
    veg = convolve((array == 2).astype("uint8"), box9, mode="constant")
    other = convolve(((array != 0) & (array != 2)).astype("uint8"), box9, mode="constant")
    return (veg > 0) & (other > 0)


def _write_geopackage(path, frames, study, chosen):
    temp = path.with_suffix(".partial.gpkg")
    temp.unlink(missing_ok=True)
    for name, table, spacing in (
        ("grid_500m", frames[500], 500),
        ("blocks_2km", frames[2000], 2000),
        ("descriptive_hotspots_500m", chosen, 500),
    ):
        if table.empty:
            continue
        ids = list(zip(table.grid_col, table.grid_north, strict=True))
        geoms = [
            box(
                int(x) * spacing, int(y) * spacing, int(x + 1) * spacing, int(y + 1) * spacing
            ).intersection(study.polygon)
            for x, y in ids
        ]
        gdf = gpd.GeoDataFrame(table, geometry=geoms, crs=study.grid.crs)
        gdf.to_file(temp, layer=name, driver="GPKG", engine="pyogrio")
        confirmation = gpd.read_file(temp, layer=name)
        if (
            len(confirmation) != len(table)
            or confirmation.crs.to_epsg() != 32643
            or confirmation.geometry.is_empty.any()
        ):
            raise ValueError(f"Geopackage validation failed for {name}")
    temp.replace(path)


def analyze(settings, integrity_path, changes_path):
    gate = validate_source(settings, integrity_path)
    change = verify(settings, changes_path, "change")
    cfg_path, cfg = settings_config(settings)
    inputs = [integrity_path, changes_path, cfg_path]
    root = run_dir(settings, "spatial", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify(settings, root / "manifest.json", "spatial")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)
    study = Study.load(settings, full_hash=False)
    transform = Affine(*gate["details"]["affine"])
    centroid = study.polygon.centroid
    records = defaultdict(Counter)
    rays = defaultdict(Counter)
    discord = defaultdict(Counter)
    transitions = defaultdict(Counter)
    with ExitStack() as s:
        sources = [s.enter_context(rasterio.open(f)) for f in _source_files(settings, gate)]
        scores = [
            s.enter_context(rasterio.open(f)) for f in _source_files(settings, gate, scores=True)
        ]
        maps = {
            k: s.enter_context(rasterio.open(linked(settings, change, k + ".tif")))
            for k in (
                "mask_A",
                "mask_B",
                "mask_C",
                "transition_agreement",
                "alphaearth_transition",
                "sentinel_transition",
            )
        }
        for tile in sorted(study.phase1.tiles.values(), key=lambda a: a.id):
            w = tile_window(study, tile, transform)
            affine = tile.transform(study.grid)
            inside = pixel_center_mask(study.polygon, tile, study.grid)
            if not inside.any():
                continue
            halo = Window(w.col_off - 1, w.row_off - 1, w.width + 2, w.height + 2)
            surround = [im.read(1, window=halo, boundless=True, fill_value=0) for im in sources]
            values = [v[1:-1, 1:-1] for v in surround]
            arr_scores = [im.read(1, window=w) for im in scores]
            masks = {k: maps["mask_" + k].read(1, window=w) == 1 for k in ("A", "B", "C")}
            pair = masks["C"]
            code = maps["transition_agreement"].read(1, window=w)
            channels = metrics(values, pair, code)
            transition_tiles = {f: maps[f"{f}_transition"].read(1, window=w) for f in FAMILIES}
            for sp in (500, 2000):
                ix = labels_for_cells(affine, inside.shape, sp)
                cells, d = aggregate_cells(
                    ix, inside, channels | {"valid_A": masks["A"], "valid_B": masks["B"]}
                )
                for i, (x, y) in enumerate(cells):
                    records[sp, int(x), int(y)].update({key: int(col[i]) for key, col in d.items()})
                if sp == 2000:
                    for x, y in cells:
                        use = (ix[:, :, 0] == x) & (ix[:, :, 1] == y) & pair
                        for fam in FAMILIES:
                            values_change = transition_tiles[fam][use]
                            for this, n in enumerate(np.bincount(values_change, minlength=45)):
                                if this in CODES and n:
                                    transitions[study.blocks[int(x), int(y)].identifier, fam][
                                        this
                                    ] += int(n)
            xs = affine.c + (np.arange(inside.shape[1]) + 0.5) * affine.a
            ys = affine.f + (np.arange(inside.shape[0]) + 0.5) * affine.e
            directions = sector(xs[None, :], ys[:, None], centroid.x, centroid.y)
            radius = np.digitize(
                np.hypot(xs[None, :] - centroid.x, ys[:, None] - centroid.y) / 1000,
                cfg["radial_edges_km"],
            )
            for f, (a, b) in zip(FAMILIES, (values[:2], values[2:]), strict=True):
                events = indicators(a, b)
                for scope, mask in (("common", pair), ("own", masks[FAMILY_MASK[f]])):
                    for axes, names in (
                        (directions, COMPASS),
                        (radius, ("0–5 km", "5–10 km", "10–15 km", "15+ km")),
                    ):
                        for i, name in enumerate(names):
                            selected = mask & (axes == i)
                            rays[f, scope, name].update(
                                valid=int(selected.sum()),
                                **{k: int((selected & v).sum()) for k, v in events.items()},
                            )
            changes = (values[0] != values[1]) | (values[2] != values[3])
            for i, year in enumerate(YEARS):
                left, right = values[i], values[i + 2]
                disagreement = left != right
                category = {
                    "all_common": pair,
                    "bare_predicted_by_either": (left == 4) | (right == 4),
                    "built_margin_either": (edge(surround[i], 1) | edge(surround[i + 2], 1))[
                        1:-1, 1:-1
                    ],
                    "water_edge_either": (edge(surround[i], 3) | edge(surround[i + 2], 3))[
                        1:-1, 1:-1
                    ],
                    "vegetation_mixed_neighborhood_either": (
                        mixed_vegetation(surround[i]) | mixed_vegetation(surround[i + 2])
                    )[1:-1, 1:-1],
                    "either_family_temporally_changed": changes,
                    "both_families_temporally_stable": ~changes,
                }
                levels = score_stratum(
                    np.minimum(arr_scores[i], arr_scores[i + 2]), cfg["score_cutpoints"]
                )
                category.update(
                    {stratum + "_minimum_score": levels == k for k, stratum in enumerate(STRATA)}
                )
                for condition, eligible in category.items():
                    supported = pair & eligible
                    discord[year, condition].update(
                        valid=int(supported.sum()), different=int((supported & disagreement).sum())
                    )
    outfiles = []
    frames = {}
    hot = []
    hotspots = []
    for sp in (500, 2000):
        selected = [
            {"grid_col": x, "grid_north": y, "nominal_centers": (sp // 10) ** 2, **c}
            for (s, x, y), c in sorted(records.items())
            if s == sp
        ]
        frame = pd.DataFrame(selected)
        frame["missing_inside_footprint"] = frame.bbmp_centers - frame.valid
        frame["outside_footprint"] = frame.nominal_centers - frame.bbmp_centers
        frame["valid_fraction_nominal"] = frame.valid / frame.nominal_centers
        frame["valid_km2"] = frame.valid * AREA
        if sp == 2000:
            frame["block_id"] = [
                study.blocks[x, y].identifier
                for x, y in zip(frame.grid_col, frame.grid_north, strict=True)
            ]
            frame["frozen_partition"] = [
                study.blocks[x, y].split
                for x, y in zip(frame.grid_col, frame.grid_north, strict=True)
            ]
        frame["transition_agreement_rate"] = frame.exact_transition_agreement / frame.valid.replace(
            0, np.nan
        )
        for f in FAMILIES:
            frame[f"{f}_net"] = frame[f"{f}_gain"] - frame[f"{f}_loss"]
            for name in ("gain", "change"):
                frame[f"{f}_{name}_fraction"] = frame[f"{f}_{name}"] / frame.valid.replace(
                    0, np.nan
                )
            enough = frame.valid_fraction_nominal >= cfg["hotspot_minimum_cell_coverage"]
            metric = frame[f"{f}_gain_fraction"]
            for threshold in cfg["hotspot_sensitivity_gain_fractions"]:
                matches = enough & (metric >= threshold)
                hot.append(
                    {
                        "cell_size_m": sp,
                        "family": f,
                        "threshold_gain_fraction": threshold,
                        "eligible_units": int(enough.sum()),
                        "hotspots": int(matches.sum()),
                        "total_hotspot_valid_pixels": int(frame.loc[matches, "valid"].sum()),
                        "total_hotspot_gain_pixels": int(frame.loc[matches, f"{f}_gain"].sum()),
                    }
                )
            frame[f"{f}_hotspot"] = (
                enough & (metric >= cfg["hotspot_primary_gain_fraction"])
            ).astype("uint8")
        if sp == 500:
            hotspots = frame[frame.alphaearth_hotspot.eq(1) | frame.sentinel_hotspot.eq(1)].copy()
        if frame.valid.sum() != change["details"]["masks"]["C"]:
            raise ValueError("Spatial aggregation does not conserve common centers")
        frame["scientific_wording"] = CAVEAT
        frames[sp] = frame
        out = root / f"grid_{sp}m.csv"
        frame.to_csv(out, index=False)
        outfiles.append(out)
    gpkg = root / "spatial_summary.gpkg"
    _write_geopackage(gpkg, frames, study, hotspots)
    outfiles.append(gpkg)
    directional = pd.DataFrame(
        [
            {"family": f, "population": m, "sector_or_radius": sector_name, **row}
            for (f, m, sector_name), row in rays.items()
        ]
    )
    directional["net"] = directional.gain - directional.loss
    for name in ("gain", "loss", "net", "valid"):
        directional[name + "_km2"] = directional[name] * AREA
    for name, table in {
        "directional_summary.csv": directional,
        "hotspot_sensitivity.csv": pd.DataFrame(hot),
        "disagreement_diagnostics.csv": pd.DataFrame(
            [
                {
                    "year": y,
                    "condition": k,
                    **tot,
                    "fraction_different": tot["different"] / tot["valid"] if tot["valid"] else None,
                }
                for (y, k), tot in discord.items()
            ]
        ),
        "transition_by_block.csv": pd.DataFrame(
            [
                {"block_id": key, "family": f, "transition": code, "pixels": n}
                for (key, f), count in transitions.items()
                for code, n in count.items()
            ]
        ),
    }.items():
        path = root / name
        table.assign(scientific_wording=CAVEAT).to_csv(path, index=False)
        outfiles.append(path)
    return finish(
        settings,
        root,
        "spatial",
        inputs,
        outfiles,
        {
            "centroid_projected": [centroid.x, centroid.y],
            "units": {str(k): len(table) for k, table in frames.items()},
            "hotspot_rule": "500 m gain fraction ≥ 0.20, common valid support ≥ 0.50 of nominal cell",
            "primary_hotspots": {f: int(frames[500][f + "_hotspot"].sum()) for f in FAMILIES},
            "sector_rule": "clockwise from UTM grid north, centered at multiples of 45°",
            "spatial_inference": "descriptive thresholds; no statistical significance or causality claimed",
        },
    )
