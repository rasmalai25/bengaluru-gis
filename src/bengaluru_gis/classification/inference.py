"""Windowed inference and verified class/confidence tiles."""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.windows import Window

from ..acquisition.exports import compute_tile, tile_lease
from ..acquisition.graphs import NODATA
from ..acquisition.grid import Grid, Tile, ee_geometry, study_geometry
from ..acquisition.workflow import _connect
from ..preprocessing.embeddings import embeddings
from ..provenance import make_manifest, sha256_file, write_json
from ..sampling.inputs import PhaseOne, read_json
from ..validation.raster import _check_grid, pixel_center_mask
from .models import CLASS_CODES, FAMILIES, load_model

LOG = logging.getLogger(__name__)
LEGEND = {"0": "nodata", "1": "built-up", "2": "vegetation", "3": "water", "4": "bare/open land"}
PREDICT_BATCH = 8192


def predict_array(model, data, inside, *, batch_size=PREDICT_BATCH):
    height, width = inside.shape
    if data.shape != (model.n_features_in_, height, width):
        raise ValueError("Wrong number of bands or misaligned prediction tile")
    valid = np.isfinite(data) & (data != NODATA)
    all_valid = valid.all(axis=0)
    if np.any(inside & valid.any(axis=0) & ~all_valid):
        raise ValueError("A prediction pixel has only some predictor bands")
    if tuple(model.classes_) != CLASS_CODES:
        raise ValueError("Four study class codes are required")
    support = np.flatnonzero((inside & all_valid).ravel())
    original = data.reshape(data.shape[0], -1)
    codes = np.zeros(height * width, dtype="uint8")
    confidence = np.full(height * width, NODATA, dtype="float32")
    for index in range(0, len(support), batch_size):
        pos = support[index : index + batch_size]
        values = np.ascontiguousarray(original[:, pos].T)
        scores = model.predict_proba(values)
        if (
            scores.shape != (len(pos), len(CLASS_CODES))
            or not np.isfinite(scores).all()
            or np.any((scores < -1e-6) | (scores > 1 + 1e-6))
        ):
            raise ValueError("Invalid model class scores")
        pick = scores.argmax(axis=1)
        codes[pos] = model.classes_[pick]
        confidence[pos] = scores[np.arange(len(pos)), pick]
    return codes.reshape(height, width), confidence.reshape(height, width)


def child_windows(tile, grid, window_size):
    width, height = tile.shape(grid)
    if width % window_size or height % window_size:
        raise ValueError("Sub-tiles must evenly divide the parent grid")
    size = window_size * grid.pixel_m
    for row in range(0, height, window_size):
        for col in range(0, width, window_size):
            child = Tile(
                tile.west + col * grid.pixel_m,
                tile.south + tile.size_m - (row + window_size) * grid.pixel_m,
                size,
            )
            yield Window(col, row, window_size, window_size), child


def _qa(class_path, score_path, codes, confidence, grid, tile, info):
    stats = {}
    for path, expected, dtype, nodata in (
        (class_path, codes, "uint8", 0),
        (score_path, confidence, "float32", NODATA),
    ):
        with rasterio.open(path) as src:
            tags = src.tags()
            if (
                src.count != 1
                or (src.height, src.width) != tile.shape(grid)
                or src.crs.to_string() != grid.crs
                or src.transform != tile.transform(grid)
                or src.nodata != nodata
                or src.dtypes != (dtype,)
                or tags.get("model_id") != info["model_id"]
                or tags.get("year") != str(info["year"])
                or not np.array_equal(src.read(1), expected)
            ):
                raise ValueError(f"Persisted inference tile failed QA: {tile.id}")
    valid = codes != 0
    if (
        not np.array_equal(valid, confidence != NODATA)
        or not np.isin(codes, [0, *CLASS_CODES]).all()
        or not np.isfinite(confidence).all()
        or not ((confidence[valid] >= 0) & (confidence[valid] <= 1)).all()
    ):
        raise ValueError("Class and score validity disagree")
    stats["predicted_pixels"] = int(valid.sum())
    stats["class_counts"] = {str(c): int((codes == c).sum()) for c in CLASS_CODES}
    return stats


def predict_export(model, info, tile, grid, readers, directory, *, source_id, window_size):
    """Persist one parent tile; checked artifacts are reused under an OS tile lease."""
    directory.mkdir(parents=True, exist_ok=True)
    name = tile.id
    targets = [directory / f"{name}_{suffix}.tif" for suffix in ("class", "confidence")]
    journal = directory / f"{name}.json"
    with tile_lease(journal.with_suffix(".lock")):
        saved = read_json(journal) if journal.is_file() else {}
        if saved and (
            saved.get("model_id") != info["model_id"] or saved.get("source_id") != source_id
        ):
            raise ValueError("Prediction tile directory belongs to another model or source")
        if saved.get("status") == "VERIFIED" and all(
            path.is_file() and sha256_file(path) == saved["files"][path.name] for path in targets
        ):
            return saved
        state = {
            "status": "RUNNING",
            "model_id": info["model_id"],
            "source_id": source_id,
            "data_status": info["data_status"],
            "year": info["year"],
            "tile_id": tile.id,
            "family": info["family"],
            "bands": info["bands"],
            "class_legend": LEGEND,
            "attempt_count": saved.get("attempt_count", 0) + 1,
        }
        write_json(journal, state)
        width, height = tile.shape(grid)
        classes = np.zeros((height, width), dtype="uint8")
        scores = np.full((height, width), NODATA, dtype="float32")
        # Short staging names keep atomic rename below Windows legacy path limits
        # in long workspace and pytest sandbox paths.
        temp = [directory / f".{uuid4().hex[:12]}.tif" for _ in targets]
        start = time.perf_counter()
        prediction_time = 0.0
        try:
            for window, child in child_windows(tile, grid, window_size):
                data, inside = readers(window, child)
                before = time.perf_counter()
                codes, confidence = predict_array(model, data, inside)
                prediction_time += time.perf_counter() - before
                i, j = int(window.row_off), int(window.col_off)
                h, w = codes.shape
                classes[i : i + h, j : j + w] = codes
                scores[i : i + h, j : j + w] = confidence
            for f, values, nodata, description in (
                (temp[0], classes, 0, "land_cover_class"),
                (temp[1], scores, NODATA, "max_model_class_score_uncalibrated"),
            ):
                with rasterio.open(
                    f,
                    "w",
                    driver="GTiff",
                    height=height,
                    width=width,
                    count=1,
                    crs=grid.crs,
                    transform=tile.transform(grid),
                    dtype=values.dtype,
                    nodata=nodata,
                    compress="deflate",
                ) as out:
                    out.write(values, 1)
                    out.set_band_description(1, description)
                    out.update_tags(
                        year=str(info["year"]),
                        model_id=info["model_id"],
                        data_status=info["data_status"],
                        source_id=source_id,
                        class_legend="0 nodata; 1 built-up; 2 vegetation; 3 water; 4 bare/open land",
                    )
                    if info.get("automatic_protocol_sha256"):
                        out.update_tags(
                            validation_status=(
                                "Proxy-supervised land-cover classification — "
                                "independent ground-truth validation unavailable."
                            ),
                            automatic_protocol_sha256=info["automatic_protocol_sha256"],
                        )
            stats = _qa(*temp, classes, scores, grid, tile, info)
            for a, b in zip(temp, targets, strict=True):
                os.replace(a, b)
            state.update(
                status="VERIFIED",
                qa=stats,
                elapsed_s=time.perf_counter() - start,
                prediction_s=prediction_time,
                files={p.name: sha256_file(p) for p in targets},
            )
            write_json(journal, state)
            return state
        except Exception as exc:
            state.update(status="FAILED", exception_type=type(exc).__name__)
            write_json(journal, state)
            raise
        finally:
            for item in temp:
                item.unlink(missing_ok=True)


def infer_city(settings, phase1_path, model_dir, *, tiles=None, output_directory=None, workers=1):
    model, info = load_model(model_dir)
    if info["data_status"] != "real":
        raise ValueError("Synthetic models cannot produce city classification outputs")
    phase1 = PhaseOne.load(settings, phase1_path)
    grid = Grid.from_settings(settings)
    polygon = study_geometry(settings, grid)
    year, family = info["year"], info["family"]
    city_inputs = read_json(phase1.sources_path)["details"]["years"][str(year)]
    directory = output_directory or settings.output("maps", "phase2", info["model_id"])
    alpha = ee = None
    if family == "alphaearth":
        ee = _connect(settings, 240)
        alpha = embeddings(ee, city_inputs["alphaearth"]["assets"], grid.projection(ee))[0]
        alpha = alpha.clip(ee_geometry(ee, polygon, grid))
    selected = list(phase1.tiles) if tiles is None else list(dict.fromkeys(tiles))
    if not selected or not set(selected) <= phase1.tiles.keys():
        raise ValueError("Invalid Phase 1 inference tile selection")
    if not 1 <= workers <= 4:
        raise ValueError("Inference permits one to four concurrent tiles")

    def run_tile(key):
        parent = phase1.tiles[key]
        image = phase1.files[year, key]
        source_id = (
            sha256_file(phase1.sources_path) if family == "alphaearth" else sha256_file(image)
        )

        def reader(window, child, alpha=alpha, image=image, parent=parent):
            inside = pixel_center_mask(polygon, child, grid)
            if family == "alphaearth":
                if not inside.any():
                    return np.full((64, *inside.shape), NODATA, dtype="float32"), inside
                raw = compute_tile(ee, alpha, child, grid, "alphaearth")
                with MemoryFile(raw) as memory, memory.open() as src:
                    _check_grid(src, child, grid, 64)
                    if any(src.descriptions) and src.descriptions != FAMILIES[family]:
                        raise ValueError("Unexpected AlphaEarth band order")
                    return src.read(), inside
            with rasterio.open(image) as src:
                if src.transform != parent.transform(grid) or src.crs.to_string() != grid.crs:
                    raise ValueError("Local Sentinel raster is not on the source affine")
                bands = tuple(name for name in src.descriptions if name in FAMILIES[family])
                if bands != FAMILIES[family]:
                    raise ValueError("Unexpected Sentinel band order")
                return src.read(
                    [src.descriptions.index(name) + 1 for name in bands], window=window
                ), inside

        try:
            # The four 2.5 km chunks ensure a full 64-band 5 km tile never hits
            # the synchronous API payload cap.
            return predict_export(
                model,
                info,
                parent,
                grid,
                reader,
                directory,
                source_id=source_id,
                window_size=parent.shape(grid)[0] // 2,
            )
        except Exception as exc:
            LOG.error("Inference failed for %s: %s", key, type(exc).__name__)
            return {"tile_id": key, "exception_type": type(exc).__name__}

    if workers == 1:
        results = list(map(run_tile, selected))
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(run_tile, selected))
    records = [r for r in results if r.get("status") == "VERIFIED"]
    failures = [r for r in results if r.get("status") != "VERIFIED"]
    predicted = sum(record["qa"]["predicted_pixels"] for record in records)
    expected_coverage = phase1.report["details"]["coverage"][str(year)]["valid_pixels"][
        "alpha_valid" if family == "alphaearth" else "s2_valid"
    ]
    if not failures and len(records) == len(phase1.tiles) and predicted != expected_coverage:
        failures.append(
            {
                "category": "full_area_coverage_mismatch",
                "expected_pixels": expected_coverage,
                "predicted_pixels": predicted,
            }
        )
    full = not failures and len(records) == len(phase1.tiles)
    outputs = [directory / name for record in records for name in record["files"]]
    qa = {
        "model_id": info["model_id"],
        "family": family,
        "year": year,
        "full_area": full,
        "expected": len(phase1.tiles),
        "verified": len(records),
        "failed": failures,
        "class_legend": LEGEND,
        "data_status": "real",
        "predicted_pixels": predicted,
        "expected_full_area_valid_pixels": expected_coverage,
    }
    path = directory / "city_manifest.json"
    write_json(
        path,
        make_manifest(
            settings,
            stage="phase2.infer",
            status="PASSED" if not failures else "FAILED",
            data_status="real",
            inputs=[phase1_path, model_dir / "model.json", model_dir / "model.joblib"],
            outputs=outputs,
            details=qa,
        ),
    )
    return path, qa
