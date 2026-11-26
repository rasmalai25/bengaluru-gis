"""Paired satellite features, reusable verified AlphaEarth batches, and local Sentinel reads."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from pyproj import Transformer
from rasterio.transform import rowcol

from ..acquisition.exports import tile_lease
from ..acquisition.grid import ee_geometry
from ..acquisition.workflow import _connect
from ..datasets import EMBEDDING_BANDS
from ..features.spectral import S2_FEATURES
from ..preprocessing.embeddings import embeddings
from ..provenance import fingerprint, sha256_file, write_json
from ..recovery.common import MATCHED, Study
from ..sampling.inputs import read_json, verify_manifest
from ..sampling.matched import FEATURES
from .common import checked, finish, member, run_dir

KEYS = ["year", "pixel_id", "x", "y"]
ALPHA = list(EMBEDDING_BANDS)
BATCH = 260


def valid_matrix(values, *, norm=False):
    if not np.isfinite(values).all() or (values == -9999).any():
        raise ValueError("Paired feature export contains missing values")
    if norm and (np.abs(np.linalg.norm(values, axis=1) - 1) > 0.15).any():
        raise ValueError("AlphaEarth unit-vector QA failed")


def _read_local(study, points):
    rows = []
    for (year, tile_id), subset in points.groupby(["year", "tile_id"], sort=True):
        tile = study.phase1.tiles[tile_id]
        qa = study.phase1.read(year, tile, study.grid, ("common_features", *S2_FEATURES))
        i, j = rowcol(tile.transform(study.grid), subset.x, subset.y)
        if not np.all(qa["common_features"][i, j] == 1):
            raise ValueError("Phase 3 paired sample is outside the frozen common feature mask")
        block = subset[KEYS].reset_index(drop=True).copy()
        block[list(S2_FEATURES)] = np.column_stack([qa[name][i, j] for name in S2_FEATURES])
        rows.append(block)
    local = pd.concat(rows, ignore_index=True).sort_values(KEYS).reset_index(drop=True)
    valid_matrix(local[list(S2_FEATURES)].to_numpy())
    return local


def _sample(ee, stack, grid, projection, frame):
    features = [
        ee.Feature(ee.Geometry.Point([row.x, row.y], proj=grid.crs), {"pixel_id": row.pixel_id})
        for row in frame.itertuples(index=False)
    ]
    result = stack.sampleRegions(
        collection=ee.FeatureCollection(features),
        properties=["pixel_id"],
        projection=projection,
        geometries=True,
        tileScale=4,
    ).getInfo()
    project = Transformer.from_crs(4326, grid.crs, always_xy=True)
    rows = []
    for geometry, properties in [(o["geometry"], o["properties"]) for o in result["features"]]:
        x, y = project.transform(*geometry["coordinates"])
        rows.append(
            {
                "pixel_id": properties["pixel_id"],
                "remote_x": x,
                "remote_y": y,
                **{name: properties[name] for name in ALPHA},
            }
        )
    if not rows:
        raise ValueError("Earth Engine produced no matching AlphaEarth rows")
    item = pd.DataFrame(rows)
    if item.pixel_id.duplicated().any() or set(item.pixel_id) != set(frame.pixel_id):
        raise ValueError("Earth Engine changed the point membership")
    joined = frame.merge(item, on="pixel_id", validate="one_to_one")
    delta = np.column_stack([joined.x - joined.remote_x, joined.y - joined.remote_y])
    if np.max(np.abs(delta)) > 0.05:
        raise ValueError("Earth Engine does not agree with requested cell centers")
    joined[ALPHA] = joined[ALPHA].astype("float32")
    valid_matrix(joined[ALPHA].to_numpy(), norm=True)
    return joined[[*KEYS, *ALPHA]], float(np.abs(delta).max())


def _cached(ee, stack, grid, p, root, frame, source_sha):
    key = fingerprint({"points": frame[KEYS].to_dict("records"), "sources": source_sha})[:18]
    dest = root / f"{key}.parquet"
    journal = root / f"{key}.json"
    with tile_lease(journal.with_suffix(".lock")):
        state = read_json(journal) if journal.exists() else {"attempts": 0}
        if (
            state.get("status") == "VERIFIED"
            and dest.exists()
            and sha256_file(dest) == state["sha256"]
        ):
            return dest, journal
        for i in range(3):
            temp = dest.with_suffix(f".{uuid4().hex}.tmp")
            try:
                state.update(status="RUNNING", attempts=state["attempts"] + 1)
                write_json(journal, state)
                got, max_delta = _sample(ee, stack, grid, p, frame)
                got.to_parquet(temp, index=False)
                pd.testing.assert_frame_equal(got, pd.read_parquet(temp))
                os.replace(temp, dest)
                state.update(
                    status="VERIFIED",
                    sha256=sha256_file(dest),
                    rows=len(got),
                    max_center_error_m=max_delta,
                )
                write_json(journal, state)
                return dest, journal
            except ValueError:
                write_json(journal, {**state, "status": "VALIDATION_FAILED"})
                raise
            except Exception as exc:
                write_json(
                    journal, {**state, "status": "FAILED", "exception_type": type(exc).__name__}
                )
                if i == 2:
                    raise
                time.sleep(2 ** (i + 1))
            finally:
                temp.unlink(missing_ok=True)
    raise AssertionError("Unreachable")


def match(settings, design_path, split, workers=4):
    design = checked(settings, design_path, "design_" + split)
    study = Study.load(settings, full_hash=False)
    reference = settings.local(MATCHED)
    verify_manifest(settings, reference)
    inputs = [design_path, reference, *study.inputs]
    root = run_dir(settings, "matched_" + split, inputs, [Path(__file__)])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(
            settings, root / "manifest.json", "matched_" + split
        )["details"]
    points = pd.read_parquet(member(settings, design, "points.parquet"))
    if not points.split.eq(split).all() or points.duplicated(KEYS[:2]).any():
        raise ValueError("Feature matching requires one recorded split and unique point identities")
    local = _read_local(study, points)
    cache = pd.read_parquet(
        study.baseline_dir / "matched_supported.parquet", columns=[*KEYS, *FEATURES]
    )
    taken = local.merge(cache, on=KEYS, validate="one_to_one", suffixes=("_local", ""))
    for name in S2_FEATURES:
        if not np.allclose(taken[name + "_local"], taken[name], atol=1e-5, rtol=0):
            raise ValueError("Cached Sentinel values disagree with the frozen local data")
    inherited = taken[[*KEYS, *ALPHA]]
    wanted = local[KEYS].merge(
        inherited[KEYS], on=KEYS, how="left", indicator=True, validate="one_to_one"
    )
    missing = wanted[wanted._merge.eq("left_only")][KEYS]
    derived = []
    outputs = []
    if len(missing):
        ee = _connect(settings, 240)
        grid = study.grid
        p = grid.projection(ee)
        aoi = ee_geometry(ee, study.polygon, grid)
        source_sha = sha256_file(study.phase1.sources_path)
        assets = read_json(study.phase1.sources_path)["details"]["years"]
        batches = root / "batches"
        batches.mkdir(exist_ok=True)
        from functools import partial

        for year, frame in missing.groupby("year", sort=True):
            stack = embeddings(ee, assets[str(year)]["alphaearth"]["assets"], p)[0].clip(aoi)
            slices = [
                frame.iloc[i : i + BATCH].reset_index(drop=True)
                for i in range(0, len(frame), BATCH)
            ]
            with ThreadPoolExecutor(max_workers=workers) as pool:
                run = partial(_cached, ee, stack, grid, p, batches, source_sha=source_sha)
                for result, journal in pool.map(run, slices):
                    derived.append(pd.read_parquet(result))
                    outputs.extend([result, journal])
    all_alpha = pd.concat([inherited, *derived], ignore_index=True)
    match = (
        all_alpha.merge(local, on=KEYS, validate="one_to_one")
        .sort_values(KEYS)
        .reset_index(drop=True)
    )
    if len(match) != len(points) or tuple(match.columns[-77:]) != FEATURES:
        raise ValueError("Paired feature dimensions or coordinate membership changed")
    valid_matrix(match[ALPHA].to_numpy(), norm=True)
    dest = root / "paired_features.parquet"
    match.to_parquet(dest, index=False)
    outputs.append(dest)
    return finish(
        settings,
        root,
        "matched_" + split,
        inputs,
        outputs,
        {
            "rows": len(match),
            "reused_phase2_vectors": len(inherited),
            "fresh_vectors": len(missing),
            "jobs": len(derived),
            "bands": list(FEATURES),
            "split": split,
            "design_sha256": sha256_file(design_path),
            "independent_labels_loaded": False,
        },
    )
