"""Pinned, aligned exploratory probability vectors and independently dated map context."""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import numpy as np
import rasterio
from rasterio.io import MemoryFile

from ..acquisition.assets import group_dates
from ..acquisition.exports import tile_lease
from ..acquisition.grid import ee_geometry
from ..acquisition.workflow import _connect
from ..datasets import DW_PROBABILITIES
from ..gee import _failure, _http_status
from ..labels.dynamic_world import GROUPS, _winner
from ..provenance import make_manifest, sha256_file, write_json
from ..sampling.inputs import read_json, verify_manifest
from ..validation.raster import _check_grid
from .common import Study

LOG = logging.getLogger(__name__)
NODATA = -9999.0
# The provider's stored probabilities are rounded independently. Retain their
# values and separately verify the frozen winner, margin and observation support.
VECTOR_SUM_ATOL = 1e-4
GROUP_ATOL = 1e-6
SEAM_TILES = {"e800000_n1430000_m5000", "e800000_n1435000_m5000"}
WORLDCOVER = {"wc2020": "ESA/WorldCover/v100", "wc2021": "ESA/WorldCover/v200"}
ANNUAL = tuple(f"annual_{key}" for key in DW_PROBABILITIES)
QUARTER = tuple(f"{label}_q{i}" for i in range(1, 5) for label in ("bare", "water"))
EXTRAS = ("bare_daily_peak", "water_daily_peak", "bare_days", "vegetation_days", "built_days")
BANDS = (*ANNUAL, *QUARTER, *EXTRAS, *WORLDCOVER)
WORLD_CLASSES = (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100)


def grouped_probabilities(values):
    lookup = dict(zip(DW_PROBABILITIES, values, strict=True))
    return np.stack([sum(lookup[k] for k in members) for members in GROUPS.values()])


def frozen_discrepancy(grouped, probability, margin):
    pair = np.sort(grouped, axis=0)[-2:]
    return (np.abs(pair[-1] - probability) > GROUP_ATOL) | (
        np.abs(pair[-1] - pair[-2] - margin) > GROUP_ATOL
    )


def _combine(image, ee):
    bands = [
        image.select(list(keys)).reduce(ee.Reducer.sum()).rename(name)
        for name, keys in GROUPS.items()
    ]
    return bands[0].addBands(bands[1:])


def graph(ee, records, projection, ancillary, aoi):
    def read(asset):
        image = ee.Image(asset).select(list(DW_PROBABILITIES))
        return image.updateMask(image.mask().reduce(ee.Reducer.min())).reproject(projection)

    daily = [
        (
            date,
            ee.ImageCollection.fromImages([read(row["id"]) for row in assets])
            .mosaic()
            .setDefaultProjection(projection),
        )
        for date, assets in group_dates(records)
    ]
    quarterly, published = [], []
    for quarter in range(4):
        days = [image for day, image in daily if (int(day[5:7]) - 1) // 3 == quarter]
        if days:
            average = ee.ImageCollection.fromImages(days).mean().setDefaultProjection(projection)
            quarterly.append(average)
        else:
            average = ee.Image.constant([NODATA] * 9).rename(list(DW_PROBABILITIES))
        published.append(
            average.select(["bare", "water"]).rename(
                [f"bare_q{quarter + 1}", f"water_q{quarter + 1}"]
            )
        )
    annual = ee.ImageCollection.fromImages(quarterly).mean().setDefaultProjection(projection)
    peaks = (
        ee.ImageCollection.fromImages([image.select(["bare", "water"]) for _, image in daily])
        .max()
        .setDefaultProjection(projection)
    )
    counts = []
    for _, image in daily:
        winner, _, margin = _winner(_combine(image, ee))
        counts.append(
            winner.eq(4)
            .And(margin.gt(0))
            .rename("bare_days")
            .addBands(
                [
                    winner.eq(2).And(margin.gt(0)).rename("vegetation_days"),
                    winner.eq(1).And(margin.gt(0)).rename("built_days"),
                ]
            )
        )
    dates = ee.ImageCollection.fromImages(counts).sum().setDefaultProjection(projection)
    return (
        annual.rename(list(ANNUAL))
        .addBands(published + [peaks.rename(list(EXTRAS[:2])), dates, *ancillary.values()])
        .select(list(BANDS))
        .clip(aoi)
        .toFloat()
        .unmask(NODATA, False)
    )


def _ancillary(ee, aoi, projection):
    ids, rasters = {}, {}
    for name, collection in WORLDCOVER.items():
        group = ee.ImageCollection(collection).filterBounds(aoi).sort("system:index")
        listed = group.aggregate_array("system:index").getInfo()
        if not listed:
            raise ValueError(f"No WorldCover assets for {collection}")
        ids[name] = [f"{collection}/{value}" if "/" not in value else value for value in listed]
        rasters[name] = (
            ee.ImageCollection.fromImages(
                [ee.Image(value).select("Map").reproject(projection) for value in ids[name]]
            )
            .mosaic()
            .setDefaultProjection(projection)
            .rename(name)
        )
    return ids, rasters


def verify_pixels(raw, tile, year, study):
    with MemoryFile(raw) as memory, memory.open() as source:
        _check_grid(source, tile, study.grid, len(BANDS))
        if any(source.descriptions) and source.descriptions != BANDS:
            raise ValueError("Exploratory evidence changed band order")
        array = source.read()
    q = study.phase1.read(
        year,
        tile,
        study.grid,
        ("aoi", "dw_winner", "dw_probability", "dw_margin", "dw_days", "dw_quarters"),
    )
    on = q["aoi"] == 1
    valid = on & (q["dw_days"] > 0)
    array[:, ~on] = NODATA
    annual = array[: len(ANNUAL), valid]
    residual = float(np.abs(annual.sum(0, dtype=np.float64) - 1).max(initial=0))
    if (
        not np.isfinite(array).all()
        or ((annual < 0) | (annual > 1.00001)).any()
        or residual > VECTOR_SUM_ATOL
    ):
        raise ValueError(f"Invalid annual Dynamic World vector (sum deviation {residual:.8g})")
    if not np.array_equal((array[0] != NODATA) & on, valid):
        raise ValueError("Exploratory annual support differs from frozen Dynamic World")
    grouped = grouped_probabilities(annual)
    pair = np.sort(grouped, axis=0)[-2:]
    difference = frozen_discrepancy(grouped, q["dw_probability"][valid], q["dw_margin"][valid])
    if difference.any():
        # Four pinned tile-year requests localize the discrepancy to a single
        # provider grid column; downstream discovery excludes these centers.
        columns = np.where(valid)[1][difference]
        if tile.id not in SEAM_TILES or not np.all(columns == 17):
            raise ValueError(
                f"Unexpected frozen-score discrepancy at columns {np.unique(columns).tolist()}"
            )
    # Summing separately mapped vegetation bands can reverse exact float ties,
    # so only assert the identity at separations resolved above numeric error.
    strict = (pair[-1] - pair[-2]) > GROUP_ATOL
    if not np.array_equal((grouped.argmax(axis=0) + 1)[strict], q["dw_winner"][valid][strict]):
        raise ValueError("Annual winner differs outside floating-point ties")
    for key in (*QUARTER, *EXTRAS[:2]):
        values = array[BANDS.index(key), on]
        if np.any((values != NODATA) & ((values < 0) | (values > 1.00001))):
            raise ValueError(f"Probability outside valid range: {key}")
    quarters = np.stack([array[BANDS.index(f"bare_q{i}"), on] != NODATA for i in range(1, 5)])
    if not np.array_equal(quarters.sum(0), q["dw_quarters"][on]):
        raise ValueError("Quarter support does not match Phase 1")
    for key in WORLDCOVER:
        if not np.isin(array[BANDS.index(key), on], (*WORLD_CLASSES, NODATA)).all():
            raise ValueError("WorldCover contains an invalid class code")
    return array, int(valid.sum()), residual, int(difference.sum())


def _job(ee, study, expression, year, tile, root, previous):
    journal = root / f"{year}_{tile.id}.json"
    target = root / f"{year}_{tile.id}.tif"
    with tile_lease(journal.with_suffix(".lock")):
        state = read_json(journal) if journal.is_file() else {"attempts": []}
        if (
            state.get("status") == "VERIFIED"
            and target.is_file()
            and sha256_file(target) == state["sha256"]
        ):
            return target, state["support"], state["max_sum_deviation"], state["score_seam"]
        if state.get("status") == "RUNNING":
            state["attempts"][-1]["status"] = "INTERRUPTED"
        for retry in range(3):
            note = {"status": "RUNNING"}
            state["attempts"].append(note)
            state["status"] = "RUNNING"
            write_json(journal, state)
            tmp = root / f".{uuid4().hex[:12]}.tif"
            try:
                verified_source = previous.get(target.name)
                raw = (
                    verified_source.read_bytes()
                    if verified_source
                    else ee.data.computePixels(
                        {
                            "expression": expression,
                            "bandIds": list(BANDS),
                            "grid": tile.request_grid(study.grid),
                            "fileFormat": "GEO_TIFF",
                        }
                    )
                )
                array, support, residual, differences = verify_pixels(raw, tile, year, study)
                with rasterio.open(
                    tmp,
                    "w",
                    driver="GTiff",
                    count=len(BANDS),
                    dtype="float32",
                    width=array.shape[2],
                    height=array.shape[1],
                    crs=study.grid.crs,
                    transform=tile.transform(study.grid),
                    nodata=NODATA,
                    compress="deflate",
                    interleave="band",
                ) as out:
                    out.write(array)
                    out.descriptions = BANDS
                    out.update_tags(year=str(year), tile_id=tile.id, state="REAL_DATA_UNREVIEWED")
                with rasterio.open(tmp) as out:
                    _check_grid(out, tile, study.grid, len(BANDS))
                    if out.descriptions != BANDS or not np.array_equal(out.read(), array):
                        raise ValueError("Reopened evidence export differs")
                os.replace(tmp, target)
                note["status"] = "VERIFIED"
                state.update(
                    status="VERIFIED",
                    sha256=sha256_file(target),
                    support=support,
                    max_sum_deviation=residual,
                    score_seam=differences,
                )
                if verified_source:
                    state["revalidated_from"] = verified_source.relative_to(
                        study.settings.root
                    ).as_posix()
                write_json(journal, state)
                LOG.info("Verified %s %s evidence", year, tile.id)
                return target, support, residual, differences
            except Exception as exc:
                _, category, message = _failure(exc)
                if isinstance(exc, ValueError):
                    category, message = "validation", str(exc)
                note.update(status="FAILED", category=category, message=message)
                state["status"] = "FAILED"
                write_json(journal, state)
                if retry == 2 or (
                    category not in {"network", "quota"} and _http_status(exc) != 500
                ):
                    LOG.error("Evidence failed for %s %s: %s", year, tile.id, message)
                    return None
                time.sleep(2 ** (retry + 1))
            finally:
                tmp.unlink(missing_ok=True)
    raise AssertionError("unreachable")


def collect(settings, *, workers=6, resume_from=None):
    study = Study.load(settings)
    root = study.location("evidence", [Path(__file__), *([resume_from] if resume_from else [])])
    manifest = root / "manifest.json"
    if manifest.is_file():
        return manifest, verify_manifest(settings, manifest)["details"]
    ee = _connect(settings, 240)
    aoi = ee_geometry(ee, study.polygon, study.grid)
    projection = study.grid.projection(ee)
    ids, ancillary = _ancillary(ee, aoi, projection)
    previous = {}
    if resume_from:
        prior = verify_manifest(settings, resume_from)
        if (
            prior["stage"] != "phase2a.evidence"
            or prior["details"]["ancillary"] != ids
            or prior["details"]["bands"] != list(BANDS)
            or [settings.local(item["path"]) for item in prior["inputs"][: len(study.inputs)]]
            != study.inputs
        ):
            raise ValueError("Prior evidence does not use the same pinned input and band lineage")
        previous = {Path(i["path"]).name: settings.local(i["path"]) for i in prior["outputs"]}
    pinned = root / "ancillary.json"
    if pinned.is_file() and read_json(pinned) != ids:
        raise ValueError("WorldCover asset IDs changed during a resumable evidence run")
    write_json(pinned, ids)
    sources = read_json(study.phase1.sources_path)["details"]["years"]
    outputs, supports, deviations, seams, missing = [], {}, {}, {}, []
    for year in settings.years:
        image = graph(ee, sources[str(year)]["dynamic_world"]["assets"], projection, ancillary, aoi)
        tiles = list(study.phase1.tiles.values())

        def send(tile, image=image, year=year):
            return _job(ee, study, image, year, tile, root, previous)

        supports[str(year)] = 0
        deviations[str(year)] = 0.0
        seams[str(year)] = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for tile, result in zip(tiles, pool.map(send, tiles), strict=True):
                if result is None:
                    missing.append([year, tile.id])
                else:
                    path, support, residual, differences = result
                    outputs.append(path)
                    supports[str(year)] += support
                    deviations[str(year)] = max(deviations[str(year)], residual)
                    if differences:
                        seams[str(year)][tile.id] = differences
    details = {
        "state": "REAL_DATA_UNREVIEWED",
        "verified_tiles": len(outputs),
        "missing": missing,
        "reviewed_labels": 0,
        "pixel_support": supports,
        "max_probability_sum_deviation": deviations,
        "probability_sum_tolerance": VECTOR_SUM_ATOL,
        "frozen_score_seam_pixels": seams,
        "revalidated_prior_tiles": len(previous),
        "bands": list(BANDS),
        "ancillary": ids,
    }
    write_json(
        manifest if not missing else root / "partial_manifest.json",
        make_manifest(
            settings,
            stage="phase2a.evidence",
            status="PASSED" if not missing else "FAILED",
            data_status="real",
            inputs=[*study.inputs, pinned, *([resume_from] if resume_from else [])],
            outputs=outputs,
            details=details,
        ),
    )
    if missing:
        raise ValueError(f"{len(missing)} evidence tiles incomplete; rerun to resume")
    return manifest, details
