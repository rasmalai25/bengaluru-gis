"""Local Earth Engine tile requests with resumable, checksummed job records."""

import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from uuid import uuid4

from ..gee import _failure
from ..provenance import fingerprint, sha256_file, write_json
from ..validation.raster import prepare_geotiff, verify_geotiff
from .graphs import NODATA, PRODUCT_BANDS

LOG = logging.getLogger(__name__)
MAX_PAYLOAD_BYTES = 40 * 1024**2
TRANSIENT_CATEGORIES = {"quota", "network"}


def estimate_bytes(tile, grid, product):
    width, height = tile.shape(grid)
    amount = width * height * len(PRODUCT_BANDS[product]) * 4
    if amount > MAX_PAYLOAD_BYTES:
        raise ValueError(f"{product}/{tile.id} exceeds the {MAX_PAYLOAD_BYTES} byte request budget")
    return amount


def graph_signature():
    package = Path(__file__).resolve().parents[1]
    files = [
        path
        for name in ("acquisition", "preprocessing", "features", "labels", "validation")
        for path in (package / name).glob("*.py")
    ]
    return fingerprint({p.relative_to(package).as_posix(): sha256_file(p) for p in sorted(files)})


def _timestamp():
    return datetime.now(UTC).isoformat()


@contextmanager
def tile_lease(path):
    """An OS lock releases on process exit, including interrupted exporters."""
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"Another process holds the tile lease {path.stem}") from exc
        yield


class TileLedger:
    """Per-plan journal. Each export key also has an exclusive local lease."""

    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()

    def job(self, export_id):
        return self.directory / f"{export_id}.json"

    def read(self, export_id):
        with self._lock:
            path = self.job(export_id)
            return json.loads(path.read_text("utf-8")) if path.is_file() else None

    def write(self, record):
        record["updated_at"] = _timestamp()
        with self._lock:
            write_json(self.job(record["export_id"]), record)


def export_identity(tile, grid, product, year, signature):
    return fingerprint(
        {
            "tile": tile.record(grid),
            "product": product,
            "bands": PRODUCT_BANDS[product],
            "year": year,
            "graph_signature": signature,
        }
    )[:24]


def _report_error(exc):
    status, category, message = _failure(exc)
    if isinstance(exc, (ValueError, OSError)) and category == "api_error":
        return {"status": "FAILED", "category": "validation_or_io", "message": str(exc)}
    if category == "api_error":
        upstream = str(exc).lower()
        # Permit useful debugging without including signed URLs or provider details.
        for fragment in (
            "user memory limit exceeded",
            "computation timed out",
            "request payload size",
            "unable to compute",
            "no bands",
            "too many concurrent aggregations",
        ):
            if fragment in upstream:
                message = fragment
                break
    return {"status": status, "category": category, "message": message}


def compute_tile(ee, image, tile, grid, product):
    estimate_bytes(tile, grid, product)
    return ee.data.computePixels(
        {
            "expression": image.toFloat().unmask(NODATA, False),
            "grid": tile.request_grid(grid),
            "fileFormat": "GEO_TIFF",
            "bandIds": list(PRODUCT_BANDS[product]),
        }
    )


def export_tile(
    *,
    fetch,
    tile,
    grid,
    polygon,
    product,
    year,
    signature,
    threshold,
    ledger,
    destination,
    max_attempts=2,
):
    export_id = export_identity(tile, grid, product, year, signature)
    path = destination / str(year) / product / f"{tile.id}.tif"
    path.parent.mkdir(parents=True, exist_ok=True)

    def cached(record):
        return (
            record
            and record["status"] == "VERIFIED"
            and path.is_file()
            and record.get("sha256") == sha256_file(path)
        )

    previous = ledger.read(export_id)
    if cached(previous):
        return previous
    temp = path.with_name(f".{path.stem}-{uuid4().hex}.part.tif")
    with tile_lease(ledger.job(export_id).with_suffix(".lock")):
        previous = ledger.read(export_id)
        if cached(previous):
            return previous
        attempts = previous.get("attempts", []) if previous else []
        if attempts and attempts[-1]["status"] == "RUNNING":
            attempts[-1].update(status="INTERRUPTED", finished_at=_timestamp())
        record = {
            "export_id": export_id,
            "signature": signature,
            "year": year,
            "product": product,
            "tile": tile.record(grid),
            "path": path.as_posix(),
            "requested_uncompressed_bytes": estimate_bytes(tile, grid, product),
            "attempts": attempts,
            "mode": "synchronous_computePixels",
            "ee_batch_task_id": None,
        }
        for retry in range(max_attempts):
            attempt = {"started_at": _timestamp(), "status": "RUNNING"}
            record["attempts"].append(attempt)
            record["status"] = "RUNNING"
            ledger.write(record)
            try:
                raw = fetch(tile)
                attempt["response_bytes"] = len(raw)
                stats = prepare_geotiff(
                    raw, temp, product, tile, grid, polygon, threshold, year, export_id
                )
                reopened = verify_geotiff(
                    temp, product, tile, grid, polygon, threshold, year, export_id
                )
                if stats != reopened:
                    raise ValueError("GeoTIFF statistics differ after reopening")
                os.replace(temp, path)
                record.update(
                    status="VERIFIED",
                    qa=reopened,
                    bytes=path.stat().st_size,
                    sha256=sha256_file(path),
                )
                attempt.update(status="VERIFIED", finished_at=_timestamp())
                ledger.write(record)
                LOG.info("Verified %s %s %s", year, product, tile.id)
                return record
            except Exception as exc:
                error = _report_error(exc)
                attempt.update(status="FAILED", finished_at=_timestamp(), diagnostic=error)
                record["status"] = "FAILED"
                ledger.write(record)
                if retry + 1 < max_attempts and error["category"] in TRANSIENT_CATEGORIES:
                    time.sleep(2 ** (retry + 1))
                    continue
                LOG.error("%s %s %s: %s", year, product, tile.id, error["message"])
                return record
            finally:
                temp.unlink(missing_ok=True)
        raise AssertionError("max_attempts must be positive")


def execute_jobs(jobs, submit, workers):
    if workers == 1:
        return [submit(job) for job in jobs]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(submit, jobs))
