"""Phase 2B budget, paired-feature, genuine model and inference validation."""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol
from scipy.spatial import cKDTree

from ..classification.inference import infer_city
from ..classification.models import FAMILIES, fit_research, load_model
from ..provenance import sha256_file
from ..sampling.blocks import centres, pixel_id
from ..sampling.inputs import read_json, verify_manifest
from ..sampling.matched import FEATURES, route
from .common import BASELINE, Study
from .operations import artifact_dir, write_stage
from .records import verify

CLASSES = (1, 2, 3, 4)


def _pairs(settings, prep, matched):
    if not matched:
        return set(), None
    report = verify(settings, matched, "phase2.matched")
    if report["details"]["mode"] != "supported_proxy_pool" or sha256_file(prep) not in {
        r["sha256"] for r in report["inputs"]
    }:
        raise ValueError("Paired features do not belong to this verified preparation")
    table = next(
        settings.local(r["path"])
        for r in report["outputs"]
        if Path(r["path"]).name == "matched_supported.parquet"
    )
    features = pd.read_parquet(table)
    columns = tuple(col for col in features if col in FEATURES)
    if columns != FEATURES or features.duplicated(["year", "pixel_id"]).any():
        raise ValueError("Paired feature schema or pixel uniqueness changed")
    values = features[list(FEATURES)].to_numpy()
    if (
        not np.isfinite(values).all()
        or (values == -9999).any()
        or np.any(np.abs(np.linalg.norm(values[:, :64], axis=1) - 1) > 0.15)
    ):
        raise ValueError("Paired feature values failed validity checks")
    fields = ["year", "pixel_id", "label", "label_source", "split", "block_id", "x", "y"]
    return set(features[fields].itertuples(index=False, name=None)), table


def _check_sites(study, selected):
    unique = selected.drop_duplicates(["year", "pixel_id"])
    if selected.duplicated(["year", "seed", "pixel_id"]).any() or len(unique) != len(
        selected.drop_duplicates(["year", "pixel_id", "label", "label_source", "split", "block_id"])
    ):
        raise ValueError("Duplicate or conflicting training identities")
    frozen = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv", usecols=["pixel_id"])
    if len(set(unique.pixel_id) & set(frozen.pixel_id)) or not unique.split.eq("train").all():
        raise ValueError("Training overlaps the independent reference frame or split")
    if not np.array_equal(
        centres(unique[["col", "north"]], study.grid), unique[["x", "y"]].to_numpy()
    ):
        raise ValueError("Selected training centers do not match frozen affine")
    settings, grid = study.settings, study.grid
    width = settings.values["spatial"]["block_m"] // grid.pixel_m
    minimum = settings.values["spatial"]["exclusion_m"]
    for row in unique.itertuples():
        if row.pixel_id != pixel_id(row.col, row.north):
            raise ValueError("Training pixel identity differs from its grid center")
        bx, by = row.col // width, row.north // width
        block = study.blocks.get((bx, by))
        if block is None or block.split != "train" or row.block_id != block.identifier:
            raise ValueError("Selected point is outside permitted training blocks")
        for dx, dy in product((-1, 0, 1), repeat=2):
            other = study.blocks.get((bx + dx, by + dy))
            if other and other.split != "train":
                xmin, ymin, xmax, ymax = other.bounds
                distance = np.hypot(
                    max(xmin - row.x, row.x - xmax, 0), max(ymin - row.y, row.y - ymax, 0)
                )
                if distance <= minimum:
                    raise ValueError("Selected training point violates the frozen buffer")
    size = next(iter(study.phase1.tiles.values())).size_m
    unique = unique.assign(tile=[route(row, grid, size) for row in unique.itertuples()])
    for (year, tile_id), rows in unique.groupby(["year", "tile"]):
        tile = study.phase1.tiles[tile_id]
        f = study.phase1.read(
            year, tile, grid, ("common_features", "eligible", "dw_candidate", "aoi")
        )
        i, j = rowcol(tile.transform(grid), rows.x, rows.y)
        proxy = rows.label_source.eq("PROXY").to_numpy()
        valid = (f["aoi"][i, j] == 1) & (f["common_features"][i, j] == 1)
        if (
            not valid.all()
            or not (
                (f["eligible"][i, j][proxy] == 1)
                & (f["dw_candidate"][i, j][proxy] == rows.label.to_numpy()[proxy])
            ).all()
        ):
            raise ValueError("Training labels disagree with the frozen predictor and proxy masks")


def budget_rows(settings, feasibility, selected, pairs, *, ceiling, approved):
    cfg = settings.values["experiment"]
    expected = set(product(settings.years, CLASSES, cfg["seeds"], cfg["budgets"]))
    actual = list(
        feasibility[["year", "label", "seed", "budget"]].itertuples(index=False, name=None)
    )
    if set(actual) != expected or len(actual) != len(expected):
        raise ValueError("Incomplete budget-year-class-seed matrix")
    fields = ["year", "pixel_id", "label", "label_source", "split", "block_id", "x", "y"]
    chosen = {
        (year, code, seed): rows.sort_values("rank")
        for (year, code, seed), rows in selected.groupby(["year", "label", "seed"])
    }
    result = []
    for row in feasibility.itertuples(index=False):
        ordered = chosen.get((row.year, row.label, row.seed), selected.iloc[:0])
        if ordered["rank"].tolist() != list(range(1, len(ordered) + 1)):
            raise ValueError("Nested training ranks have a gap or duplicate")
        subset = ordered.head(row.budget)
        xy = subset[["x", "y"]].to_numpy()
        spacing = float(cKDTree(xy).query(xy, k=2)[0][:, 1].min()) if len(xy) > 1 else None
        by_block = subset.block_id.value_counts()
        max_block = int(by_block.max()) if not by_block.empty else 0
        paired = not subset.empty and all(
            r in pairs for r in subset[fields].itertuples(index=False, name=None)
        )
        if (
            len(subset) != row.selected
            or bool(row.available) != (len(subset) == row.budget)
            or max_block > row.budget // 5
            or (spacing is not None and spacing < settings.values["spatial"]["sample_spacing_m"])
        ):
            raise ValueError("Selected nested prefix changed or violates the frozen sampler")
        within_scope = bool(approved and row.budget <= ceiling)
        result.append(
            {
                "year": row.year,
                "class_code": row.label,
                "seed": row.seed,
                "budget": row.budget,
                "available_candidate_count": row.candidate_pixels,
                "supported_approved_candidate_count": row.candidate_pixels
                if row.label != 4 or approved
                else 0,
                "selected": len(subset),
                "reviewed_selected": int(subset.label_source.eq("REVIEWED_TRAIN").sum()),
                "blocks": len(by_block),
                "minimum_spacing_m": spacing,
                "maximum_per_block": max_block,
                "nested_prefix_verified": True,
                "available": bool(row.available),
                "paired_features_verified": bool(paired),
                "labels_permitted": bool(len(subset) and (row.label != 4 or within_scope)),
                "approved_amended_scope": within_scope,
            }
        )
    table = pd.DataFrame(result)
    common = table.groupby("budget").available.all()
    jointly_matched = table.groupby("budget").paired_features_verified.all()
    table["four_class_fit_permitted"] = (
        table.budget.map(common & jointly_matched) & table.approved_amended_scope
    )
    return table


def audit_budgets(settings, *, prep=None, matched=None):
    study = Study.load(settings, full_hash=False)
    path = prep or settings.local(BASELINE)
    report = verify_manifest(settings, path)
    if prep and (
        report["stage"] != "phase2b.prepare_supplement"
        or report["status"] != "PASSED"
        or report["details"].get("state") != "APPROVED"
    ):
        raise ValueError("Budget audit requires Phase 2B approved preparation")
    base = settings.local(report["details"]["directory"])
    approved = bool(prep)
    selected = pd.read_parquet(base / "nested_samples.parquet")
    _check_sites(study, selected)
    pairs, _ = _pairs(settings, path, matched)
    feasibility = pd.read_csv(base / "feasibility.csv")
    table = budget_rows(
        settings,
        feasibility,
        selected,
        pairs,
        ceiling=report["details"].get("approved_budget_ceiling", 0),
        approved=approved,
    )
    artifacts = [path, *([matched] if matched else [])]
    dest = artifact_dir(settings, "budgets", [Path(__file__), *artifacts])
    if (dest / "manifest.json").is_file():
        manifest = dest / "manifest.json"
        return manifest, verify(settings, manifest, "phase2b.budgets")["details"]
    file = dest / "budget_readiness.csv"
    table.to_csv(file, index=False)
    first = table[table.budget.eq(50)]
    details = {
        "state": "APPROVED" if approved else "BLOCKED",
        "actual_class4_approved_sites": {
            str(year): int(
                feasibility[
                    (feasibility.year == year) & (feasibility.label == 4)
                ].candidate_pixels.max()
            )
            for year in settings.years
        },
        "budget_rows": len(table),
        "comparison_years": list(settings.years),
        "first_budget_seed_support": first.groupby("year")
        .apply(lambda data: int(data.groupby("seed").available.all().sum()), include_groups=False)
        .to_dict(),
        "fit_permitted_budgets": sorted(
            int(v) for v in table.loc[table.four_class_fit_permitted, "budget"].unique()
        ),
        "phase2b_approved_preparation": approved,
        "complete_paired_features": bool(matched),
        "paired_match_scope": (
            ("APPROVED_AMENDMENT" if approved else "FROZEN_BASELINE")
            if matched
            else "PENDING_MATCH"
        ),
    }
    # JSON objects must have equivalent key types when reproduced.
    details["first_budget_seed_support"] = {
        str(k): v for k, v in details["first_budget_seed_support"].items()
    }
    return write_stage(
        settings, dest, "phase2b.budgets", artifacts, [file], details, data_status="real"
    )


def _verify_tile_masks(settings, study, model_info, inference):
    family, year = model_info["family"], model_info["year"]
    valid_key = "alpha_valid" if family == "alphaearth" else "s2_valid"
    for entry in inference["outputs"]:
        file = settings.local(entry["path"])
        tile_id = file.stem.removesuffix("_class").removesuffix("_confidence")
        tile = study.phase1.tiles[tile_id]
        expected = study.phase1.read(year, tile, study.grid, (valid_key,))[valid_key] == 1
        sentinel = 0 if file.stem.endswith("_class") else -9999
        with rasterio.open(file) as src:
            if (
                src.transform != tile.transform(study.grid)
                or src.crs.to_string() != study.grid.crs
                or src.nodata != sentinel
                or not np.array_equal(src.read(1) != sentinel, expected)
                or src.tags().get("model_id") != model_info["model_id"]
            ):
                raise ValueError(f"Inference mask, alignment, or identity differs: {file.name}")


def execute_models(settings, prep, matched, budget_audit, *, budget, seed, tile, full=False):
    readiness = verify(settings, budget_audit, "phase2b.budgets")
    if budget not in readiness["details"]["fit_permitted_budgets"] or not {
        sha256_file(prep),
        sha256_file(matched),
    } <= {r["sha256"] for r in readiness["inputs"]}:
        raise ValueError(
            "BLOCKED: no approved, matched common four-class budget for model execution"
        )
    study = Study.load(settings, full_hash=False)
    if seed not in settings.values["experiment"]["seeds"] or tile not in study.phase1.tiles:
        raise ValueError("Choose a frozen seed and an existing Phase 1 smoke tile")
    files = [prep, matched, budget_audit]
    dest = artifact_dir(
        settings,
        "models",
        [Path(__file__), *files],
        {"budget": budget, "seed": seed, "tile": tile, "full": full},
    )
    manifest = dest / "manifest.json"
    if manifest.is_file():
        existing = verify(settings, manifest, "phase2b.models")
        for row in existing["outputs"]:
            path = settings.local(row["path"])
            if path.name == "city_manifest.json":
                verify(settings, path, "phase2.infer")
        return manifest, existing["details"]
    models = []
    results = []
    outputs = []
    bounded = []
    for year in settings.years:
        pair = []
        for family in FAMILIES:
            artifact, model_file = fit_research(
                settings, prep, matched, family, "rf", year, budget=budget, seed=seed
            )
            _, info = load_model(model_file.parent)
            if info["data_status"] != "real" or info["classifier"] != "rf":
                raise ValueError("Only verified genuine RF models may enter inference")
            pair.append(info["coordinate_label_sha256"])
            models.append(
                {
                    "model_id": info["model_id"],
                    "year": year,
                    "family": family,
                    "coordinate_label_sha256": pair[-1],
                    "fitting_seconds": info["fitting_s"],
                    "metadata": model_file.relative_to(settings.root).as_posix(),
                }
            )
            outputs.extend([artifact, model_file])
            trials = []
            for label in ("bounded_a", "bounded_b"):
                # Both trials verify the same tile using independent output directories.
                target = dest / label / f"{year}_{family}"
                trial, stats = infer_city(
                    settings,
                    study.phase1.path,
                    model_file.parent,
                    tiles=[tile],
                    output_directory=target,
                )
                if stats["failed"] or stats["verified"] != 1:
                    raise ValueError("Bounded inference failed")
                doc = verify(settings, trial, "phase2.infer")
                _verify_tile_masks(settings, study, info, doc)
                trials.append({Path(r["path"]).name: r["sha256"] for r in doc["outputs"]})
                outputs.append(trial)
            if trials[0] != trials[1]:
                raise ValueError(
                    "Independent equivalent bounded predictions have different checksums"
                )
            journal = read_json(dest / "bounded_a" / f"{year}_{family}" / f"{tile}.json")
            bounded.append((model_file, info))
            results.append(
                {
                    "year": year,
                    "family": family,
                    "bounded_verified": True,
                    "repeat_checksums_identical": True,
                    "bounded_prediction_seconds": journal["prediction_s"],
                }
            )
        if len(set(pair)) != 1:
            raise ValueError("Feature families used different training coordinates or labels")
    if full:
        for (model_file, _info), row in zip(bounded, results, strict=True):
            city, stats = infer_city(settings, study.phase1.path, model_file.parent)
            if not stats["full_area"]:
                raise ValueError("Citywide inference is incomplete")
            outputs.append(city)
            row["citywide_verified"] = True
    else:
        for row in results:
            row["citywide_verified"] = False
    details = {
        "state": "VERIFIED_WITH_REAL_DATA",
        "budget": budget,
        "seed": seed,
        "models": models,
        "inference": results,
        "citywide_verified": full,
    }
    # Each retry reads checked model and raster files. Keep the first verified result as evidence.
    return write_stage(
        settings, dest, "phase2b.models", files, outputs, details, data_status="real"
    )
