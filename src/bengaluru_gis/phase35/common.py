"""Resolve the frozen Phase 3 and Phase 4 lineage without modifying it."""

from pathlib import Path

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.inputs import read_json, verify_manifest

BASE = "data/interim/phase3_5"
SNAPSHOT = f"{BASE}/baseline/baseline.json"
KEY = ["method", "year", "budget", "seed", "family", "classifier"]
DESIGN = KEY[:4]
PAIR = ["method", "year", "budget", "classifier"]
CLASSES = (1, 2, 3, 4)
FAMILIES = ("alphaearth", "sentinel")
ESTIMATORS = ("rf", "linear", "knn")
AUDIT_STAGE = "scientific_audit"
READINESS_STAGE = "phase3_5.readiness"
CAVEAT = "Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable."


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def inputs(settings):
    baseline = read_json(settings.local(SNAPSHOT))
    docs = {}
    for name in baseline["archives"]:
        path = settings.local(name)
        doc = read_json(path)
        stage = doc["stage"]
        registered = baseline["verified_files"]
        expected = {r["path"]: r["sha256"] for r in registered}
        demand(sha256_file(path) == expected[name], f"Protected manifest changed: {name}")
        docs[stage] = (path, doc)
    needed = {
        "phase3.design_calibration": "phase3.spatial",
        "phase3.design_final": "phase3.evaluate_final",
        "phase3.matched_final": "phase3.evaluate_final",
        "phase3.matched_train": "phase3.models",
        "phase3.evaluate_calibration": "phase3.unlock",
        "phase3.audit": "phase3.report",
    }
    for stage, parent in needed.items():
        prefix = stage.split(".")[1]
        matches = [
            r
            for r in docs[parent][1]["inputs"]
            if Path(r["path"]).parent.name.startswith(prefix + "_")
        ]
        demand(len(matches) == 1, f"Missing parent reference for {stage}")
        meta = matches[0]
        path = settings.local(meta["path"])
        demand(sha256_file(path) == meta["sha256"], f"Changed lineage {stage}")
        docs[stage] = (path, verify_manifest(settings, path))
    return docs


def file(settings, doc, name):
    entries = [row for row in doc["outputs"] if Path(row["path"]).name == name]
    demand(len(entries) == 1, f"Expected exactly one {name} in {doc['stage']}")
    row = entries[0]
    path = settings.local(row["path"])
    demand(
        path.stat().st_size == row["bytes"] and sha256_file(path) == row["sha256"],
        f"Changed input {name}",
    )
    return path


def stage_dir(settings, name, files, source):
    ident = fingerprint(
        [(p.relative_to(settings.root).as_posix(), sha256_file(p)) for p in [*files, source]]
    )[:16]
    root = settings.local(f"{BASE}/{name}_{ident}")
    root.mkdir(parents=True, exist_ok=True)
    return root


def record(settings, root, stage, sources, outputs, details, status="PASSED"):
    target = root / "manifest.json"
    value = make_manifest(
        settings,
        stage=READINESS_STAGE if stage == "readiness" else f"{AUDIT_STAGE}.{stage}",
        status=status,
        data_status="real",
        inputs=list(dict.fromkeys(sources)),
        outputs=list(dict.fromkeys(outputs)),
        details=details,
    )
    write_json(target, value)
    return target


def tables(root, **frames):
    outputs = []
    for name, data in frames.items():
        path = root / f"{name}.csv"
        data.to_csv(path, index=False)
        outputs.append(path)
    return outputs
