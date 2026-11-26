"""Exact windowed transition analysis and atomic, restartable GIS export."""

import os
from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import sha256
from itertools import product
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import rasterio
from affine import Affine

from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from ..sampling.inputs import read_json
from ..validation.raster import pixel_center_mask
from .common import CAVEAT, FAMILIES, NAMES, YEARS, finish, run_dir, verify
from .integrity import tile_window, validate_source

CONFIG = "configs/phase4_proxy_change_v1.json"
CLASSES = (1, 2, 3, 4)
CODES = tuple(10 * a + b for a in CLASSES for b in CLASSES)
SLICES = ("own", "common")
MAPS = ("A", "B", "C")
FAMILY_MASK = dict(zip(FAMILIES, MAPS[:2], strict=True))
JOINT = {
    1: "Same stable class",
    2: "Same change",
    3: "Both change, different transitions",
    4: "Only AlphaEarth changes",
    5: "Only Sentinel-2 changes",
    6: "Both stable, different classes",
}
EVENT = {1: "Neither", 2: "Both", 3: "AlphaEarth only", 4: "Sentinel-2 only"}
STRATA = ("low", "intermediate", "high")
AREA = 0.0001


def settings_config(settings):
    path = settings.local(CONFIG)
    cfg = read_json(path)
    if (
        cfg["analysis"] != "bbmp_proxy_change_v1"
        or tuple(cfg["years"]) != YEARS
        or cfg["protocol"] != "bbmp_auto_proxy_v1"
        or cfg["patch_connectivity"] != 4
        or len(cfg["score_cutpoints"]) != 2
        or sorted(set(cfg["score_cutpoints"])) != cfg["score_cutpoints"]
    ):
        raise ValueError("Unexpected Phase 4 configuration")
    return path, cfg


def populations(values):
    a0, a1, s0, s1 = values
    a = (a0 > 0) & (a1 > 0)
    b = (s0 > 0) & (s1 > 0)
    return {"A": a, "B": b, "C": a & b}


def encode(old, new, mask):
    return np.where(mask, 10 * old + new, 0).astype("uint8")


def histogram(codes):
    return np.bincount(codes.ravel(), minlength=45)[list(CODES)].reshape(4, 4).astype("int64")


def indicators(old, new):
    return {
        "gain": (old != 1) & (new == 1),
        "loss": (old == 1) & (new != 1),
        "change": old != new,
        "built_old": old == 1,
        "built_new": new == 1,
        "persistence": (old == 1) & (new == 1),
    }


def joint_categories(left, right, mask):
    l_change = left // 10 != left % 10
    r_change = right // 10 != right % 10
    same = left == right
    code = np.select(
        [
            ~l_change & ~r_change & same,
            l_change & r_change & same,
            l_change & r_change & ~same,
            l_change & ~r_change,
            ~l_change & r_change,
            ~l_change & ~r_change & ~same,
        ],
        [1, 2, 3, 4, 5, 6],
        default=0,
    )
    if not np.all(code[mask] > 0):
        raise ValueError("Incomplete joint transition state")
    return np.where(mask, code, 0).astype("uint8")


def event_categories(left, right, mask):
    return np.where(mask, np.select([left & right, left, right], [2, 3, 4], default=1), 0).astype(
        "uint8"
    )


def overlap(counts):
    both = int(counts[2])
    a = int(counts[3])
    b = int(counts[4])
    union = both + a + b
    return {
        "intersection": both,
        "union": union,
        "alphaearth_only": a,
        "sentinel_only": b,
        "neither": int(counts[1]),
        "iou": both / union if union else None,
        "dice": 2 * both / (2 * both + a + b) if union else None,
    }


def score_stratum(scores, cutpoints):
    return np.digitize(scores, cutpoints).astype("uint8")


def specifications():
    specs = {
        f"mask_{m}": (255, {0: "Excluded inside BBMP", 1: "Valid temporal support"}) for m in MAPS
    }
    specs["invalid_footprint"] = (
        255,
        {
            "bits": ["2019 AlphaEarth", "2024 AlphaEarth", "2019 Sentinel", "2024 Sentinel"],
            "0": "All four valid",
        },
    )
    for fam in FAMILIES:
        specs[f"{fam}_transition"] = (0, {c: f"{NAMES[c // 10]} → {NAMES[c % 10]}" for c in CODES})
        for name in ("gain", "loss", "change"):
            specs[f"{fam}_{name}"] = (255, {0: f"No {name}", 1: f"Predicted {name}"})
    specs.update(
        transition_agreement=(0, JOINT), gain_agreement=(0, EVENT), loss_agreement=(0, EVENT)
    )
    for year in YEARS:
        specs[f"class_disagreement_{year}"] = (255, {0: "Same class", 1: "Different class"})
    return specs


def layers(values, inside):
    a0, a1, s0, s1 = values
    masks = populations(values)
    result = {f"mask_{m}": np.where(inside, mask, 255).astype("uint8") for m, mask in masks.items()}
    bits = sum(((v == 0).astype("uint8") << i) for i, v in enumerate(values))
    result["invalid_footprint"] = np.where(inside, bits, 255).astype("uint8")
    events = {}
    for fam, (old, new) in zip(FAMILIES, ((a0, a1), (s0, s1)), strict=True):
        domain = masks[FAMILY_MASK[fam]]
        result[f"{fam}_transition"] = encode(old, new, domain)
        events[fam] = indicators(old, new)
        for name in ("gain", "loss", "change"):
            result[f"{fam}_{name}"] = np.where(domain, events[fam][name], 255).astype("uint8")
    c = masks["C"]
    result["transition_agreement"] = joint_categories(
        result["alphaearth_transition"], result["sentinel_transition"], c
    )
    for name in ("gain", "loss"):
        result[f"{name}_agreement"] = event_categories(
            events["alphaearth"][name], events["sentinel"][name], c
        )
    for year, old, new in ((2019, a0, s0), (2024, a1, s1)):
        paired = (old > 0) & (new > 0)
        result[f"class_disagreement_{year}"] = np.where(paired, old != new, 255).astype("uint8")
    return result


def frame_records(matrices):
    transitions = []
    classes = []
    gains = []
    composition = []
    for (fam, scope), matrix in matrices.items():
        row = matrix.sum(1)
        col = matrix.sum(0)
        pop = int(matrix.sum())
        area = pop * AREA
        for code in CLASSES:
            i = code - 1
            gain = int(col[i] - matrix[i, i])
            loss = int(row[i] - matrix[i, i])
            net = gain - loss
            assert net == int(col[i] - row[i])
            classes.append(
                {
                    "family": fam,
                    "population": scope,
                    "class_code": code,
                    "class_name": NAMES[code],
                    "valid_pixels": pop,
                    "valid_km2": area,
                    "pixels_2019": int(row[i]),
                    "pixels_2024": int(col[i]),
                    "km2_2019": row[i] * AREA,
                    "km2_2024": col[i] * AREA,
                    "fraction_2019": row[i] / pop if pop else None,
                    "fraction_2024": col[i] / pop if pop else None,
                    "gain_pixels": gain,
                    "gain_km2": gain * AREA,
                    "loss_pixels": loss,
                    "loss_km2": loss * AREA,
                    "persistence_pixels": int(matrix[i, i]),
                    "persistence_km2": matrix[i, i] * AREA,
                    "net_pixels": net,
                    "net_km2": net * AREA,
                }
            )
            if code == 1:
                gains.append(
                    {
                        **classes[-1],
                        "gross_turnover_pixels": gain + loss,
                        "gross_turnover_km2": (gain + loss) * AREA,
                        "relative_net_change": net / row[i] if row[i] else None,
                        "net_km2_per_year": net * AREA / 5,
                        "compounded_rate_per_year": (col[i] / row[i]) ** (0.2) - 1
                        if row[i] and col[i]
                        else None,
                    }
                )
                for origin in (2, 3, 4):
                    n = int(matrix[origin - 1, 0])
                    composition.append(
                        {
                            "family": fam,
                            "population": scope,
                            "source": NAMES[origin],
                            "pixels": n,
                            "km2": n * AREA,
                            "share_of_built_gain": n / gain if gain else None,
                        }
                    )
            for dest in CLASSES:
                n = int(matrix[i, dest - 1])
                transitions.append(
                    {
                        "family": fam,
                        "population": scope,
                        "source_code": code,
                        "destination_code": dest,
                        "source": NAMES[code],
                        "destination": NAMES[dest],
                        "pixels": n,
                        "km2": n * AREA,
                        "pct_2019_source": 100 * n / row[i] if row[i] else None,
                        "pct_valid": 100 * n / pop if pop else None,
                    }
                )
        if int((col - row).sum()) != 0:
            raise ValueError("Total net class area must balance")
    return tuple(pd.DataFrame(data) for data in (transitions, classes, gains, composition))


def _raster_tag(name, integrity, cfg):
    models = ",".join(v["model_id"] for _, v in sorted(integrity["details"]["registry"].items()))
    return {
        "scientific_wording": CAVEAT,
        "analysis": cfg["analysis"],
        "analysis_status": "PROVISIONAL"
        if integrity["details"]["PHASE3_5_STATUS"] == "PENDING"
        else "RECONCILED",
        "source_model_ids": models,
        "population": "A"
        if name.startswith("alphaearth_")
        else "B"
        if name.startswith("sentinel_")
        else "WITHIN_YEAR"
        if name.startswith("class_disagreement_")
        else "C"
        if name.endswith("_agreement")
        else name,
        "study_years": "2019–2024",
    }


def _source_files(settings, meta, scores=False):
    registered = {
        (r["year"], r["family"], r["role"]): settings.local(r["path"])
        for r in meta["details"]["layers"]
    }
    keys = [(y, f, "confidence" if scores else "class") for f in FAMILIES for y in YEARS]
    return [registered[key] for key in keys]


def _chunk(folder, key, values, inside):
    data = folder / f"{key}.npz"
    stamp = folder / f"{key}.json"
    if data.is_file() and stamp.is_file() and read_json(stamp)["sha256"] == sha256_file(data):
        with np.load(data, allow_pickle=False) as source:
            return dict(source)
    got = layers(values, inside)
    temp = data.with_name(f".{uuid4().hex[:14]}.npz")
    np.savez_compressed(temp, **got)
    os.replace(temp, data)
    write_json(stamp, {"sha256": sha256_file(data), "bands": sorted(got)})
    return got


def _counts(codes):
    return Counter(
        {i: int(n) for i, n in enumerate(np.bincount(codes.ravel(), minlength=256)) if n}
    )


def compute(settings, integrity_path):
    gate = validate_source(settings, integrity_path)
    study = Study.load(settings, full_hash=False)
    config, cfg = settings_config(settings)
    inputs = [
        integrity_path,
        config,
        *_source_files(settings, gate),
        *_source_files(settings, gate, scores=True),
    ]
    root = run_dir(settings, "change", inputs, [Path(__file__)])
    result = root / "manifest.json"
    if result.is_file():
        verify(settings, result, "change")
        return result
    folder = root / "windows"
    folder.mkdir(parents=True, exist_ok=True)
    maps = settings.output("maps", "phase4", root.name)
    maps.mkdir(parents=True, exist_ok=True)
    transform = Affine(*gate["details"]["affine"])
    shape = tuple(gate["details"]["mosaic_shape"])
    specs = specifications()
    temp = {name: maps / f".{name}.part.tif" for name in specs}
    mats = defaultdict(lambda: np.zeros((4, 4), dtype="int64"))
    compare = defaultdict(lambda: np.zeros((4, 4), dtype="int64"))
    masks = Counter()
    bits = Counter()
    agreement = defaultdict(Counter)
    strat = defaultdict(lambda: np.zeros((4, 4), dtype="int64"))
    paired_counts = defaultdict(Counter)
    geo_count = 0
    aoi_digest = sha256()
    ordered_tiles = sorted(study.phase1.tiles.values(), key=lambda t: t.id)
    # Use the output datasets' masked defaults for missing rectangles, verified on reopening.
    with ExitStack() as stack:
        sources = [
            stack.enter_context(rasterio.open(file)) for file in _source_files(settings, gate)
        ]
        score_sources = [
            stack.enter_context(rasterio.open(file))
            for file in _source_files(settings, gate, scores=True)
        ]
        opened = {
            name: stack.enter_context(
                rasterio.open(
                    file,
                    "w",
                    driver="GTiff",
                    width=shape[1],
                    height=shape[0],
                    count=1,
                    dtype="uint8",
                    crs=study.grid.crs,
                    transform=transform,
                    nodata=specs[name][0],
                    compress="deflate",
                    tiled=True,
                    SPARSE_OK="TRUE",
                )
            )
            for name, file in temp.items()
        }
        for name, out in opened.items():
            out.set_band_description(1, name)
            out.update_tags(**_raster_tag(name, gate, cfg))
        for tile in ordered_tiles:
            window = tile_window(study, tile, transform)
            values = [src.read(1, window=window) for src in sources]
            scores = [src.read(1, window=window) for src in score_sources]
            inside = pixel_center_mask(study.polygon, tile, study.grid)
            aoi_digest.update(np.packbits(inside, bitorder="little").tobytes())
            geo_count += int(inside.sum())
            derived = _chunk(folder, tile.id, values, inside)
            if specs.keys() != derived.keys():
                raise ValueError("Checkpoint has wrong layer set")
            for name, out in opened.items():
                out.write(derived[name], 1, window=window)
            for mask in MAPS:
                masks[mask] += int((derived[f"mask_{mask}"] == 1).sum())
            bits.update(_counts(derived["invalid_footprint"][inside]))
            c = derived["mask_C"] == 1
            for i, fam in enumerate(FAMILIES):
                layer = derived[f"{fam}_transition"]
                own = layer > 0
                mats[fam, "own"] += histogram(layer)
                mats[fam, "common"] += histogram(layer[c])
                level = score_stratum(
                    np.minimum(scores[2 * i], scores[2 * i + 1]), cfg["score_cutpoints"]
                )
                for k, stratum in enumerate(STRATA):
                    for scope, domain in (("own", own), ("common", c)):
                        strat[fam, scope, stratum] += histogram(layer[domain & (level == k)])
            for i, year in enumerate(YEARS):
                compare[year] += histogram(encode(values[i], values[i + 2], c))
                paired_counts[year].update(_counts(derived[f"class_disagreement_{year}"][c]))
            for name in ("transition_agreement", "gain_agreement", "loss_agreement"):
                agreement[name].update(_counts(derived[name][c]))
    tablefiles = []
    reports = {}
    gis = []
    for name, file in temp.items():
        dest = maps / f"{name}.tif"
        got = Counter()
        with rasterio.open(file) as src:
            for _, window in src.block_windows():
                got.update(_counts(src.read(1, window=window)))
            if src.transform != transform or src.shape != shape or src.nodata != specs[name][0]:
                raise ValueError(f"Failed GeoTIFF roundtrip schema: {name}")
            legend = specs[name][1]
            if name != "invalid_footprint" and not set(got) <= set(legend) | {specs[name][0]}:
                raise ValueError(f"Unregistered raster codes for {name}: {got}")
        os.replace(file, dest)
        reports[name] = {str(k): v for k, v in got.items()}
        gis.append(dest)
    matrix, classes, urban, composition = frame_records(mats)
    tables = {
        "transitions.csv": matrix,
        "class_area.csv": classes,
        "built_up.csv": urban,
        "gain_sources.csv": composition,
    }
    difference = []
    for a, b in product(CLASSES, repeat=2):
        n = int(
            mats["alphaearth", "common"][a - 1, b - 1] - mats["sentinel", "common"][a - 1, b - 1]
        )
        difference.append(
            {
                "source_code": a,
                "destination_code": b,
                "alpha_minus_sentinel_pixels": n,
                "alpha_minus_sentinel_km2": n * AREA,
                "percentage_points": n * 100 / masks["C"],
            }
        )
    tables["transition_differences.csv"] = pd.DataFrame(difference)
    tables["cross_model_classes.csv"] = pd.DataFrame(
        [
            {
                "year": y,
                "alphaearth_class": a,
                "sentinel_class": b,
                "pixels": int(m[a - 1, b - 1]),
                "km2": m[a - 1, b - 1] * AREA,
            }
            for y, m in compare.items()
            for a, b in product(CLASSES, repeat=2)
        ]
    )
    tables["score_transitions.csv"] = pd.DataFrame(
        [
            {
                "family": f,
                "population": p,
                "stratum": s,
                "source_code": a,
                "destination_code": b,
                "pixels": int(m[a - 1, b - 1]),
            }
            for (f, p, s), m in strat.items()
            for a, b in product(CLASSES, repeat=2)
        ]
    )
    tables["temporal_masks.csv"] = pd.DataFrame(
        [
            {
                "mask": k,
                "valid_pixels": v,
                "valid_km2": v * AREA,
                "excluded_inside_bb_municipal_pixels": geo_count - v,
            }
            for k, v in masks.items()
        ]
    )
    tables["mask_exclusion_bits.csv"] = pd.DataFrame(
        [{"missing_map_bits": k, "pixels": v} for k, v in sorted(bits.items())]
    )
    for name, frame in tables.items():
        path = root / name
        frame.assign(scientific_wording=CAVEAT).to_csv(path, index=False)
        tablefiles.append(path)
    event_summary = {name: overlap(agreement[f"{name}_agreement"]) for name in ("gain", "loss")}
    categorical = {str(k): agreement["transition_agreement"][k] for k in JOINT}
    if (
        sum(categorical.values()) != masks["C"]
        or set(mats) != set(product(FAMILIES, SLICES))
        or any(
            int(mats[f, p].sum()) != masks[FAMILY_MASK[f] if p == "own" else "C"] for f, p in mats
        )
    ):
        raise ValueError("Population counts or agreement totals failed to conserve")
    return finish(
        settings,
        root,
        "change",
        inputs,
        gis + tablefiles,
        {
            "phase3_5_status": gate["details"]["PHASE3_5_STATUS"],
            "inside_bbmp_pixels": geo_count,
            "boundary_pixel_area_km2": geo_count * AREA,
            "boundary_vector_area_km2": gate["details"]["boundary_area_km2"],
            "aoi_bit_sha256": aoi_digest.hexdigest(),
            "masks": dict(masks),
            "mask_sha256": {m: sha256_file(maps / f"mask_{m}.tif") for m in MAPS},
            "rasters": reports,
            "joint_counts": categorical,
            "events": event_summary,
            "common_reference_disagreement": {str(y): int(paired_counts[y][1]) for y in YEARS},
            "matrices": {f"{f}_{scope}": n.tolist() for (f, scope), n in mats.items()},
            "confidence_product": "Only maximum uncalibrated class score is available; no entropy or class margin",
            "map_directory": maps.relative_to(settings.root).as_posix(),
        },
    )
