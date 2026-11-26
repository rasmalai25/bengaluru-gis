"""Bounded Earth Engine probes. No exports or credential values in reports."""

import json
import os
from dataclasses import asdict
from pathlib import Path
from traceback import extract_tb

from .config import PROJECT_ENV, Settings
from .datasets import REGISTRY, Dataset
from .provenance import sha256_file


def credential_hints() -> dict[str, bool]:
    gcloud = Path(
        os.environ.get("CLOUDSDK_CONFIG")
        or Path(os.environ.get("APPDATA") or Path.home() / ".config") / "gcloud"
    )
    explicit_adc = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    return {
        "earth_engine_user_file": (Path.home() / ".config/earthengine/credentials").is_file(),
        "application_default_file": (gcloud / "application_default_credentials.json").is_file(),
        "explicit_adc_path_set": bool(explicit_adc),
        "gcloud_default_config_file": (gcloud / "configurations/config_default").is_file(),
    }


def _http_status(exc: Exception) -> int | None:
    """Find the HTTP status even when Earth Engine wraps the transport exception."""
    seen: set[int] = set()
    error: BaseException | None = exc
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        for status in (
            getattr(error, "status_code", None),
            getattr(getattr(error, "resp", None), "status", None),
            getattr(getattr(error, "response", None), "status_code", None),
        ):
            if isinstance(status, int) and 100 <= status <= 599:
                return status
        error = error.__cause__ or error.__context__
    return None


def _failure(exc: Exception) -> tuple[str, str, str]:
    # Upstream exception messages can contain user/project names and URLs. Use them
    # only for classification and emit a fixed, actionable message.
    value = str(exc).lower()
    kind = type(exc).__name__.lower()
    status = _http_status(exc)
    if any(
        s in value
        for s in (
            "service_disabled",
            "has not been used",
            "not registered",
            "api is disabled",
            "project is not enabled",
        )
    ):
        return "BLOCKED", "project_setup", "Enable the API and register the intended Cloud project."
    if status == 404:
        return "FAILED", "asset_or_project_not_found", "Check the catalog asset and Cloud project."
    if status == 429:
        return "BLOCKED", "quota", "Check Earth Engine quotas before retrying."
    if status == 403:
        return "BLOCKED", "permission", "Check project access and service usage permissions."
    if (
        status == 401
        or "defaultcredentialserror" in kind
        or any(
            s in value
            for s in (
                "invalid_grant",
                "authenticate",
                "authentication",
                "credentials",
                "unauthenticated",
            )
        )
    ):
        return "BLOCKED", "credentials", "Authenticate using the official Earth Engine CLI."
    if any(s in value for s in ("permission", "forbidden", "403", "not authorized")):
        return "BLOCKED", "permission", "Check project access and service usage permissions."
    if "not found" in value or "404" in value:
        return "FAILED", "asset_or_project_not_found", "Check the catalog asset and Cloud project."
    if "429" in value or "quota" in value or "rate limit" in value:
        return "BLOCKED", "quota", "Check Earth Engine quotas before retrying."
    if status in {408, 502, 503, 504} or any(
        s in f"{kind} {value}"
        for s in (
            "timeout",
            "timed out",
            "connection",
            "getaddrinfo",
            "servernotfound",
            "network",
            "dns",
            "503",
            "502",
            "certificate",
            "deadline exceeded",
            "transport",
        )
    ):
        return "BLOCKED", "network", "Check network access to Earth Engine and Google Auth."
    return "FAILED", "api_error", f"Earth Engine raised {type(exc).__name__}."


def _problem(exc: Exception, *, stage: str) -> dict:
    status, category, message = _failure(exc)
    problem = {
        "status": status,
        "category": category,
        "message": message,
        "failure_stage": stage,
        "exception_type": type(exc).__name__,
    }
    if (http_status := _http_status(exc)) is not None:
        problem["http_status"] = http_status
    if category == "api_error":
        # Keep stack locations for unexpected failures without logging exception
        # text, request URLs, source lines, or frame locals.
        problem["traceback"] = [
            {"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
            for frame in extract_tb(exc.__traceback__)
        ]
    return problem


def _geometry(ee, settings: Settings):
    if settings.boundary.is_file():
        document = json.loads(settings.boundary.read_text("utf-8"))
        if document["type"] != "Feature" or document["geometry"]["type"] not in {
            "Polygon",
            "MultiPolygon",
        }:
            raise ValueError("Expected one Polygon or MultiPolygon GeoJSON feature")
        return ee.Geometry(document["geometry"], proj="EPSG:4326", geodesic=False)
    bbox = settings.values["boundary"]["diagnostic_bbox"]
    return ee.Geometry.Rectangle(bbox, geodesic=False)


def _check(ee, dataset: Dataset, year: int, dates: tuple[str, str], aoi) -> dict:
    start, end = dates
    row = {
        "dataset": dataset.key,
        "identifier": dataset.identifier,
        "year": year,
        "start_inclusive": start,
        "end_exclusive": end,
    }
    if not dataset.applies(start, end):
        return {**row, "status": "NOT_APPLICABLE", "category": "outside_catalog_dates"}
    collection = ee.ImageCollection(dataset.identifier).filterBounds(aoi).filterDate(start, end)
    if dataset.processing_level:
        collection = collection.filter(ee.Filter.eq("PROCESSING_LEVEL", dataset.processing_level))
    count = collection.size().getInfo()
    row["intersecting_assets"] = count
    if count == 0:
        return {**row, "status": "FAILED", "category": "empty_query"}
    first = ee.Image(collection.sort("system:index").first())
    metadata = ee.Dictionary(
        {
            "asset_index": first.get("system:index"),
            "time_start_ms": first.get("system:time_start"),
            "bands": first.bandNames(),
        }
    ).getInfo()
    row.update(metadata)
    missing = sorted(set(dataset.required_bands) - set(metadata["bands"]))
    if missing:
        return {**row, "status": "FAILED", "category": "missing_bands", "missing_bands": missing}
    row["projection"] = first.select(dataset.required_bands[0]).projection().getInfo()
    if dataset.key == "alphaearth":
        points = ee.FeatureCollection.randomPoints(aoi, points=12, seed=703, maxError=1)
        projection = ee.Projection("EPSG:32643").atScale(10)
        samples = (
            collection.sort("system:index")
            .mosaic()
            .select(list(dataset.required_bands))
            .sampleRegions(collection=points, projection=projection, geometries=False)
        )
        valid = samples.size().getInfo()
        row["coverage_probe"] = {
            "valid_samples": valid,
            "requested_points": 12,
            "scope": "sparse pixel probe, not an area estimate",
        }
        if valid == 0:
            return {**row, "status": "FAILED", "category": "no_valid_probe_pixels"}
    return {**row, "status": "PASSED"}


def initialize_client(ee, settings: Settings, credentials, *, progress=None) -> bool:
    """Initialize a known project before setting the SDK Cloud API deadline."""
    if not settings.ee_project:
        raise ValueError(f"Set {PROJECT_ENV} to your registered Earth Engine project ID.")
    if progress is not None:
        progress("initialize")
    ee.Initialize(credentials=credentials, project=settings.ee_project)
    if progress is not None:
        progress("set_deadline")
    ee.data.setDeadline(settings.values["earth_engine"]["timeout_s"] * 1000)
    if progress is not None:
        progress("server_probe")
    return ee.Number(1).add(1).getInfo() == 2


def run_check(settings: Settings, ee=None) -> dict:
    """Check local prerequisites, then server execution and per-collection records."""
    scope = "study_boundary" if settings.boundary.is_file() else "diagnostic_bbox"
    report = {
        "credential_hints": credential_hints(),
        "cloud_project_configured": bool(settings.ee_project),
        "remote_attempted": False,
        "server_verified": False,
        "checks": [],
        "aoi_scope": scope,
    }
    if not settings.ee_project:
        return {
            **report,
            "status": "BLOCKED",
            "category": "missing_project",
            "message": f"Set {PROJECT_ENV} to your registered Earth Engine project ID.",
        }
    if ee is None:
        try:
            import ee
        except ImportError:
            return {
                **report,
                "status": "BLOCKED",
                "category": "missing_client",
                "message": "Install the project environment to enable Earth Engine.",
            }
    try:
        # Resolves existing credentials only. This command never launches interactive OAuth.
        credentials = ee.data.get_persistent_credentials()
    except Exception as exc:
        return {**report, **_problem(exc, stage="credentials")}
    stage = "initialize"

    def mark_stage(value):
        nonlocal stage
        stage = value

    try:
        report["remote_attempted"] = True
        if not initialize_client(ee, settings, credentials, progress=mark_stage):
            return {**report, "status": "FAILED", "category": "unexpected_server_response"}
        report["server_verified"] = True
    except Exception as exc:
        return {**report, **_problem(exc, stage=stage)}
    try:
        aoi = _geometry(ee, settings)
        if scope == "study_boundary":
            report["boundary_sha256"] = sha256_file(settings.boundary)
        else:
            report["bbox_wsen"] = settings.values["boundary"]["diagnostic_bbox"]
    except (OSError, ValueError, KeyError, TypeError):
        return {
            **report,
            "status": "FAILED",
            "category": "invalid_boundary",
            "message": "Use the verified single-feature WGS84 study boundary.",
        }
    for dataset in REGISTRY:
        for year in settings.years:
            try:
                row = _check(ee, dataset, year, settings.dates(year, dataset.window), aoi)
            except Exception as exc:
                row = {
                    "dataset": dataset.key,
                    "identifier": dataset.identifier,
                    "year": year,
                    **_problem(exc, stage="dataset_probe"),
                }
            report["checks"].append(row)
    statuses = {row["status"] for row in report["checks"]}
    report["status"] = (
        "FAILED" if "FAILED" in statuses else ("BLOCKED" if "BLOCKED" in statuses else "PASSED")
    )
    return report


def catalog_report() -> list[dict]:
    return [{**asdict(item), "catalog_url": item.catalog_url} for item in REGISTRY]
