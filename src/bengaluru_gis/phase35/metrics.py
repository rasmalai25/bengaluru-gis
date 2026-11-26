"""Independent reconstruction of the factorial experiment, metrics and paired block intervals."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from ..classification.models import load_model
from ..datasets import EMBEDDING_BANDS
from ..features.spectral import S2_FEATURES
from ..provenance import fingerprint
from ..sampling.inputs import read_json, verify_manifest
from .common import (
    CLASSES,
    DESIGN,
    ESTIMATORS,
    FAMILIES,
    KEY,
    PAIR,
    demand,
    file,
    inputs,
    record,
    stage_dir,
    tables,
)

METRICS = ("overall_proxy_agreement", "macro_f1", "balanced_accuracy")
PIXEL = ["year", "pixel_id", "label", "block_id"]


def expect_grid(config, years, experiment):
    methods = [config["primary"], *config["alternatives"]]
    return set(
        product(methods, years, experiment["budgets"], experiment["seeds"], FAMILIES, ESTIMATORS)
    )


def unique(df, keys):
    demand(
        not df[keys].isna().any().any() and not df.duplicated(keys).any(),
        f"Duplicate or missing identities across {keys}",
    )
    return df.set_index(keys).sort_index()


def absolute_delta(current, original, keys, names):
    a, b = unique(current, keys), unique(original, keys)
    demand(a.index.equals(b.index), f"Membership mismatch comparing {names}")
    delta = {}
    for name in names:
        x = a[name].to_numpy(dtype=float)
        y = b[name].to_numpy(dtype=float)
        demand(
            np.array_equal(np.isnan(x), np.isnan(y)), f"Missing-score disposition changed: {name}"
        )
        finite = np.isfinite(x) & np.isfinite(y)
        delta[name] = float(np.max(np.abs(x[finite] - y[finite]), initial=0))
        demand(
            np.allclose(x, y, atol=2e-12, rtol=0, equal_nan=True),
            f"Archived numerical mismatch: {name}",
        )
    return delta


def score(matrix):
    """An explicit four-class score from row and column marginals."""
    a = np.asarray(matrix)
    tp = np.diagonal(a, axis1=-2, axis2=-1).astype(float)
    actual = a.sum(axis=-1)
    emitted = a.sum(axis=-2)

    def divide(x, y):
        return np.divide(x, y, out=np.full(np.shape(x), np.nan), where=y != 0)

    recall = divide(tp, actual)
    precision = divide(tp, emitted)
    f1 = divide(2 * tp, actual + emitted)
    valid = actual > 0

    def macro(values):
        return divide(np.where(valid, values, 0).sum(axis=-1), valid.sum(axis=-1))

    # Macro precision uses four fixed classes and a zero contribution for classes never emitted.
    mp = np.nan_to_num(precision).mean(axis=-1)
    return dict(
        overall_proxy_agreement=divide(tp.sum(axis=-1), actual.sum(axis=-1)),
        macro_f1=macro(f1),
        balanced_accuracy=macro(recall),
        macro_precision=mp,
        macro_recall=macro(recall),
        precision=precision,
        recall=recall,
        f1=f1,
        support=actual,
        predicted=emitted,
    )


def confusion(target, predicted):
    target, predicted = np.asarray(target), np.asarray(predicted)
    demand(
        np.isin(target, CLASSES).all() and np.isin(predicted, CLASSES).all(), "Invalid class code"
    )
    return np.array(
        [[np.count_nonzero((target == y) & (predicted == p)) for p in CLASSES] for y in CLASSES]
    )


def bootstrap(a, b, draws, seed, *, independent=False):
    """Keep the same geographic draw across both features and every training seed."""
    demand(
        a.shape == b.shape
        and a.ndim == 4
        and a.shape[1] > 1
        and np.array_equal(a.sum(-1), b.sum(-1)),
        "Unpaired geographic block support",
    )
    nseeds, blocks = a.shape[:2]
    rng = np.random.default_rng(seed)
    if independent:
        sample = rng.integers(0, blocks, size=(draws, blocks))
        weights = np.stack([np.bincount(row, minlength=blocks) for row in sample])
    else:
        # Original random-number stream, with independent matrix multiplication and scoring.
        weights = rng.multinomial(blocks, [1 / blocks] * blocks, size=draws)

    def resample(x):
        flat = x.transpose(1, 0, 2, 3).reshape(blocks, -1)
        return (weights @ flat).reshape(draws, nseeds, 4, 4)

    aa, bb = resample(a), resample(b)
    keep = (aa.sum(axis=-1) > 0).all(axis=(1, 2))
    first, second = score(aa), score(bb)
    observed_a, observed_b = score(a.sum(axis=1)), score(b.sum(axis=1))
    rows = []
    for stat in METRICS:
        values = observed_a[stat] - observed_b[stat]
        d = (first[stat][keep] - second[stat][keep]).mean(axis=1)
        bounds = np.percentile(d, [2.5, 97.5], method="linear") if len(d) else (np.nan, np.nan)
        rows.append(
            dict(
                metric=stat,
                alpha_minus_sentinel_mean=values.mean(),
                paired_seed_median=np.median(values),
                paired_seed_sd=values.std(ddof=1) if nseeds > 1 else np.nan,
                ci_2_5=bounds[0],
                ci_97_5=bounds[1],
                blocks=blocks,
                seeds=nseeds,
                bootstrap_seed=seed,
                bootstrap_draws=draws,
                usable_draws=int(keep.sum()),
            )
        )
    return rows


def _plans(settings, cfg, feasibility, selections, declared, index):
    expected = expect_grid(cfg, settings.years, settings.values["experiment"])
    plan = unique(declared, KEY)
    models = unique(index, KEY)
    demand(set(plan.index) == expected, "Declared matrix is missing or adding factorial cells")
    rank = selections.groupby(["method", "year", "seed", "label"])["rank"].agg(["max", "size"])
    demand(rank["max"].eq(rank["size"]).all(), "Missing ranks in training")
    observed = []
    for row in feasibility.itertuples(index=False):
        max_rank = rank["size"].get((row.method, row.year, row.seed, row.class_code), 0)
        demand(
            min(max_rank, row.budget) == row.selected
            and (row.selected == row.budget) == row.available,
            f"Incorrect registered feasibility for {row}",
        )
        observed.append(row.selected == row.budget)
    eligibility = (
        feasibility.assign(enough=observed)
        .groupby(DESIGN)
        .agg(classes=("class_code", "nunique"), eligible=("enough", "all"))
    )
    demand(eligibility.classes.eq(4).all(), "A feasibility cell lacks a class record")
    eligible_keys = {k for k in expected if bool(eligibility.loc[k[:4], "eligible"])}
    demand(
        set(plan[plan.eligible].index) == eligible_keys == set(models.index)
        and index.status.eq("VERIFIED").all(),
        "Archived fitted matrix differs from independent label-prefix eligibility",
    )
    expected_ids = {}
    for k in eligibility[eligibility.eligible].index:
        method, year, budget, seed = k
        f = selections[
            selections.method.eq(method)
            & selections.year.eq(year)
            & selections.seed.eq(seed)
            & selections["rank"].le(budget)
        ]
        f = f.sort_values(["label", "rank"], kind="stable")
        demand(
            len(f) == budget * 4
            and f.pixel_id.is_unique
            and f.label_source.eq("AUTO_PROXY_TRAIN").all(),
            "Invalid train membership",
        )
        expected_ids[k] = fingerprint(f[["year", "pixel_id", "label"]].to_dict("records"))
    demand(
        all(
            row.points_sha256 == expected_ids[tuple(getattr(row, k) for k in DESIGN)]
            for row in index.itertuples(index=False)
        ),
        "Fitted training point signatures differ",
    )
    reasons = (
        feasibility[~feasibility.available]
        .groupby(DESIGN)
        .class_code.agg(lambda s: ",".join(map(str, sorted(s))))
    )
    result = declared.merge(
        reasons.rename("insufficient_classes").reset_index(), on=DESIGN, how="left"
    )
    demand(
        result.eligible.eq(result.insufficient_classes.isna()).all(),
        "Unsupported fit class reason absent",
    )
    return result


def prediction_membership(predictions, target, index):
    demand(not predictions.duplicated([*KEY, "pixel_id"]).any(), "Duplicate prediction event")
    demand(
        predictions.label_source.eq("AUTO_PROXY_TEST").all()
        and predictions.predicted.isin(CLASSES).all()
        and predictions.label.isin(CLASSES).all()
        and predictions.max_score.between(0, 1).all(),
        "Invalid prediction class, provenance or score",
    )
    frozen = unique(target, ["year", "pixel_id"])[["label", "block_id"]]
    seen = predictions[PIXEL].drop_duplicates()
    demand(
        unique(seen, ["year", "pixel_id"]).equals(
            frozen.astype(seen[["label", "block_id"]].dtypes.to_dict())
        ),
        "Prediction target labels or coordinate identity disagree with the sealed final design",
    )
    counts = predictions.groupby(KEY, sort=True).size()
    golden = unique(index, KEY)
    demand(
        counts.index.equals(golden.index)
        and (
            counts.to_numpy()
            == counts.index.get_level_values("year").map(target.groupby("year").size()).to_numpy()
        ).all(),
        "A fitted model lacks the complete common held-out frame",
    )


def _archive_replay(settings, index, matched, predictions, model_report):
    registry = {r["path"]: r["sha256"] for r in model_report["outputs"]}
    families = {"alphaearth": list(EMBEDDING_BANDS), "sentinel": list(S2_FEATURES)}
    by_year = {y: g.set_index("pixel_id").sort_index() for y, g in matched.groupby("year")}
    predicted = {
        k: f.set_index("pixel_id").sort_index()[["predicted", "max_score"]]
        for k, f in predictions.groupby(KEY)
    }

    def run(row):
        k = tuple(getattr(row, n) for n in KEY)
        demand(
            registry[row.model] == row.model_sha256
            and registry[row.metadata] == row.metadata_sha256,
            "Model or metadata hash differs from the protected model manifest",
        )
        meta_path = settings.local(row.metadata)
        model, meta = load_model(meta_path.parent)
        demand(
            meta["label_strategy"] == row.method
            and meta["points_sha256"] == row.points_sha256
            and meta["label_provenance"] == "AUTO_PROXY_TRAIN"
            and meta["year"] == row.year
            and meta["family"] == row.family
            and meta["bands"] == families[row.family],
            f"Model metadata drift for {k}",
        )
        observed = predicted[k]
        wanted = by_year[row.year].loc[observed.index, families[row.family]]
        scores = model.predict_proba(wanted.to_numpy(dtype=float))
        demand(
            tuple(model.classes_) == CLASSES and np.isfinite(scores).all(),
            "Corrupt fitted predictions",
        )
        picks = model.classes_[np.argmax(scores, axis=1)]
        diff = int(np.count_nonzero(picks != observed.predicted))
        delta = float(np.max(np.abs(scores.max(axis=1) - observed.max_score)))
        demand(
            diff == 0 and delta <= 2e-12,
            f"Actual artifact replay mismatch for {k}: {diff}, {delta}",
        )
        return dict(zip(KEY, k, strict=True)) | {
            "model_id": meta["model_id"],
            "rows": len(wanted),
            "prediction_differences": diff,
            "max_score_absolute_delta": delta,
            "points_sha256": row.points_sha256,
        }

    with threadpool_limits(limits=1), ThreadPoolExecutor(max_workers=4) as pool:
        return pd.DataFrame(list(pool.map(run, index.itertuples(index=False))))


def analyze(settings, *, replay=True):
    docs = inputs(settings)
    ep, ev = docs["phase3.evaluate_final"]
    mp, models = docs["phase3.models"]
    tp, train = docs["phase3.design_train"]
    fp, final = docs["phase3.design_final"]
    xp, features = docs["phase3.matched_final"]
    cp = settings.local("configs/phase3_auto_proxy_v1.json")
    source = [ep, mp, tp, fp, xp, cp]
    root = stage_dir(settings, "metrics" if replay else "metrics_counts", source, Path(__file__))
    old = root / "manifest.json"
    if old.is_file():
        verify_manifest(settings, old)
        return old

    def table(doc, name):
        path = file(settings, doc, name)
        return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)

    cfg = read_json(cp)
    plan = table(models, "execution_plan.csv")
    index = table(models, "model_index.csv")
    selections = table(train, "selections.parquet")
    feasibility = table(train, "feasibility.csv")
    factor = _plans(settings, cfg, feasibility, selections, plan, index)
    pres = table(ev, "proxy_predictions.parquet")
    target = table(final, "points.parquet")
    prediction_membership(pres, target, index)
    origin = table(ev, "proxy_metrics.csv")
    equality = origin.merge(index, on=KEY, validate="one_to_one")
    demand(
        equality.training_points_sha256.eq(equality.points_sha256).all(),
        "Metrics use different fitted models",
    )
    algorithm, each, cm_rows, cms = [], [], [], {}
    for k, piece in pres.groupby(KEY, sort=True):
        cm = confusion(piece.label, piece.predicted)
        vals = score(cm)
        identity = dict(zip(KEY, k, strict=True))
        algorithm.append(
            identity
            | {name: float(vals[name]) for name in (*METRICS, "macro_precision", "macro_recall")}
            | {"support": len(piece), "supported_classes": int((vals["support"] > 0).sum())}
        )
        each.extend(
            identity
            | {"class_code": c}
            | {n: vals[n][c - 1] for n in ("precision", "recall", "f1", "support", "predicted")}
            for c in CLASSES
        )
        cm_rows.extend(
            identity | {"target": i, "prediction": j, "count": cm[i - 1, j - 1]}
            for i, j in product(CLASSES, repeat=2)
        )
        cms[k] = cm
    metrics = pd.DataFrame(algorithm).merge(
        origin[[*KEY, "model_id", "training_points_sha256"]], on=KEY, validate="one_to_one"
    )
    classes, matrices = pd.DataFrame(each), pd.DataFrame(cm_rows)
    discrepancies = {
        "model": absolute_delta(metrics, origin, KEY, (*METRICS, "support", "supported_classes")),
        "class": absolute_delta(
            classes,
            table(ev, "per_class_proxy_metrics.csv"),
            [*KEY, "class_code"],
            ("precision", "recall", "f1", "support", "predicted"),
        ),
        "matrix": absolute_delta(
            matrices, table(ev, "proxy_confusions.csv"), [*KEY, "target", "prediction"], ("count",)
        ),
    }
    over = []
    for k, f in metrics.groupby([*PAIR, "family"]):
        pooled = sum(cms[tuple(row)] for row in f[KEY].itertuples(index=False, name=None))
        over.append(
            dict(zip([*PAIR, "family"], k, strict=True))
            | {
                "seed_count": len(f),
                "macro_f1_mean": f.macro_f1.mean(),
                "macro_f1_sd": f.macro_f1.std(),
                "macro_f1_median": f.macro_f1.median(),
                "pooled_macro_f1": float(score(pooled)["macro_f1"]),
                "balanced_accuracy_mean": f.balanced_accuracy.mean(),
                "balanced_accuracy_sd": f.balanced_accuracy.std(),
            }
        )
    curves = pd.DataFrame(over)
    discrepancies["learning_curve"] = absolute_delta(
        curves,
        table(ev, "learning_curves.csv"),
        [*PAIR, "family"],
        (
            "seed_count",
            "macro_f1_mean",
            "macro_f1_sd",
            "balanced_accuracy_mean",
            "balanced_accuracy_sd",
        ),
    )
    boot, alt = [], []
    for key, frame in pres.groupby(PAIR, sort=True):
        ids = dict(zip(PAIR, key, strict=True))
        by = frame.groupby(["family", "seed", "block_id", "label", "predicted"]).size().to_dict()
        blocks = sorted(frame.block_id.unique())
        seeds = sorted(frame.seed.unique())
        pairs = np.array(
            [
                [
                    [
                        [[by.get((family, s, b, y, p), 0) for p in CLASSES] for y in CLASSES]
                        for b in blocks
                    ]
                    for s in seeds
                ]
                for family in FAMILIES
            ]
        )
        opts = (cfg["bootstrap_draws"], settings.values["experiment"]["bootstrap_seed"])
        boot.extend(ids | row for row in bootstrap(*pairs, *opts))
        alt.extend(ids | row for row in bootstrap(*pairs, 4999, 83179, independent=True))
    boot_table = pd.DataFrame(boot)
    discrepancies["bootstrap"] = absolute_delta(
        boot_table,
        table(ev, "paired_block_bootstrap.csv"),
        [*PAIR, "metric"],
        (
            "alpha_minus_sentinel_mean",
            "paired_seed_median",
            "paired_seed_sd",
            "ci_2_5",
            "ci_97_5",
            "blocks",
            "seeds",
            "bootstrap_seed",
            "bootstrap_draws",
            "usable_draws",
        ),
    )
    fit_proof = pd.DataFrame()
    if replay:
        match = table(features, "paired_features.parquet")
        coords = ["year", "pixel_id", "x", "y"]
        demand(
            unique(match, coords).index.equals(unique(target, coords).index),
            "Features and sealed targets select different centers",
        )
        fit_proof = _archive_replay(settings, index, match, pres, models)
        demand(
            unique(fit_proof, KEY).model_id.equals(unique(metrics, KEY).model_id),
            "Stored metrics cite different fitted artifact IDs",
        )
    rf = curves[(curves.method == cfg["primary"]) & (curves.classifier == "rf")]
    out = tables(
        root,
        all_model_metrics=metrics,
        per_class_metrics=classes,
        confusion_matrices=matrices,
        execution_matrix=factor,
        learning_curve_audit=curves,
        primary_rf_summary=rf,
        paired_bootstrap=boot_table,
        paired_bootstrap_independent_stream=pd.DataFrame(alt),
        artifact_replay=fit_proof,
        prediction_sample=pres.groupby(["year", "family"], sort=True).sample(
            n=12, random_state=3703
        ),
    )
    return record(
        settings,
        root,
        "metrics" if replay else "metrics_counts",
        source,
        out,
        {
            "models": len(index),
            "unsupported": int((~factor.eligible).sum()),
            "prediction_rows": len(pres),
            "model_replay": replay,
            "replayed_rows": int(fit_proof.rows.sum()) if replay else 0,
            "model_family_counts": index.groupby(["classifier"]).size().to_dict(),
            "maximum_absolute_discrepancies": discrepancies,
            "bootstrap_scope": "conditional held-out block percentile interval for the fixed ten fits against selective proxy targets",
            "class_undefined_policy": "drop class-absent replicates for the fixed four-class estimand, no independent seed resampling",
        },
    )
