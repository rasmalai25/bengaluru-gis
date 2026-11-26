"""Bounded diagnosis of the Dynamic World score discrepancy on the frozen grid."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.io import MemoryFile
from shapely.geometry import Point

from ..acquisition.assets import group_dates
from ..acquisition.grid import ee_geometry
from ..acquisition.workflow import _connect
from ..datasets import DW_PROBABILITIES
from ..labels.dynamic_world import GROUPS, _scores, _winner
from ..provenance import make_manifest, sha256_file, write_json
from ..sampling.blocks import pixel_id
from ..sampling.inputs import read_json
from .common import Study
from .evidence import ANNUAL, GROUP_ATOL, NODATA, frozen_discrepancy, grouped_probabilities
from .records import verify

SEAM_EASTING = 800175
QC = (
    "aoi",
    "common_features",
    "dw_winner",
    "dw_probability",
    "dw_margin",
    "dw_days",
    "dw_quarters",
)
WINDOWS = (
    ("south_strip", "e800000_n1430000_m5000", 800140, 1435000, 7, 500),
    ("north_strip", "e800000_n1435000_m5000", 800140, 1440000, 7, 500),
    ("interior", "e780000_n1435000_m5000", 782470, 1437520, 7, 5),
    ("west_tile_edge", "e795000_n1435000_m5000", 799930, 1436700, 7, 5),
    ("east_tile_edge", "e800000_n1435000_m5000", 800000, 1436700, 7, 5),
)
MEASURES = ("winner", "probability", "margin", "sum", "mask", "days", "quarters")
METHODS = ("original", "native", "unweighted")
EE_BANDS = tuple(f"{method}_{measure}" for method in METHODS for measure in MEASURES)


def affected(study, evidence_doc):
    """Recheck the whole BBMP population independently of the remote sample windows."""
    files = {
        Path(entry["path"]).stem: study.settings.local(entry["path"])
        for entry in evidence_doc["outputs"]
    }
    rows = []
    for (year, tile_id), _ in sorted(study.phase1.files.items()):
        tile = study.phase1.tiles[tile_id]
        f = study.phase1.read(year, tile, study.grid, QC)
        with rasterio.open(files[f"{year}_{tile_id}"]) as source:
            bands = source.read([source.descriptions.index(name) + 1 for name in ANNUAL])
        valid = (f["aoi"] == 1) & (f["dw_days"] > 0)
        if not np.array_equal(bands[-1] != NODATA, valid):
            raise ValueError(f"Local probability support mismatch for {year} {tile_id}")
        scores = grouped_probabilities(bands[:, valid])
        bad = frozen_discrepancy(scores, f["dw_probability"][valid], f["dw_margin"][valid])
        expected = evidence_doc["details"]["frozen_score_seam_pixels"][str(year)].get(tile_id, 0)
        if bad.sum() != expected:
            raise ValueError(f"Full-population seam pattern changed for {year} {tile_id}")
        values = np.sort(scores[:, bad], axis=0)
        for k, (i, j) in enumerate(np.argwhere(valid)[bad]):
            x, y = tile.transform(study.grid) * (int(j) + 0.5, int(i) + 0.5)
            rows.append(
                {
                    "year": year,
                    "tile_id": tile_id,
                    "pixel_id": pixel_id(int(x // 10), int(y // 10)),
                    "local_row": int(i),
                    "local_col": int(j),
                    "x": x,
                    "y": y,
                    "frozen_winner": int(f["dw_winner"][i, j]),
                    "native_winner": int(np.argmax(scores[:, np.flatnonzero(bad)[k]]) + 1),
                    "frozen_probability": float(f["dw_probability"][i, j]),
                    "native_probability": float(values[-1, k]),
                    "frozen_margin": float(f["dw_margin"][i, j]),
                    "native_margin": float(values[-1, k] - values[-2, k]),
                    "frozen_observations": int(f["dw_days"][i, j]),
                    "frozen_quarters": int(f["dw_quarters"][i, j]),
                    "common_features": bool(f["common_features"][i, j]),
                    "bbmp_boundary_distance_m": study.polygon.boundary.distance(Point(x, y)),
                }
            )
    found = pd.DataFrame(rows)
    if (
        found.empty
        or not found.x.eq(SEAM_EASTING).all()
        or found.duplicated(["year", "pixel_id"]).any()
    ):
        raise ValueError("Expected a unique, localized quarantine on easting 800175")
    for base in ("probability", "margin"):
        found[f"native_minus_frozen_{base}"] = found[f"native_{base}"] - found[f"frozen_{base}"]
    return found


def source_groups(ee, asset, projection, *, unweighted):
    """Isolate a reducer change without modifying the frozen Phase 1 graph."""
    if not unweighted:
        return _scores(ee, asset, projection)
    native = ee.Image(asset)
    groups = [
        native.select(list(names)).reduce(ee.Reducer.sum().unweighted()).rename(group)
        for group, names in GROUPS.items()
    ]
    image = groups[0].addBands(groups[1:]).toFloat()
    return image.updateMask(image.mask().reduce(ee.Reducer.min())).reproject(projection)


def native_vector(ee, asset, projection):
    image = ee.Image(asset).select(list(DW_PROBABILITIES))
    return image.updateMask(image.mask().reduce(ee.Reducer.min())).reproject(projection)


def temporal(ee, records, projection, source):
    days = [
        (
            (int(day[5:7]) - 1) // 3,
            ee.ImageCollection.fromImages([source(r["id"]) for r in assets])
            .mosaic()
            .setDefaultProjection(projection),
        )
        for day, assets in group_dates(records)
    ]
    quarters = []
    for quarter in range(4):
        subset = [image for index, image in days if index == quarter]
        if subset:
            quarters.append(
                ee.ImageCollection.fromImages(subset).mean().setDefaultProjection(projection)
            )
    season = ee.ImageCollection.fromImages(quarters)
    daily = ee.ImageCollection.fromImages([image for _, image in days])
    return (
        season.mean().setDefaultProjection(projection),
        daily.select("built").count().setDefaultProjection(projection),
        season.select("built").count().setDefaultProjection(projection),
    )


def score_graph(ee, records, projection):
    """Compare the frozen path, Phase 2A raw path and unweighted pre-mosaic grouping."""
    parts = []
    for name in METHODS:
        if name == "native":
            annual, n, q = temporal(
                ee, records, projection, lambda a: native_vector(ee, a, projection)
            )
            groups = [
                annual.select(list(keys)).reduce(ee.Reducer.sum().unweighted()).rename(group)
                for group, keys in GROUPS.items()
            ]
            annual = groups[0].addBands(groups[1:])
        else:
            annual, n, q = temporal(
                ee,
                records,
                projection,
                lambda a, unweighted=name == "unweighted": source_groups(
                    ee, a, projection, unweighted=unweighted
                ),
            )
        winner, prob, margin = _winner(annual)
        values = [
            winner,
            prob,
            margin,
            annual.reduce(ee.Reducer.sum().unweighted()),
            annual.mask().reduce(ee.Reducer.min()),
            n,
            q,
        ]
        parts.extend(
            image.rename(f"{name}_{field}") for image, field in zip(values, MEASURES, strict=True)
        )
    return parts[0].addBands(parts[1:])


def grid_request(grid, x, y, width, height):
    return {
        "dimensions": {"width": width, "height": height},
        "crsCode": grid.crs,
        "affineTransform": {
            "scaleX": grid.pixel_m,
            "scaleY": -grid.pixel_m,
            "shearX": 0,
            "shearY": 0,
            "translateX": x,
            "translateY": y,
        },
    }


def fetch(ee, grid, image, names, frame):
    from affine import Affine

    x, y, width, height = frame
    raw = ee.data.computePixels(
        {
            "expression": image.toFloat().unmask(NODATA, False),
            "bandIds": list(names),
            "grid": grid_request(grid, x, y, width, height),
            "fileFormat": "GEO_TIFF",
        }
    )
    with MemoryFile(raw) as memory, memory.open() as source:
        if (
            source.shape != (height, width)
            or source.transform != Affine(grid.pixel_m, 0, x, 0, -grid.pixel_m, y)
            or source.crs.to_string() != grid.crs
            or source.count != len(names)
            or any(source.descriptions)
            and source.descriptions != names
        ):
            raise ValueError("Unexpected Earth Engine diagnostic grid or band schema")
        return source.read()


def window_rows(ee, study, image, year, window):
    name, tile_id, west, north, width, height = window
    data = fetch(ee, study.grid, image, EE_BANDS, (west, north, width, height))
    tile = study.phase1.tiles[tile_id]
    f = study.phase1.read(year, tile, study.grid, QC)
    j = (west - tile.west) // 10
    i = (tile.south + tile.size_m - north) // 10
    local = {key: matrix[i : i + height, j : j + width] for key, matrix in f.items()}
    if local["aoi"].shape != (height, width):
        raise ValueError("Control window crosses its declared frozen tile")
    records = []
    for row, col in np.argwhere(local["aoi"] == 1):
        x, y = west + 10 * int(col) + 5, north - 10 * int(row) - 5
        records.append(
            {
                "year": year,
                "window": name,
                "tile_id": tile_id,
                "x": x,
                "y": y,
                "pixel_id": pixel_id(x // 10, y // 10),
                **{k: float(v[row, col]) for k, v in local.items()},
                **dict(zip(EE_BANDS, data[:, row, col].tolist(), strict=True)),
            }
        )
    return records


def trace_assets(ee, study, records, projection, year, centre):
    """Trace the first affected pixel and two neighbors to each pinned asset and mask."""
    bands, metadata = [], []
    fields = (
        "raw_built",
        "native_mask",
        "weighted_built",
        "unweighted_built",
        "native_sum",
        "weighted_sum",
        "unweighted_sum",
    )
    transforms = ee.List(
        [ee.Image(row["id"]).select("bare").projection() for row in records]
    ).getInfo()
    for i, row in enumerate(records):
        raw = ee.Image(row["id"]).select(list(DW_PROBABILITIES))
        built = raw.select("built")
        weighted = source_groups(ee, row["id"], projection, unweighted=False)
        unweighted = source_groups(ee, row["id"], projection, unweighted=True)
        values = (
            built,
            built.mask(),
            weighted.select("built"),
            unweighted.select("built"),
            raw.reduce(ee.Reducer.sum().unweighted()),
            weighted.reduce(ee.Reducer.sum().unweighted()),
            unweighted.reduce(ee.Reducer.sum().unweighted()),
        )
        bands.extend(
            im.reproject(projection).rename(f"asset_{i}_{k}") for k, im in enumerate(values)
        )
        metadata.append({**row, **transforms[i]})
    a = fetch(
        ee,
        study.grid,
        bands[0].addBands(bands[1:]),
        tuple(f"asset_{i}_{k}" for i in range(len(records)) for k in range(len(fields))),
        (centre[0] - 15, centre[1] + 5, 3, 1),
    ).reshape(len(records), len(fields), 3)
    return [
        {
            "year": year,
            "x": centre[0] + (j - 1) * 10,
            "y": centre[1],
            "source_order": i,
            "date": row["date"],
            "asset_id": row["id"],
            "native_crs": row["crs"],
            "native_transform": row["transform"],
            **dict(zip(fields, a[i, :, j].tolist(), strict=True)),
        }
        for i, row in enumerate(metadata)
        for j in range(3)
    ]


def exact_points(ee, study, image, rows, projection):
    subset = []
    frame = pd.DataFrame(rows)
    affected_rows = frame[(frame.x == SEAM_EASTING) & frame.window.str.endswith("_strip")]
    for name, group in affected_rows.groupby("window"):
        anchor = group.iloc[len(group) // 2]
        subset += frame[
            (frame.window == name)
            & (frame.y == anchor.y)
            & (frame.x.between(SEAM_EASTING - 10, SEAM_EASTING + 10))
        ].to_dict("records")
    for name in ("interior", "west_tile_edge", "east_tile_edge"):
        control = frame[frame.window == name]
        if not control.empty:
            subset.append(control.iloc[len(control) // 2].to_dict())
    points = ee.FeatureCollection(
        [
            ee.Feature(
                ee.Geometry.Point([r["x"], r["y"]], proj=study.grid.crs),
                {"pixel_id": r["pixel_id"]},
            )
            for r in subset
        ]
    )
    results = image.sampleRegions(
        collection=points,
        properties=["pixel_id"],
        projection=projection,
        geometries=True,
        tileScale=2,
    ).getInfo()
    rows_by_id = {row["pixel_id"]: row for row in subset}
    checks = []
    from pyproj import Transformer

    project = Transformer.from_crs(4326, study.grid.crs, always_xy=True)
    for record in results["features"]:
        row = record["properties"]
        source = rows_by_id.pop(row["pixel_id"])
        x, y = project.transform(*record["geometry"]["coordinates"])
        err = max(abs(source["x"] - x), abs(source["y"] - y))
        delta = max(abs(source[name] - row[name]) for name in EE_BANDS)
        if err > 0.02 or delta > GROUP_ATOL:
            raise ValueError("Exact center point sample disagrees with aligned raster request")
        checks.append(
            {
                "year": source["year"],
                "control": source["window"],
                "pixel_id": row["pixel_id"],
                "x": source["x"],
                "y": source["y"],
                "geometry_error_m": err,
                "max_value_delta": delta,
            }
        )
    if rows_by_id:
        raise ValueError("Exact-center sampling omitted controls")
    return checks


def summary(points, assets, local):
    output = {}
    for year, part in local.groupby("year"):
        controls = points[points.year == year].copy()
        legacy_error = max(
            (controls.original_probability - controls.dw_probability).abs().max(),
            (controls.original_margin - controls.dw_margin).abs().max(),
        )
        if (
            legacy_error > GROUP_ATOL
            or not (
                controls.original_days.eq(controls.dw_days)
                & controls.original_quarters.eq(controls.dw_quarters)
                & controls.original_winner.eq(controls.dw_winner)
            ).all()
        ):
            raise ValueError("Replayed original graph differs from the frozen rasters")
        correction_error = max(
            (controls.unweighted_probability - controls.native_probability).abs().max(),
            (controls.unweighted_margin - controls.native_margin).abs().max(),
        )
        changed = controls[
            ((controls.native_probability - controls.dw_probability).abs() > GROUP_ATOL)
            | ((controls.native_margin - controls.dw_margin).abs() > GROUP_ATOL)
        ]
        if set(changed.pixel_id) != set(part.pixel_id):
            raise ValueError(
                "Aligned remote windows did not reproduce the full localized discrepancy"
            )
        trace = assets[(assets.year == year) & assets.x.eq(SEAM_EASTING)]
        finite = trace[(trace.raw_built != NODATA) & (trace.weighted_built != NODATA)]
        masks = finite.loc[finite.native_mask.between(0.00001, 0.99999)]
        match = np.allclose(
            masks.weighted_built, masks.raw_built * masks.native_mask, atol=GROUP_ATOL, rtol=0
        )
        if (
            correction_error > GROUP_ATOL
            or masks.empty
            or not match
            or not np.allclose(finite.unweighted_built, finite.raw_built, atol=GROUP_ATOL, rtol=0)
        ):
            raise ValueError(
                "Source-level mask weighting and its controlled correction were not proved"
            )
        output[str(year)] = {
            "quarantined": len(part),
            "window_pixels_compared": len(controls),
            "x_m": SEAM_EASTING,
            "min_y_m": float(part.y.min()),
            "max_y_m": float(part.y.max()),
            "minimum_boundary_distance_m": float(part.bbmp_boundary_distance_m.min()),
            "maximum_boundary_distance_m": float(part.bbmp_boundary_distance_m.max()),
            "native_minus_frozen_probability_min": float(
                part.native_minus_frozen_probability.min()
            ),
            "native_minus_frozen_probability_max": float(
                part.native_minus_frozen_probability.max()
            ),
            "native_minus_frozen_margin_min": float(part.native_minus_frozen_margin.min()),
            "native_minus_frozen_margin_max": float(part.native_minus_frozen_margin.max()),
            "max_original_vs_frozen_error": float(legacy_error),
            "max_unweighted_vs_native_error": float(correction_error),
            "fractional_mask_assets_at_traced_seam_pixel": len(masks),
        }
    return output


def investigate(settings, evidence_path, discovery_path):
    study = Study.load(settings)
    evidence = verify(settings, evidence_path, "phase2a.evidence")
    discovery = verify(settings, discovery_path, "phase2a.discovery")
    run = study.location("phase2b_seam", [Path(__file__), evidence_path, discovery_path])
    report = run / "manifest.json"
    if report.exists():
        return report, verify(settings, report, "phase2b.seam")["details"]
    local = affected(study, evidence)
    queue = pd.read_csv(settings.local(discovery["details"]["directory"]) / "review_queue.csv")
    if len(local.merge(queue, on=["year", "pixel_id"])):
        raise ValueError("A quarantined site entered the review queue")
    ee = _connect(settings, 240)
    p = study.grid.projection(ee)
    aoi = ee_geometry(ee, study.polygon, study.grid)
    sources = read_json(study.phase1.sources_path)["details"]["years"]

    def yearly(year):
        records = sources[str(year)]["dynamic_world"]["assets"]
        image = score_graph(ee, records, p).clip(aoi)
        rows = []
        for window in WINDOWS:
            rows.extend(window_rows(ee, study, image, year, window))
        anchor = local[(local.year == year) & (local.tile_id == WINDOWS[0][1])].iloc[0]
        trace = trace_assets(ee, study, records, p, year, (int(anchor.x), int(anchor.y)))
        exact = exact_points(ee, study, image, rows, p)
        return rows, trace, exact

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(yearly, settings.years))
    windows, assets, points = (
        pd.DataFrame([row for result in results for row in result[i]]) for i in range(3)
    )
    stats = summary(windows, assets, local)
    out = []
    for name, data in (
        ("quarantine.csv", local),
        ("aligned_windows.csv", windows),
        ("native_asset_trace.csv", assets),
        ("exact_center_samples.csv", points),
    ):
        path = run / name
        data.to_csv(path, index=False)
        out.append(path)
    details = {
        "run": run.name,
        "disposition": "CONFIRMED_SOURCE_GRAPH_SEMANTICS_DIFFERENCE",
        "root_cause": "The frozen band sum weights native nonbinary masks at a scene edge before mosaicking. Unweighted band grouping and original native values retain the probabilities.",
        "retained_quarantine": True,
        "quarantine_in_review_queue": 0,
        "grid": grid_request(study.grid, 800140, 1435000, 7, 500),
        "remote_windows_per_year": len(WINDOWS),
        "exact_center_samples": len(points),
        "candidate_discovery_sha256": sha256_file(discovery_path),
        "scores": stats,
    }
    write_json(
        report,
        make_manifest(
            settings,
            stage="phase2b.seam",
            status="PASSED",
            data_status="real",
            inputs=[*study.inputs, evidence_path, discovery_path],
            outputs=out,
            details=details,
        ),
    )
    return report, details
