"""Phase 3 locations and scientific labels."""

from pathlib import Path

from ..provenance import fingerprint, make_manifest, write_json
from ..recovery.operations import DEFAULT_DISCOVERY, DEFAULT_EVIDENCE, DEFAULT_SEAM
from ..sampling.inputs import verify_manifest

STANDARD = "Performance measured against automated proxy labels; not independently validated land-cover accuracy."
MAP_LABEL = (
    "Proxy-supervised land-cover classification — independent ground-truth validation unavailable."
)
HUMAN_REFERENCE = "REFERENCE_GROUND_TRUTH_UNAVAILABLE"
PROTOCOL = "bbmp_auto_proxy_v1"
EVIDENCE = DEFAULT_EVIDENCE
DISCOVERY = DEFAULT_DISCOVERY
SEAM = DEFAULT_SEAM
CONFIG = "configs/phase3_auto_proxy_v1.json"


def run_dir(settings, stage, inputs, sources, parameters=None):
    from ..provenance import sha256_file

    hashes = [sha256_file(path) for path in (*inputs, *sources)]
    code = fingerprint({"inputs": hashes, "parameters": parameters, "stage": stage})[:16]
    path = settings.local(f"data/interim/phase3/{stage}_{code}")
    path.mkdir(parents=True, exist_ok=True)
    return path


def finish(settings, root, stage, inputs, outputs, details, status="PASSED"):
    dest = root / "manifest.json"
    if dest.exists():
        doc = checked(settings, dest, stage, status=status)
        return dest, doc["details"]
    write_json(
        dest,
        make_manifest(
            settings,
            stage=f"phase3.{stage}",
            status=status,
            data_status="real",
            inputs=list(dict.fromkeys(inputs)),
            outputs=list(outputs),
            details={"run": root.name, **details},
        ),
    )
    return dest, verify_manifest(settings, dest)["details"]


def checked(settings, path, stage, status="PASSED"):
    doc = verify_manifest(settings, path)
    if doc["stage"] != f"phase3.{stage}" or doc["status"] != status:
        raise ValueError(f"Expected verified Phase 3 {stage} manifest with status {status}")
    return doc


def member(settings, doc, name):
    paths = [
        settings.local(row["path"]) for row in doc["outputs"] if Path(row["path"]).name == name
    ]
    if len(paths) != 1:
        raise ValueError(f"Expected one registered {name}")
    return paths[0]
