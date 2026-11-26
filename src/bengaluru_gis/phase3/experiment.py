"""Freeze real proxy-supervised model fits before the held-out labels are revealed."""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from ..classification.models import FAMILIES, MODELS, fit_model, save_model
from ..provenance import fingerprint, sha256_file, write_json
from ..sampling.inputs import read_json
from .common import STANDARD, checked, finish, member, run_dir
from .design import protocol

JOIN = ["year", "pixel_id", "x", "y"]


def combinations(matrix):
    support = matrix.groupby(["method", "year", "seed", "budget"]).available.all()
    planned = []
    for key, ok in support.items():
        for family, name in product(FAMILIES, MODELS):
            method, year, seed, budget = key
            planned.append(
                {
                    "method": method,
                    "year": int(year),
                    "seed": int(seed),
                    "budget": int(budget),
                    "family": family,
                    "classifier": name,
                    "eligible": bool(ok),
                }
            )
    return planned


def nested_training(selected, matched, row):
    points = selected[
        selected.method.eq(row["method"])
        & selected.year.eq(row["year"])
        & selected.seed.eq(row["seed"])
        & selected["rank"].le(row["budget"])
    ].sort_values(["label", "rank"], kind="stable")
    if (
        len(points) != 4 * row["budget"]
        or points.pixel_id.duplicated().any()
        or not points.split.eq("train").all()
        or not points.label_source.eq("AUTO_PROXY_TRAIN").all()
    ):
        raise ValueError("Training membership, labels, or partition drifted")
    linked = points.merge(matched, on=JOIN, validate="one_to_one", sort=False)
    if len(linked) != len(points):
        raise ValueError("Model would omit a declared training coordinate")
    return linked


def _work(root, settings, row, points, source_files, proof):
    model_dir = (
        root
        / "artifacts"
        / row["method"]
        / f"{row['year']}_{row['seed']}_{row['budget']}"
        / f"{row['family']}_{row['classifier']}"
    )
    journal = model_dir / "journal.json"
    model_dir.mkdir(parents=True, exist_ok=True)
    job = model_dir / "model.joblib"
    metadata = model_dir / "model.json"
    signature = fingerprint(points[["year", "pixel_id", "label"]].to_dict("records"))
    if journal.exists() and job.exists() and metadata.exists():
        prior = read_json(journal)
        if (
            prior["status"] == "VERIFIED"
            and prior["model_sha256"] == sha256_file(job)
            and prior["metadata_sha256"] == sha256_file(metadata)
            and prior["points_sha256"] == signature
        ):
            return prior
    try:
        write_json(journal, {"status": "RUNNING", "points_sha256": signature})
        model, info = fit_model(
            points,
            row["family"],
            row["classifier"],
            row["seed"],
            expected_budget=row["budget"],
            automatic_protocol=proof["protocol_sha256"],
        )
        info.update(
            label_provenance="AUTO_PROXY_TRAIN",
            label_strategy=row["method"],
            points_sha256=signature,
            protocol_evidence=STANDARD,
            **proof,
        )
        artifact, meta = save_model(model_dir, model, info, source_files)
        result = {
            **row,
            "status": "VERIFIED",
            "points_sha256": signature,
            "model": artifact.relative_to(settings.root).as_posix(),
            "metadata": meta.relative_to(settings.root).as_posix(),
            "journal": journal.relative_to(settings.root).as_posix(),
            "model_size_bytes": artifact.stat().st_size,
            "fitting_seconds": info["fitting_s"],
            "model_sha256": sha256_file(artifact),
            "metadata_sha256": sha256_file(meta),
        }
        write_json(journal, result)
        return result
    except Exception as exc:
        write_json(
            journal,
            {**row, "status": "FAILED", "exception": type(exc).__name__, "reason": str(exc)},
        )
        raise


def train(settings, design_path, features_path, workers=6):
    design = checked(settings, design_path, "design_train")
    features = checked(settings, features_path, "matched_train")
    cfg_path, cfg = protocol(settings)
    if features["details"]["design_sha256"] != sha256_file(design_path) or sha256_file(
        cfg_path
    ) not in {r["sha256"] for r in design["inputs"]}:
        raise ValueError("Training geometry, matching, and the frozen protocol do not agree")
    inputs = [cfg_path, design_path, features_path]
    model_code = Path(__file__).parents[1] / "classification" / "models.py"
    root = run_dir(settings, "models", inputs, [Path(__file__), model_code])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(settings, root / "manifest.json", "models")[
            "details"
        ]
    if not design["details"]["common_budgets"][cfg["primary"]]:
        raise ValueError("No paired four-class budget under the primary automated recipe")
    proof = {
        "protocol_sha256": sha256_file(cfg_path),
        "training_design_sha256": sha256_file(design_path),
        "paired_features_sha256": sha256_file(features_path),
    }
    matrix = pd.read_csv(member(settings, design, "feasibility.csv"))
    jobs = combinations(matrix)
    declared = root / "execution_plan.csv"
    pd.DataFrame(jobs).to_csv(declared, index=False)
    supported = [r for r in jobs if r["eligible"]]
    chosen_map = max(design["details"]["common_budgets"][cfg["primary"]])
    seed = settings.values["experiment"]["seeds"][0]
    supported.sort(
        key=lambda r: not (
            r["method"] == cfg["primary"]
            and r["budget"] == chosen_map
            and r["seed"] == seed
            and r["classifier"] == "rf"
        )
    )
    selections = pd.read_parquet(member(settings, design, "selections.parquet"))
    matched = pd.read_parquet(member(settings, features, "paired_features.parquet"))
    fit_groups = {}
    for row in supported:
        key = tuple(row[k] for k in ("method", "year", "seed", "budget"))
        if key not in fit_groups:
            fit_groups[key] = nested_training(selections, matched, row)
    started = time.perf_counter()
    rows = []
    with threadpool_limits(limits=1), ThreadPoolExecutor(max_workers=workers) as pool:
        work = {
            pool.submit(
                _work,
                root,
                settings,
                r,
                fit_groups[tuple(r[k] for k in ("method", "year", "seed", "budget"))],
                inputs,
                proof,
            ): r
            for r in supported
        }
        for f in as_completed(work):
            try:
                rows.append(f.result())
                if len(rows) % 100 == 0:
                    print(f"verified {len(rows)}/{len(supported)} models", flush=True)
            except Exception as exc:
                rows.append({**work[f], "status": "FAILED", "reason": str(exc)})
    table = pd.DataFrame(rows).sort_values(
        ["method", "year", "seed", "budget", "family", "classifier"]
    )
    results = root / "model_index.csv"
    table.to_csv(results, index=False)
    failed = table[table.status.ne("VERIFIED")]
    if not failed.empty:
        failed.to_csv(root / "failed_models.csv", index=False)
        raise ValueError(f"{len(failed)} model fits failed; resumable run at {root}")
    if not table.groupby(["method", "year", "seed", "budget"]).points_sha256.nunique().eq(1).all():
        raise ValueError("Feature families or classifiers did not share samples")
    paths = [settings.local(p) for col in ("model", "metadata", "journal") for p in table[col]]
    return finish(
        settings,
        root,
        "models",
        inputs,
        [declared, results, *paths],
        {
            "protocol": cfg["protocol"],
            "models_verified": len(table),
            "fit_jobs_unsupported": len(jobs) - len(table),
            "fit_failures": 0,
            "execution_wall_seconds": time.perf_counter() - started,
            "mapping_strategy": cfg["primary"],
            "mapping_budget": chosen_map,
            "mapping_seed": seed,
            "final_targets_loaded": False,
            "paired_coordinates": True,
            "caveat": STANDARD,
        },
    )


def unlock(settings, model_path, calibration_path):
    cfg_path, cfg = protocol(settings)
    models = checked(settings, model_path, "models")
    calibration = checked(settings, calibration_path, "evaluate_calibration")
    model_sha = sha256_file(model_path)
    if model_sha not in {r["sha256"] for r in calibration["inputs"]}:
        raise ValueError("Calibration does not belong to the frozen model set")
    inputs = [cfg_path, model_path, calibration_path]
    root = run_dir(settings, "unlock", inputs, [Path(__file__)])
    return finish(
        settings,
        root,
        "unlock",
        inputs,
        [],
        {
            "protocol": cfg["protocol"],
            "primary": cfg["primary"],
            "models_frozen_sha256": model_sha,
            "map_selection": {
                "method": cfg["primary"],
                "seed": models["details"]["mapping_seed"],
                "budget": models["details"]["mapping_budget"],
                "classifier": "rf",
            },
            "final_evaluation_authority": "READ_ONLY_AUTOMATED_PROXY_EVALUATION",
            "final_outcomes_used_for_recipe_selection": False,
        },
    )
