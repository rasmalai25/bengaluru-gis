"""Reopen completed Phase 1 imagery and create independent QA artifacts."""

import argparse
import csv
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile
from rasterio.shutil import copy as raster_copy
from shapely.geometry import box, mapping
from shapely.ops import transform

from bengaluru_gis.acquisition.exports import compute_tile
from bengaluru_gis.acquisition.graphs import NODATA, PRODUCT_BANDS, QA_BANDS, build_graph
from bengaluru_gis.acquisition.grid import Grid, Tile, ee_geometry, study_geometry
from bengaluru_gis.acquisition.workflow import _connect
from bengaluru_gis.config import load_settings
from bengaluru_gis.labels.dynamic_world import EXCLUSIONS
from bengaluru_gis.preprocessing.sentinel import sentinel
from bengaluru_gis.provenance import make_manifest, sha256_file, write_json
from bengaluru_gis.validation.raster import prepare_geotiff, verify_geotiff

PALETTE = np.array(
    [[225, 230, 235], [175, 67, 46], [55, 123, 83], [49, 108, 183], [203, 154, 68]], dtype="uint8"
)


def _json(path):
    return json.loads(path.read_text("utf-8"))


def _verified_inputs(settings, manifest):
    rows = manifest["inputs"] + manifest["outputs"]
    for row in rows:
        if sha256_file(settings.local(row["path"])) != row["sha256"]:
            raise ValueError(f"Artifact checksum changed: {row['path']}")
    return [settings.local(row["path"]) for row in manifest["outputs"]]


def _smoke_arrays(paths):
    years = {}
    for path in paths:
        with rasterio.open(path) as raster:
            tags = raster.tags()
            year = int(tags["year"])
            years.setdefault(year, {})[tags["product"]] = {
                "grid": (raster.crs, raster.transform, raster.width, raster.height),
                "bands": dict(zip(raster.descriptions, raster.read(), strict=True)),
                "masks": raster.read_masks().astype(bool),
                "tile_id": tags["tile_id"],
            }
    for year, rasters in years.items():
        alpha, analysis = rasters["alphaearth"], rasters["analysis"]
        if alpha["grid"] != analysis["grid"] or alpha["grid"][2:] != (100, 100):
            raise ValueError(f"{year}: smoke GeoTIFFs do not occupy the same 100×100 grid")
        actual_alpha = alpha["masks"].all(axis=0)
        if not np.array_equal(actual_alpha, analysis["bands"]["alpha_valid"] == 1):
            raise ValueError(f"{year}: exported AlphaEarth band masks disagree with QA")
        spectral_masks = analysis["masks"][:13].all(axis=0)
        if not np.array_equal(spectral_masks, analysis["bands"]["s2_valid"] == 1):
            raise ValueError(f"{year}: exported Sentinel feature masks disagree with QA")
    if years[2019]["alphaearth"]["grid"] != years[2024]["alphaearth"]["grid"]:
        raise ValueError("Smoke raster alignment differs across years")
    return years


def _write_png(array, path):
    width, height = array.shape[1], array.shape[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(GDAL_PAM_ENABLED="NO"), MemoryFile() as memory:
        with memory.open(
            driver="GTiff",
            width=width,
            height=height,
            count=3,
            dtype="uint8",
            photometric="RGB",
            transform=Affine.translation(1, 1) @ Affine.scale(1, -1),
        ) as dataset:
            dataset.write(np.moveaxis(array, -1, 0))
        with memory.open() as source:
            raster_copy(source, path, driver="PNG", strict=True)


def _figure(years, path):
    rows = []
    for _, products in sorted(years.items()):
        qa = products["analysis"]["bands"]
        label = np.where(qa["eligible"] == 1, qa["dw_candidate"], 0).astype("uint8")
        s2 = np.clip(qa["s2_clear_days"] / 24, 0, 1)
        strength = np.stack([253 - 196 * s2, 245 - 108 * s2, 235 - 65 * s2], axis=2)
        row = np.concatenate(
            [PALETTE[label], np.full((100, 4, 3), 255, dtype="uint8"), strength.astype("uint8")],
            axis=1,
        )
        rows.append(row)
    separator = np.full((4, rows[0].shape[1], 3), 255, dtype="uint8")
    _write_png(
        np.repeat(np.repeat(np.concatenate([rows[0], separator, rows[1]]), 4, 0), 4, 1), path
    )


def _sample_probe(settings, years, sources, *, timeout_s):
    ee = _connect(settings, timeout_s)
    grid = Grid.from_settings(settings)
    aoi = ee_geometry(ee, study_geometry(settings, grid), grid)
    common = (years[2019]["analysis"]["bands"]["eligible"] == 1) & (
        years[2024]["analysis"]["bands"]["eligible"] == 1
    )
    candidates = np.argwhere(common)
    if not len(candidates):
        raise ValueError("No same-location eligible smoke pixels in both years")
    row, col = candidates[len(candidates) // 2]
    affine = years[2019]["analysis"]["grid"][1]
    x, y = affine @ (col + 0.5, row + 0.5)
    point = ee.Feature(ee.Geometry.Point([x, y], proj=grid.crs), {"probe_id": "qa-only"})
    samples = {}
    for year, products in sorted(years.items()):
        graph = build_graph(
            ee, sources["details"]["years"][str(year)], grid, aoi, settings.values["quality"]
        )
        result = graph.sample(ee.FeatureCollection([point]), copy_properties=["probe_id"]).getInfo()
        features = result["features"]
        if len(features) != 1 or features[0]["properties"]["probe_id"] != "qa-only":
            raise ValueError(f"{year}: server paired sample did not preserve the QA point")
        props = features[0]["properties"]
        expected = {
            name: float(products[k]["bands"][name][row, col])
            for k, names in (
                ("alphaearth", PRODUCT_BANDS["alphaearth"]),
                ("analysis", (*PRODUCT_BANDS["sentinel"], *QA_BANDS)),
            )
            for name in names
        }
        difference = max(abs(props[name] - value) for name, value in expected.items())
        if difference > 1e-5:
            raise ValueError(f"{year}: sampled features differ from exported pixels: {difference}")
        geographic = features[0]["geometry"]["coordinates"]
        if (
            max(
                abs(a - b)
                for a, b in zip(
                    Transformer.from_crs(4326, grid.crs, always_xy=True).transform(*geographic),
                    (x, y),
                    strict=True,
                )
            )
            > 0.05
        ):
            raise ValueError(f"{year}: sampled location differs from the expected pixel centre")
        samples[str(year)] = {
            "max_abs_value_difference": difference,
            "checked_band_count": len(expected),
        }
    return {
        "purpose": "one pixel for Phase 1 server/local QA only",
        "pixel_centre_utm": [x, y],
        "row_col": [int(row), int(col)],
        "years": samples,
    }


def _audit_full(settings, manifest, files, plan, grid):
    if not manifest["details"]["validated_full_area"] or not {2019, 2024} <= set(plan["years"]):
        raise ValueError("Complete two-year full-area coverage is required")
    tiles = {row["id"]: Tile(row["west"], row["south"], row["size_m"]) for row in plan["tiles"]}
    polygon = study_geometry(settings, grid)
    west = min(tile.bounds[0] for tile in tiles.values())
    south = min(tile.bounds[1] for tile in tiles.values())
    east = max(tile.bounds[2] for tile in tiles.values())
    north = max(tile.bounds[3] for tile in tiles.values())
    pixel = grid.pixel_m
    expected = int(
        geometry_mask(
            [polygon],
            out_shape=((north - south) // pixel, (east - west) // pixel),
            transform=Affine(pixel, 0, west, 0, -pixel, north),
            invert=True,
        ).sum()
    )
    masks, totals, seen = {}, {2019: 0, 2024: 0}, set()
    bare = {
        year: {"winner_pixels": 0, "max_probability": None, "reasons": Counter()} for year in totals
    }
    for path in files:
        with rasterio.open(path) as raster:
            tags = raster.tags()
            if tags["product"] != "analysis":
                continue
            year = int(tags["year"])
            tile = tiles[tags["tile_id"]]
            key = (year, tile.id)
            if (
                key in seen
                or raster.crs.to_string() != grid.crs
                or raster.transform != tile.transform(grid)
                or (raster.height, raster.width) != tile.shape(grid)
                or raster.descriptions != PRODUCT_BANDS["analysis"]
            ):
                raise ValueError(f"Unexpected full-area tile identity or alignment: {path}")
            seen.add(key)
            audited = (
                "aoi",
                "dw_winner",
                "dw_probability",
                "dw_exclusion",
                "dw_candidate",
                "dw_homogeneous",
                "eligible",
            )
            aoi, winner, probability, reason, candidate, homogeneous, eligible = raster.read(
                [raster.descriptions.index(name) + 1 for name in audited]
            )
            aoi = aoi == 1
            if np.any((eligible == 1) & ((homogeneous != 1) | (candidate != winner))):
                raise ValueError(f"Eligible pixels fail winner/homogeneity audit in {tile.id}")
            totals[year] += int(aoi.sum())
            packed = np.packbits(aoi).tobytes()
            if tile.id in masks and masks[tile.id] != packed:
                raise ValueError(f"AOI mask changes across years in {tile.id}")
            masks[tile.id] = packed
            bare_winner = aoi & (winner == 4)
            if bare_winner.any():
                stats = bare[year]
                stats["winner_pixels"] += int(bare_winner.sum())
                local_max = float(probability[bare_winner].max())
                stats["max_probability"] = max(stats["max_probability"] or 0.0, local_max)
                labeled, counts = np.unique(reason[bare_winner], return_counts=True)
                stats["reasons"].update(
                    {EXCLUSIONS[int(k)]: int(v) for k, v in zip(labeled, counts, strict=True)}
                )
    checks = manifest["details"]["coverage"]
    if seen != {(year, tile) for tile in tiles for year in totals} or any(
        n != expected or n != checks[str(y)]["aoi_pixel_centres"] for y, n in totals.items()
    ):
        raise ValueError(
            "Full-area audit found a missing tile or incomplete rasterized BBMP coverage"
        )
    return {
        "expected_bbmp_pixel_centres": expected,
        "verified_centres_by_year": totals,
        "full_grid_and_masks": "PASSED",
        "bare_open_winner_diagnostics": bare,
    }


def _sentinel_sensitivities(settings, years, sources, plan_id, outputs):
    """Isolate Cloud Score+ and check the native-20 m target on the smoke extent."""
    ee = _connect(settings, 180)
    grid = Grid.from_settings(settings)
    coarse = replace(grid, pixel_m=20)
    polygon = study_geometry(settings, grid)
    aoi = ee_geometry(ee, polygon, grid)
    thresholds = settings.values["quality"]
    reports = {}
    for year, products in sorted(years.items()):
        records = sources["details"]["years"][str(year)]
        scenes = records["sentinel2"]["assets"]
        quality = records["cloud_score"]["assets"]
        tile_id = products["analysis"]["tile_id"]
        west, south, size = (int(part[1:]) for part in tile_id.split("_"))
        tile = Tile(west, south, size)
        _, counts = sentinel(
            ee, scenes, quality, grid.projection(ee), thresholds, use_cloud_score=False
        )
        count = counts.select("s2_clear_days").clip(aoi).toFloat().unmask(NODATA, False)
        raw = ee.data.computePixels(
            {"expression": count, "grid": tile.request_grid(grid), "fileFormat": "GEO_TIFF"}
        )
        with MemoryFile(raw) as memory, memory.open() as dataset:
            if dataset.transform != tile.transform(grid) or dataset.crs.to_string() != grid.crs:
                raise ValueError("SCL-only QA does not match the primary 10 m grid")
            scl_only = dataset.read(1)
        primary = products["analysis"]["bands"]["s2_clear_days"]
        difference = scl_only - primary
        if np.any(difference < 0) or not np.any(difference > 0):
            raise ValueError("Expected Cloud Score+ to reduce clear dates on the smoke tile")

        spectral20, _ = sentinel(ee, scenes, quality, coarse.projection(ee), thresholds)
        raw20 = compute_tile(ee, spectral20.clip(aoi), tile, coarse, "sentinel")
        target = settings.output("maps", f"phase1_sentinel20_{year}_{plan_id}.tif")
        target.parent.mkdir(parents=True, exist_ok=True)
        identity = f"{plan_id}-sentinel20-{year}"
        stats = prepare_geotiff(
            raw20, target, "sentinel", tile, coarse, polygon, thresholds, year, identity
        )
        if stats != verify_geotiff(
            target, "sentinel", tile, coarse, polygon, thresholds, year, identity
        ):
            raise ValueError("Native 20 m sensitivity raster changed after writing")
        outputs.append(target)
        reports[str(year)] = {
            "pixels_with_cloud_score_reduction": int(np.count_nonzero(difference > 0)),
            "observation_pixel_reduction": int(difference.sum()),
            "native20_target_grid": tile.request_grid(coarse),
            "native20_verified": stats,
        }
    return reports


def _coverage_csv(filename, summaries):
    rows = []
    for year, summary in sorted(summaries.items()):
        size = summary["aoi_pixel_centres"]
        metrics = [("coverage", name, count) for name, count in summary["valid_pixels"].items()]
        metrics.extend(
            ("eligible_class", code, count) for code, count in summary["eligible_by_class"].items()
        )
        metrics.extend(
            ("exclusion", reason, count) for reason, count in summary["exclusions"].items()
        )
        rows.extend(
            {
                "year": year,
                "group": group,
                "metric": name,
                "pixels": count,
                "aoi_fraction": count / size,
                "area_km2": count / 10000,
            }
            for group, name, count in metrics
        )
    filename.parent.mkdir(parents=True, exist_ok=True)
    with filename.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--sample-probe", action="store_true")
    parser.add_argument("--sentinel-sensitivities", action="store_true")
    args = parser.parse_args()
    settings = load_settings(Path.cwd())
    manifest_path = args.manifest.resolve()
    manifest = _json(manifest_path)
    if manifest["status"] != "PASSED":
        raise ValueError("Phase 1 QA requires a verified export report")
    files = _verified_inputs(settings, manifest)
    plan_id = manifest["details"]["plan_id"]
    outputs = []
    details = {"export_plan": plan_id, "verified_file_count": len(files)}
    if manifest["details"]["scope"] == "smoke":
        years = _smoke_arrays(files)
        figure = settings.output("figures", f"phase1_smoke_{plan_id}.png")
        _figure(years, figure)
        outputs.append(figure)
        details["cross_year_grid_and_masks"] = "PASSED"
        details["figure_panel_order"] = (
            "rows 2019, 2024; columns eligible proxy class, Sentinel clear dates"
        )
        if args.sample_probe or args.sentinel_sensitivities:
            sources = _json(
                settings.local(
                    next(
                        row["path"]
                        for row in manifest["inputs"]
                        if row["path"].endswith("/sources.json")
                    )
                )
            )
            if args.sample_probe:
                details["server_matched_probe"] = _sample_probe(
                    settings, years, sources, timeout_s=180
                )
            if args.sentinel_sensitivities:
                details["sentinel_sensitivities"] = _sentinel_sensitivities(
                    settings, years, sources, plan_id, outputs
                )
    else:
        plan = _json(
            settings.local(
                next(
                    row["path"] for row in manifest["inputs"] if row["path"].endswith("/plan.json")
                )
            )
        )
        grid = Grid.from_settings(settings)
        details.update(_audit_full(settings, manifest, files, plan, grid))
        wgs84 = Transformer.from_crs(grid.crs, 4326, always_xy=True).transform
        index = settings.output("maps", f"phase1_tiles_{plan_id}.geojson")
        features = [
            {
                "type": "Feature",
                "geometry": mapping(transform(wgs84, box(*tile["bounds"]))),
                "properties": {"tile_id": tile["id"], "size_m": tile["size_m"]},
            }
            for tile in plan["tiles"]
        ]
        write_json(index, {"type": "FeatureCollection", "features": features})
        outputs.append(index)
        coverage = settings.output("tables", f"phase1_coverage_{plan_id}.csv")
        _coverage_csv(coverage, manifest["details"]["coverage"])
        outputs.append(coverage)
    report = make_manifest(
        settings,
        stage="phase1.qa",
        status="PASSED",
        data_status="real",
        inputs=[manifest_path],
        outputs=outputs,
        details=details,
    )
    path = settings.output("provenance", f"phase1_qa_{plan_id}.json")
    write_json(path, report)
    print(json.dumps({"report": str(path), **details}, indent=2))


if __name__ == "__main__":
    main()
