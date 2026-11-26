"""Phase 4 constants and checksum-verified artifact helpers."""

from pathlib import Path

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.inputs import verify_manifest

CAVEAT = "Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable."
NAMES = {1: "Built-up", 2: "Vegetation", 3: "Water", 4: "Bare/open"}
YEARS = (2019, 2024)
FAMILIES = ("alphaearth", "sentinel")
QGIS = "qgis_layer_index.json"


def run_dir(settings, stage, inputs, sources=()):
    code = fingerprint(
        {
            "stage": stage,
            "inputs": [sha256_file(p) for p in inputs],
            "sources": [sha256_file(p) for p in sources],
        }
    )[:16]
    return settings.local(f"data/interim/phase4/{stage}_{code}")


def verify(settings, path, stage):
    result = verify_manifest(settings, path)
    if result["stage"] != f"phase4.{stage}" or result["status"] != "PASSED":
        raise ValueError(f"Expected a verified Phase 4 {stage} manifest")
    return result


def finish(settings, root, stage, inputs, outputs, details):
    path = root / "manifest.json"
    write_json(
        path,
        make_manifest(
            settings,
            stage=f"phase4.{stage}",
            status="PASSED",
            data_status="real",
            inputs=list(dict.fromkeys(inputs)),
            outputs=list(outputs),
            details={**details, "run": root.name, "scientific_wording": CAVEAT},
        ),
    )
    return path


def linked(settings, doc, name):
    matches = [
        settings.local(row["path"]) for row in doc["outputs"] if Path(row["path"]).name == name
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected a single registered file named {name}")
    return matches[0]
