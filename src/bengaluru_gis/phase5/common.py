"""Phase 5 constants, config loader, and strict fail-closed manifest validators."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.inputs import verify_manifest

CAVEAT = (
    "Thermal associations and hotspots are descriptive and conditional on proxy-supervised "
    "land-cover predictions and Landsat observation support; independent physical validation "
    "and causal attribution are unavailable."
)
PHASE5_CONFIG = "configs/phase5_thermal_v1.json"
ALLOWED_DATA_STATUSES = {"real", "provisional", "diagnostic", "synthetic_test"}
RUN_ID_RE = re.compile(r"^[0-9a-f]{32}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def load_phase5_config(settings) -> tuple[Path, dict]:
    path = settings.local(PHASE5_CONFIG)
    return path, json.loads(path.read_text("utf-8"))


def run_dir(settings, stage: str, inputs: list[Path], sources: list[Path] = ()) -> Path:
    code = fingerprint(
        {
            "stage": stage,
            "inputs": [sha256_file(p) for p in inputs],
            "sources": [sha256_file(p) for p in sources],
        }
    )[:16]
    return settings.local(f"data/interim/phase5/{stage}_{code}")


def verify_stage(settings, path: Path, stage: str | tuple[str, ...]) -> dict:
    """Strictly parse and verify a Phase 5 manifest, failing closed on any anomaly."""
    if not path.is_file():
        raise FileNotFoundError(f"Manifest file does not exist: {path}")
    try:
        raw = json.loads(path.read_text("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Malformed JSON in manifest {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Manifest root must be a JSON object: {path}")

    required = {
        "schema_version",
        "run_id",
        "stage",
        "status",
        "data_status",
        "config_sha256",
        "inputs",
        "outputs",
        "details",
    }
    missing = required - set(raw)
    if missing:
        raise ValueError(f"Manifest missing required fields {sorted(missing)}: {path}")
    if raw["schema_version"] != 1:
        raise ValueError(f"Unsupported manifest schema_version {raw['schema_version']}: {path}")
    if not RUN_ID_RE.match(str(raw["run_id"])):
        raise ValueError(f"Invalid run_id format in manifest: {path}")
    if not SHA256_RE.match(str(raw["config_sha256"])):
        raise ValueError(f"Invalid config_sha256 in manifest: {path}")
    if raw["data_status"] not in ALLOWED_DATA_STATUSES:
        raise ValueError(f"Unsupported data_status {raw['data_status']}: {path}")
    if not isinstance(raw["inputs"], list) or not isinstance(raw["outputs"], list):
        raise ValueError(f"Manifest inputs/outputs must be lists: {path}")

    expected_stages = (
        {f"phase5.{stage}"} if isinstance(stage, str) else {f"phase5.{s}" for s in stage}
    )
    if raw["stage"] not in expected_stages:
        raise ValueError(
            f"Unexpected stage {raw['stage']!r}; expected one of {sorted(expected_stages)}"
        )
    if raw["status"] != "PASSED":
        raise ValueError(f"Upstream manifest status is {raw['status']!r}, expected 'PASSED'")

    details = raw["details"]
    if not isinstance(details, dict):
        raise ValueError(f"Manifest details must be a JSON object: {path}")
    declared_run = details.get("run")
    if (
        declared_run is not None
        and path.name == "manifest.json"
        and declared_run != path.parent.name
    ):
        raise ValueError(
            f"Manifest details.run {declared_run!r} does not match directory {path.parent.name!r}"
        )

    for entry in raw["inputs"] + raw["outputs"]:
        if not isinstance(entry, dict) or not {"path", "sha256", "bytes"} <= set(entry):
            raise ValueError(f"Malformed artifact entry in manifest: {path}")
        if not SHA256_RE.match(str(entry["sha256"])):
            raise ValueError(f"Invalid artifact sha256 in manifest: {entry['path']}")

    return verify_manifest(settings, path)


def verify_registered_artifact(
    settings,
    manifest_path: Path,
    artifact_path: Path,
    expected_stage: str,
    *,
    requested_data_status: str | None = None,
) -> tuple[dict, str]:
    """Verify upstream manifest AND prove `artifact_path` is a hash-verified registered output."""
    doc = verify_stage(settings, manifest_path, expected_stage)
    rel = artifact_path.resolve().relative_to(settings.root).as_posix()
    matches = [row for row in doc["outputs"] if row["path"] == rel]
    if len(matches) != 1:
        raise ValueError(
            f"Input artifact {rel!r} is not registered in upstream manifest {manifest_path}"
        )
    row = matches[0]
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Registered artifact missing on disk: {rel}")
    if artifact_path.stat().st_size != row["bytes"] or sha256_file(artifact_path) != row["sha256"]:
        raise ValueError(f"Artifact checksum mismatch for {rel}")

    upstream_status = doc["data_status"]
    if requested_data_status is not None and requested_data_status != upstream_status:
        if upstream_status == "synthetic_test" and requested_data_status == "real":
            raise ValueError("Cannot certify a real stage from a synthetic_test upstream manifest")
    effective_status = requested_data_status or upstream_status
    return doc, effective_status


def finish_stage(
    settings,
    root: Path,
    stage: str,
    inputs: list[Path],
    outputs: list[Path],
    details: dict,
    *,
    status: str = "PASSED",
    data_status: str = "real",
) -> Path:
    path = root / "manifest.json"
    write_json(
        path,
        make_manifest(
            settings,
            stage=f"phase5.{stage}",
            status=status,
            data_status=data_status,
            inputs=list(dict.fromkeys(inputs)),
            outputs=list(outputs),
            details={**details, "run": root.name, "scientific_wording": CAVEAT},
        ),
    )
    return path
