"""Paired held-out proxy metrics with frozen spatial blocks."""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol
from threadpoolctl import threadpool_limits

from ..classification.models import FAMILIES, load_model
from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.blocks import split_distance
from ..sampling.inputs import verify_manifest
from .common import EVIDENCE, STANDARD, checked, finish, member, run_dir
from .design import protocol


def confusion(y, p):
    return np.bincount(
        (np.asarray(y, dtype="int64") - 1) * 4 + np.asarray(p, dtype="int64") - 1, minlength=16
    ).reshape(4, 4)


def rates(cm):
    diag = np.diagonal(cm, axis1=-2, axis2=-1).astype(float)
    support = cm.sum(axis=-1)
    predicted = cm.sum(axis=-2)

    def div(a, b):
        return np.divide(a, b, out=np.full_like(a, np.nan, dtype=float), where=b != 0)

    observed = support > 0
    recall = div(diag, support)
    precision = div(diag, predicted)
    f1 = div(2 * diag, support + predicted)
    return {
        "overall_proxy_agreement": div(diag.sum(-1), support.sum(-1)),
        "macro_f1": div(np.where(observed, f1, 0).sum(-1), observed.sum(-1)),
        "balanced_accuracy": div(np.where(observed, recall, 0).sum(-1), observed.sum(-1)),
        "recall": recall,
        "precision": precision,
        "f1": f1,
        "support": support,
        "predicted": predicted,
    }


def paired_bootstrap(a, b, draws, seed):
    """Resample geographic blocks jointly for all paired seeds and both families."""
    if a.shape != b.shape or a.ndim != 4 or a.shape[1] < 2:
        raise ValueError("Paired bootstrap requires identical model seeds and at least two blocks")
    rng = np.random.default_rng(seed)
    multiplicities = rng.multinomial(a.shape[1], np.full(a.shape[1], 1 / a.shape[1]), size=draws)
    x = np.einsum("db,sbij->dsij", multiplicities, a, optimize=True)
    y = np.einsum("db,sbij->dsij", multiplicities, b, optimize=True)
    rx, ry = rates(x), rates(y)
    ori_x, ori_y = rates(a.sum(axis=1)), rates(b.sum(axis=1))
    out = []
    for key in ("overall_proxy_agreement", "macro_f1", "balanced_accuracy"):
        paired = ori_x[key] - ori_y[key]
        simulated = (rx[key] - ry[key]).mean(axis=1)
        complete = (x.sum(axis=-1) > 0).all(axis=(-1, -2)) & (y.sum(axis=-1) > 0).all(axis=(-1, -2))
        # Preserve four-class meaning; drop bootstrap replicates missing an observed class.
        if not (a.sum(axis=(0, 1, 3)) > 0).all():
            complete[:] = False
        lo, hi = (
            np.quantile(simulated[complete], [0.025, 0.975]) if complete.any() else (np.nan, np.nan)
        )
        out.append(
            {
                "metric": key,
                "alpha_minus_sentinel_mean": float(np.mean(paired)),
                "paired_seed_median": float(np.median(paired)),
                "paired_seed_sd": float(np.std(paired, ddof=1)) if len(paired) > 1 else None,
                "ci_2_5": lo,
                "ci_97_5": hi,
                "blocks": a.shape[1],
                "seeds": a.shape[0],
                "bootstrap_seed": seed,
                "bootstrap_draws": draws,
                "usable_draws": int(complete.sum()),
            }
        )
    return out


def _predict(settings, row, by_year):
    selected = by_year[row.year]
    directory = settings.local(row.metadata).parent
    model, info = load_model(directory)
    if info["label_provenance"] != "AUTO_PROXY_TRAIN" or info["points_sha256"] != row.points_sha256:
        raise ValueError("Model label provenance or training identity changed")
    t = time.perf_counter()
    scores = model.predict_proba(selected[list(FAMILIES[row.family])].to_numpy(dtype=float))
    seconds = time.perf_counter() - t
    if tuple(model.classes_) != (1, 2, 3, 4) or not np.isfinite(scores).all():
        raise ValueError("Invalid four-class output")
    pred = model.classes_[scores.argmax(1)]
    y = selected.label.to_numpy()
    cm = confusion(y, pred)
    r = rates(cm)
    identity = {
        k: getattr(row, k) for k in ("method", "year", "budget", "seed", "family", "classifier")
    }
    summary = {
        **identity,
        **{k: float(r[k]) for k in ("overall_proxy_agreement", "macro_f1", "balanced_accuracy")},
        "fitting_seconds": row.fitting_seconds,
        "prediction_seconds": seconds,
        "model_size_bytes": row.model_size_bytes,
        "support": len(y),
        "supported_classes": int((r["support"] > 0).sum()),
        "model_id": info["model_id"],
        "training_points_sha256": row.points_sha256,
        "provenance": STANDARD,
    }
    classes = [
        {
            **identity,
            "class_code": i + 1,
            **{k: float(r[k][i]) for k in ("precision", "recall", "f1", "support", "predicted")},
            "provenance": STANDARD,
        }
        for i in range(4)
    ]
    matrix = [
        {
            **identity,
            "target": i + 1,
            "prediction": j + 1,
            "count": int(cm[i, j]),
            "provenance": STANDARD,
        }
        for i in range(4)
        for j in range(4)
    ]
    table = selected[["year", "pixel_id", "block_id", "label"]].copy()
    table = table.assign(
        **{k: v for k, v in identity.items() if k != "year"},
        predicted=pred,
        max_score=scores.max(1),
    )
    return summary, classes, matrix, table


def worldcover_comparison(code, target):
    """Compare only valid WorldCover classes with a documented study-class mapping."""
    mapped = {50: 1, 10: 2, 20: 2, 30: 2, 40: 2, 80: 3, 60: 4}
    group = mapped.get(code)
    if group is None:
        return 0, "NO_DATA" if code in (0, -9999) else "UNMAPPED_CLASS", None
    return group, "COMPARABLE", bool(target == group)


def _worldcover(study, targets, manifest):
    files = {
        Path(row["path"]).stem: study.settings.local(row["path"]) for row in manifest["outputs"]
    }
    records = []
    for (year, tile_id), subset in targets.groupby(["year", "tile_id"]):
        tile = study.phase1.tiles[tile_id]
        version = 2020 if year == 2019 else 2021
        with rasterio.open(files[f"{year}_{tile_id}"]) as src:
            arr = src.read(src.descriptions.index(f"wc{version}") + 1)
        i, j = rowcol(tile.transform(study.grid), subset.x, subset.y)
        for (_, row), code in zip(subset.iterrows(), arr[i, j], strict=True):
            group, comparison, match = worldcover_comparison(int(code), int(row.label))
            records.append(
                {
                    "year": year,
                    "worldcover_year": version,
                    "pixel_id": row.pixel_id,
                    "target": int(row.label),
                    "worldcover_code": int(code),
                    "worldcover_group": group,
                    "comparison_status": comparison,
                    "context_agreement": match,
                }
            )
    cross = pd.DataFrame(records)
    cross["context_agreement"] = cross.context_agreement.astype("boolean")
    cross["state"] = "OUT_OF_YEAR_CONTEXT_ONLY"
    return cross


def evaluate(settings, model_path, design_path, features_path, split, unlock_path=None, workers=4):
    models = checked(settings, model_path, "models")
    targets = checked(settings, design_path, "design_" + split)
    pairs = checked(settings, features_path, "matched_" + split)
    cfg_path, cfg = protocol(settings)
    if pairs["details"]["design_sha256"] != sha256_file(design_path):
        raise ValueError("Evaluation design and paired features differ")
    if split == "final":
        if not unlock_path:
            raise ValueError("Final evaluation requires its frozen unlock token")
        freeze = checked(settings, unlock_path, "unlock")
        if freeze["details"]["models_frozen_sha256"] != sha256_file(model_path) or sha256_file(
            unlock_path
        ) not in {r["sha256"] for r in targets["inputs"]}:
            raise ValueError("Final evaluation token belongs to another frozen model set or design")
    elif split != "calibration":
        raise ValueError("Evaluation can use calibration or final only")
    train_input = next(
        settings.local(r["path"]) for r in models["inputs"] if "/design_train_" in r["path"]
    )
    train_design = checked(settings, train_input, "design_train")
    train = pd.read_parquet(member(settings, train_design, "points.parquet"))
    target = pd.read_parquet(member(settings, targets, "points.parquet"))
    actual_label = "AUTO_PROXY_TEST" if split == "final" else "AUTO_PROXY_VALIDATION"
    if (
        set(train.block_id) & set(target.block_id)
        or set(train.pixel_id) & set(target.pixel_id)
        or not target.split.eq(split).all()
        or target.duplicated(["year", "pixel_id"]).any()
    ):
        raise ValueError("Spatial evaluation split overlap")
    paired = pd.read_parquet(member(settings, pairs, "paired_features.parquet"))
    joined = target.merge(paired, on=["year", "pixel_id", "x", "y"], validate="one_to_one")
    if len(joined) != len(target):
        raise ValueError("Evaluation locations changed on joining predictors")
    by_year = {y: s for y, s in joined.groupby("year")}
    e_path = settings.local(EVIDENCE)
    study = Study.load(settings, full_hash=False)
    distances = split_distance(
        {name: df[["col", "north"]].to_numpy() for name, df in [("train", train), (split, target)]},
        study.grid,
    )
    if min(distances.values()) <= 2 * settings.values["spatial"]["exclusion_m"]:
        raise ValueError("The selected evaluation frame is too close to training")
    inputs = [
        model_path,
        design_path,
        features_path,
        cfg_path,
        e_path,
        *([unlock_path] if unlock_path else []),
    ]
    root = run_dir(settings, "evaluate_" + split, inputs, [Path(__file__)])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(
            settings, root / "manifest.json", "evaluate_" + split
        )["details"]
    specs = pd.read_csv(member(settings, models, "model_index.csv"))

    def predict(row):
        return _predict(settings, row, by_year)

    with threadpool_limits(limits=1), ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(predict, specs.itertuples(index=False)))
    predictions = pd.concat([x[3] for x in results], ignore_index=True)
    heads = ["method", "year", "budget", "classifier"]
    paired_rows = []
    for key, experiment in predictions.groupby(heads, sort=True):
        site_index = sorted(experiment.block_id.unique())
        paired = {}
        for k, tab in experiment.groupby(["family", "seed"]):
            blockwise = {b: confusion(f.label, f.predicted) for b, f in tab.groupby("block_id")}
            paired[k] = np.stack([blockwise[b] for b in site_index])
        seeds = sorted(set(experiment.seed))
        a = np.stack([paired["alphaearth", s] for s in seeds])
        b = np.stack([paired["sentinel", s] for s in seeds])
        for row in paired_bootstrap(
            a, b, cfg["bootstrap_draws"], settings.values["experiment"]["bootstrap_seed"]
        ):
            paired_rows.append(
                {**dict(zip(heads, key, strict=True)), **row, "provenance": STANDARD}
            )
    metrics = pd.DataFrame([x[0] for x in results])
    counts = metrics.groupby([*heads, "family"], as_index=False).agg(
        seed_count=("seed", "size"),
        macro_f1_mean=("macro_f1", "mean"),
        macro_f1_sd=("macro_f1", "std"),
        balanced_accuracy_mean=("balanced_accuracy", "mean"),
        balanced_accuracy_sd=("balanced_accuracy", "std"),
        fitting_seconds_mean=("fitting_seconds", "mean"),
        fitting_seconds_sd=("fitting_seconds", "std"),
    )
    counts["provenance"] = STANDARD
    levels = []
    for key, tab in counts.groupby(["year", "method", "classifier", "family"]):
        full = tab[tab.seed_count == len(settings.values["experiment"]["seeds"])]
        for threshold in cfg["proxy_agreement_thresholds"]:
            supported = full[full.macro_f1_mean >= threshold]
            levels.append(
                {
                    **dict(zip(["year", "method", "classifier", "family"], key, strict=True)),
                    "proxy_macro_f1_threshold": threshold,
                    "first_observed_budget": int(supported.budget.min())
                    if len(supported)
                    else None,
                    "provenance": STANDARD,
                }
            )
    cross = _worldcover(study, target, verify_manifest(settings, e_path))
    out = {
        "proxy_metrics.csv": metrics,
        "per_class_proxy_metrics.csv": pd.DataFrame([row for x in results for row in x[1]]),
        "proxy_confusions.csv": pd.DataFrame([row for x in results for row in x[2]]),
        "proxy_predictions.parquet": predictions.assign(
            label_source=actual_label, provenance=STANDARD
        ),
        "paired_block_bootstrap.csv": pd.DataFrame(paired_rows),
        "learning_curves.csv": counts,
        "observed_label_efficiency.csv": pd.DataFrame(levels),
        "worldcover_context.csv": cross,
    }
    files = []
    for name, table in out.items():
        file = root / name
        if file.suffix == ".parquet":
            table.to_parquet(file, index=False)
        else:
            table.to_csv(file, index=False)
        files.append(file)
    return finish(
        settings,
        root,
        "evaluate_" + split,
        inputs,
        files,
        {
            "split": split,
            "caveat": STANDARD,
            "site_years": len(joined),
            "models_evaluated": len(metrics),
            "support": joined.groupby(["year", "label"])
            .size()
            .rename("n")
            .reset_index()
            .to_dict("records"),
            "spatial_distances_m": distances,
            "evaluation_label_source": actual_label,
            "source_independence": False,
        },
    )
