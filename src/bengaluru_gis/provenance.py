"""Deterministic fingerprints and atomic run manifests."""

import hashlib
import json
import os
import platform
import tempfile
from copy import deepcopy
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from uuid import uuid4

from .config import Settings


def sha256_file(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _json(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, default=_datetime_json, allow_nan=False
    )


def _datetime_json(value: object) -> str:
    from datetime import date

    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Not a JSON-compatible value: {type(value).__name__}")


def fingerprint(value: object) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def environment() -> dict:
    packages = {}
    for name in (
        "bengaluru-gis",
        "earthengine-api",
        "numpy",
        "pandas",
        "scipy",
        "geopandas",
        "shapely",
        "rasterio",
        "pyproj",
        "pyarrow",
        "scikit-learn",
        "pytest",
        "ruff",
    ):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "packages": packages,
    }


def write_json(path: Path, value: object) -> None:
    payload = (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            default=_datetime_json,
            allow_nan=False,
        )
        + "\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(payload)
            f.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def make_manifest(
    settings: Settings,
    *,
    stage: str,
    status: str,
    data_status: str,
    inputs: list[Path],
    outputs: list[Path],
    details: dict,
) -> dict:
    if data_status not in {"diagnostic", "real", "provisional", "synthetic_test"}:
        raise ValueError("Unsupported data status")
    if status not in {"PASSED", "FAILED", "BLOCKED"}:
        raise ValueError("Unsupported run status")
    config = deepcopy(settings.values)
    config["earth_engine"].pop("project", None)

    def describe(paths: list[Path]) -> list[dict]:
        return [
            {
                "path": path.resolve().relative_to(settings.root).as_posix(),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
            for path in paths
        ]

    return {
        "schema_version": 1,
        "run_id": uuid4().hex,
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": stage,
        "status": status,
        "data_status": data_status,
        "config_sha256": fingerprint(config),
        "config": config,
        "software": environment(),
        "inputs": describe(inputs),
        "outputs": describe(outputs),
        "details": details,
    }
