"""Phase 5 constants, config loader, and checksummed manifest helpers."""

from __future__ import annotations

import json
from pathlib import Path

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.inputs import verify_manifest

CAVEAT = (
    "Thermal associations and hotspots are descriptive and conditional on proxy-supervised "
    "land-cover predictions and Landsat observation support; independent physical validation "
    "and causal attribution are unavailable."
)
PHASE5_CONFIG = "configs/phase5_thermal_v1.json"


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


def verify_stage(settings, path: Path, stage: str) -> dict:
    result = verify_manifest(settings, path)
    if result["stage"] != f"phase5.{stage}" or result["status"] != "PASSED":
        raise ValueError(f"Expected a verified Phase 5 {stage} manifest")
    return result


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
