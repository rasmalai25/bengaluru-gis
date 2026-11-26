"""Protocol model factories, sample validation, and checksummed persistence."""

import os
import time
from collections import Counter
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..datasets import EMBEDDING_BANDS
from ..features.spectral import S2_FEATURES
from ..provenance import fingerprint, sha256_file, write_json
from ..sampling.inputs import read_json, verify_manifest

FAMILIES = {"alphaearth": EMBEDDING_BANDS, "sentinel": S2_FEATURES}
CLASS_CODES = (1, 2, 3, 4)
MODELS = ("rf", "linear", "knn")


def classifier(name, family, seed):
    if family not in FAMILIES:
        raise ValueError(f"Unknown feature family: {family}")
    if name == "rf":
        return RandomForestClassifier(
            n_estimators=500,
            max_features="sqrt",
            min_samples_leaf=2,
            max_depth=None,
            bootstrap=True,
            class_weight=None,
            random_state=seed,
            n_jobs=1,
        )
    if name == "linear":
        return make_pipeline(
            StandardScaler(),
            LogisticRegression(penalty="l2", C=1, solver="lbfgs", max_iter=2000, random_state=seed),
        )
    if name == "knn":
        model = KNeighborsClassifier(
            n_neighbors=5, weights="distance", metric="euclidean", n_jobs=1
        )
        return make_pipeline(StandardScaler(), model) if family == "sentinel" else model
    raise ValueError(f"Unknown classifier: {name}")


def _matrix(table, family):
    expected = FAMILIES[family]
    columns = tuple(key for key in table.columns if key in expected)
    if columns != expected:
        raise ValueError("Feature columns are missing, duplicated, or out of order")
    values = table.loc[:, list(expected)].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values == -9999).any():
        raise ValueError("Missing or nonfinite model input")
    return values


def fit_model(
    table,
    family,
    name,
    seed,
    *,
    expected_budget,
    data_status="real",
    approved_amendment=None,
    reviewed_classes=(4,),
    automatic_protocol=None,
):
    if data_status not in {"real", "synthetic_test"}:
        raise ValueError("Unknown model data status")
    if table.empty or table.pixel_id.duplicated().any() or table.year.nunique() != 1:
        raise ValueError("Training requires unique coordinates for exactly one year")
    if not table.split.eq("train").all():
        raise ValueError("Only training blocks may contribute to fitting")
    counts = table.label.value_counts().to_dict()
    if counts != dict.fromkeys(CLASS_CODES, expected_budget):
        raise ValueError("Four supported classes at the requested balanced budget are required")
    if automatic_protocol is not None:
        if (
            data_status != "real"
            or approved_amendment is not None
            or len(automatic_protocol) != 64
            or any(c not in "0123456789abcdef" for c in automatic_protocol)
            or not table.label_source.eq("AUTO_PROXY_TRAIN").all()
        ):
            raise ValueError(
                "Automated fitting requires protocol-bound, training-only proxy labels"
            )
    elif data_status == "real":
        if not table.label_source.isin({"PROXY", "REVIEWED_TRAIN"}).all():
            raise ValueError("Unapproved training label source")
        reviewed = table.label_source.eq("REVIEWED_TRAIN")
        if reviewed.any() and (
            not approved_amendment or not table.loc[reviewed, "label"].isin(reviewed_classes).all()
        ):
            raise ValueError("Reviewed training requires the approved bare/open amendment")
    elif not table.label_source.eq("SYNTHETIC_TEST").all():
        raise ValueError("Synthetic tests require explicit synthetic labels")
    features = _matrix(table, family)
    model = classifier(name, family, seed)
    begin = time.perf_counter()
    model.fit(features, table.label.to_numpy())
    elapsed = time.perf_counter() - begin
    if tuple(model.classes_) != CLASS_CODES:
        raise ValueError("Model class contract changed")
    return model, {
        "family": family,
        "classifier": name,
        "seed": seed,
        "year": int(table.year.iloc[0]),
        "budget": expected_budget,
        "bands": list(FAMILIES[family]),
        "class_codes": list(CLASS_CODES),
        "data_status": data_status,
        "approved_amendment": approved_amendment,
        **({"automatic_protocol_sha256": automatic_protocol} if automatic_protocol else {}),
        "fitting_s": elapsed,
        "class_counts": {str(k): int(v) for k, v in counts.items()},
        "confidence": "maximum model class score, uncalibrated",
        "model_params": model.get_params(deep=False)
        if not hasattr(model, "steps")
        else {name: step.get_params(deep=False) for name, step in model.steps},
    }


def save_model(directory, model, metadata, inputs):
    directory.mkdir(parents=True, exist_ok=True)
    artifact = directory / "model.joblib"
    provenance = directory / "model.json"
    files = list(dict.fromkeys(item.resolve() for item in inputs))
    collision = Counter(item.name for item in files)
    shared_root = Path(os.path.commonpath([item.parent for item in files])) if files else None
    identities = {
        (
            item.name if collision[item.name] == 1 else item.relative_to(shared_root).as_posix()
        ): sha256_file(item)
        for item in files
    }
    identity = fingerprint(
        {k: v for k, v in metadata.items() if k != "fitting_s"}
        | {
            "training_inputs": identities,
        }
    )[:24]
    if provenance.is_file():
        previous = read_json(provenance)
        if previous["model_id"] != identity:
            raise ValueError("Model destination already belongs to a different fit")
        if artifact.is_file() and previous["sha256"] == sha256_file(artifact):
            return artifact, provenance
    temp = directory / f".model-{uuid4().hex}.part"
    try:
        joblib.dump(model, temp, compress=3)
        os.replace(temp, artifact)
    finally:
        temp.unlink(missing_ok=True)
    write_json(
        provenance,
        {
            **metadata,
            "model_id": identity,
            "training_inputs": identities,
            "sha256": sha256_file(artifact),
        },
    )
    return artifact, provenance


def load_model(directory: Path):
    info = read_json(directory / "model.json")
    artifact = directory / "model.joblib"
    if sha256_file(artifact) != info["sha256"]:
        raise ValueError("Model checksum differs from manifest")
    if (
        tuple(info["bands"]) != FAMILIES[info["family"]]
        or tuple(info["class_codes"]) != CLASS_CODES
    ):
        raise ValueError("Model metadata schema mismatch")
    model = joblib.load(artifact)
    if tuple(model.classes_) != CLASS_CODES or model.n_features_in_ != len(info["bands"]):
        raise ValueError("Persisted model does not match its declared schema")
    return model, info


def fit_research(settings, prep_path, matched_path, family, name, year, *, budget=None, seed=None):
    preparation = verify_manifest(settings, prep_path)
    details = preparation["details"]
    if details["mapping_budget"] is None:
        raise ValueError("BLOCKED: no common four-class budget. No research model was trained.")
    paired = verify_manifest(settings, matched_path)
    report = paired["details"]
    if (
        paired["status"] != "PASSED"
        or report["mode"] != "supported_proxy_pool"
        or report["run"] != details["run"]
        or sha256_file(prep_path) not in {item["sha256"] for item in paired["inputs"]}
    ):
        raise ValueError("A complete paired feature manifest for this sampling run is required")
    directory = settings.local(details["directory"])
    selection = directory / "nested_samples.parquet"
    features_file = directory / "matched_supported.parquet"
    samples = pd.read_parquet(selection)
    scoped = budget is not None or seed is not None
    if scoped:
        if preparation["stage"] != "phase2b.prepare_supplement":
            raise ValueError("Explicit budget and seed require a verified Phase 2B preparation")
        experiment = settings.values["experiment"]
        if seed not in experiment["seeds"] or budget not in experiment["budgets"]:
            raise ValueError("Use a frozen seed and budget")
        if budget > details["approved_budget_ceiling"]:
            raise ValueError("Training budget exceeds the human approval scope")
        checks = pd.read_csv(directory / "feasibility.csv")
        rows = checks[checks.budget.eq(budget)]
        if (
            len(rows) != len(settings.years) * len(CLASS_CODES) * len(experiment["seeds"])
            or not rows.available.all()
        ):
            raise ValueError("The requested budget is unavailable in some year, class, or seed")
    else:
        seed, budget = details["mapping_seed"], details["mapping_budget"]
    samples = samples[(samples.year == year) & (samples.seed == seed) & (samples["rank"] <= budget)]
    features = pd.read_parquet(features_file)[["year", "pixel_id", *EMBEDDING_BANDS, *S2_FEATURES]]
    paired_input = samples.merge(features, on=["year", "pixel_id"], validate="one_to_one")
    if len(paired_input) != len(samples):
        raise ValueError("Mapping budget contains a coordinate without verified features")
    model, info = fit_model(
        paired_input,
        family,
        name,
        seed,
        expected_budget=budget,
        approved_amendment=details.get("approved_amendment"),
        reviewed_classes=tuple(details.get("approved_reviewed_classes", [4])),
    )
    destination = settings.output("models", "phase2", details["run"], str(year), family, name)
    if scoped:
        coordinates = paired_input[["year", "pixel_id", "label", "label_source"]]
        info.update(
            coordinate_label_sha256=fingerprint(coordinates.to_dict("records")),
            amendment_version=details["approval"]["amendment_version"],
            training_run=details["run"],
        )
        destination = destination / f"budget_{budget}_seed_{seed}"
    return save_model(destination, model, info, [prep_path, matched_path, selection, features_file])
