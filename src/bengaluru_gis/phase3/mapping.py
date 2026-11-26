"""Run bounded and citywide inference with the frozen inference engine."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from ..classification.inference import infer_city
from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.inputs import verify_manifest
from .common import MAP_LABEL, checked, finish, member, run_dir

TILE = "e780000_n1435000_m5000"


def verify_product(settings, study, manifest, info, tiles):
    source = {Path(row["path"]).name: settings.local(row["path"]) for row in manifest["outputs"]}
    total = 0
    label = "alpha_valid" if info["family"] == "alphaearth" else "s2_valid"
    for key in tiles:
        tile = study.phase1.tiles[key]
        valid = study.phase1.read(info["year"], tile, study.grid, (label,))[label] == 1
        for suffix, fill in (("class", 0), ("confidence", -9999)):
            with rasterio.open(source[f"{key}_{suffix}.tif"]) as src:
                data = src.read(1)
                if (
                    src.transform != tile.transform(study.grid)
                    or src.crs.to_string() != study.grid.crs
                    or src.nodata != fill
                    or not np.array_equal(data != fill, valid)
                    or src.tags().get("model_id") != info["model_id"]
                    or src.tags().get("validation_status") != MAP_LABEL
                ):
                    raise ValueError(f"Map file does not match {key} support, grid, or provenance")
                if suffix == "class" and not np.isin(data, [0, 1, 2, 3, 4]).all():
                    raise ValueError("Unexpected map class code")
                if suffix == "confidence" and np.any((data[valid] < 0) | (data[valid] > 1)):
                    raise ValueError("Invalid model score")
        total += int(valid.sum())
    if total != manifest["details"]["predicted_pixels"] or len(source) != 2 * len(tiles):
        raise ValueError("Map inventory or expected mask pixel count differs")
    return total


def _disagreement(study, root, products):
    files = []
    totals = []
    for year in study.settings.years:
        count = disagree = 0
        out = root / f"disagreement_{year}"
        out.mkdir(exist_ok=True)
        for key in study.phase1.tiles:
            a = products[year, "alphaearth"] / f"{key}_class.tif"
            b = products[year, "sentinel"] / f"{key}_class.tif"
            with rasterio.open(a) as src_a, rasterio.open(b) as src_b:
                x, y = src_a.read(1), src_b.read(1)
                mask = (x != 0) & (y != 0)
                profile = src_a.profile.copy()
            values = np.where(mask, x != y, 255).astype("uint8")
            profile.update(nodata=255)
            dest = out / f"{key}.tif"
            with rasterio.open(dest, "w", **profile) as src:
                src.write(values, 1)
                src.update_tags(
                    validation_status=MAP_LABEL,
                    interpretation="0 agreement, 1 disagreement, 255 either feature family unavailable",
                )
            with rasterio.open(dest) as check:
                if not np.array_equal(values, check.read(1)) or check.nodata != 255:
                    raise ValueError("Disagreement layer changed on write")
            files.append(dest)
            count += int(mask.sum())
            disagree += int((values == 1).sum())
        totals.append(
            {
                "year": year,
                "paired_pixel_support": count,
                "disagreeing_pixels": disagree,
                "disagreement_fraction": disagree / count,
            }
        )
    return files, totals


def maps(settings, model_path, *, full=False, smoke_path=None, workers=2):
    models = checked(settings, model_path, "models")
    info = models["details"]
    stage = "maps" if full else "map_smoke"
    if full:
        if not smoke_path:
            raise ValueError("Full maps require four verified bounded outputs")
        smoke = checked(settings, smoke_path, "map_smoke")
        if smoke["details"]["models_sha256"] != sha256_file(model_path):
            raise ValueError("Smoke and full model sets differ")
    study = Study.load(settings, full_hash=False)
    index = pd.read_csv(member(settings, models, "model_index.csv"))
    jobs = index[
        (index.method == info["mapping_strategy"])
        & (index.budget == info["mapping_budget"])
        & (index.seed == info["mapping_seed"])
        & (index.classifier == "rf")
    ]
    if len(jobs) != 4:
        raise ValueError("Four prespecified map models are required")
    inputs = [model_path, study.phase1.path, *([smoke_path] if smoke_path else [])]
    code = Path(__file__).parents[1] / "classification" / "inference.py"
    root = run_dir(settings, stage, inputs, [Path(__file__), code])
    if (root / "manifest.json").exists():
        cached = checked(settings, root / "manifest.json", stage)
        for row in cached["outputs"]:
            path = settings.local(row["path"])
            if path.name == "city_manifest.json":
                verify_manifest(settings, path)
        return root / "manifest.json", cached["details"]
    tiles = list(study.phase1.tiles) if full else [TILE]

    def run(row):
        target = root / f"{row.year}_{row.family}"
        model_dir = settings.local(row.metadata).parent
        path, result = infer_city(
            settings,
            study.phase1.path,
            model_dir,
            tiles=tiles,
            output_directory=target,
            workers=workers if full else 1,
        )
        report = verify_manifest(settings, path)
        if (
            report["status"] != "PASSED"
            or result["verified"] != len(tiles)
            or (full and not result["full_area"])
        ):
            raise ValueError(f"Incomplete {row.year}, {row.family} mapping run at {path}")
        total = verify_product(settings, study, report, result, tiles)
        return (
            report,
            path,
            target,
            {
                "year": row.year,
                "family": row.family,
                "tiles": len(tiles),
                "valid_pixels": total,
                "model_id": result["model_id"],
            },
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        completed = list(pool.map(run, jobs.itertuples(index=False)))
    paths = []
    products = {}
    results = []
    for report, path, destination, details in completed:
        products[details["year"], details["family"]] = destination
        paths.extend([path, *[settings.local(row["path"]) for row in report["outputs"]]])
        results.append(details)
    disagreement = []
    if full:
        files, disagreement = _disagreement(study, root, products)
        paths.extend(files)
    return finish(
        settings,
        root,
        stage,
        inputs,
        paths,
        {
            "models_sha256": sha256_file(model_path),
            "mapping_budget": info["mapping_budget"],
            "mapping_seed": info["mapping_seed"],
            "mapping_strategy": info["mapping_strategy"],
            "ran_citywide": full,
            "products": results,
            "disagreement": disagreement,
            "map_label": MAP_LABEL,
            "confidence": "maximum uncalibrated model class score",
        },
    )
