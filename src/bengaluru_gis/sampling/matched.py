"""Authenticated paired sampling with per-batch validation and restartable storage."""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from pyproj import Transformer

from ..acquisition.exports import tile_lease
from ..acquisition.graphs import build_graph
from ..acquisition.grid import Grid, ee_geometry, study_geometry
from ..acquisition.workflow import _connect
from ..datasets import EMBEDDING_BANDS
from ..features.spectral import S2_FEATURES
from ..gee import _failure
from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from .inputs import PhaseOne, read_json, verify_manifest

LOG = logging.getLogger(__name__)
FEATURES = (*EMBEDDING_BANDS, *S2_FEATURES)
BATCH_ROWS = 400


def route(row, grid, size_m):
    pixels = size_m // grid.pixel_m
    west = grid.origin_x + int(row.col) // pixels * size_m
    south = grid.origin_y + int(row.north) // pixels * size_m
    return f"e{west}_n{south}_m{size_m}"


def verified_features(requested, response, grid, local_sentinel, reviewed_classes=(4,)):
    """Require same IDs, coordinates, QA, class and export values for every row."""
    if requested.pixel_id.duplicated().any():
        raise ValueError("Duplicate requested pixel")
    features = response["features"]
    seen = {}
    project = Transformer.from_crs(4326, grid.crs, always_xy=True)
    for item in features:
        props = item["properties"]
        key = props["pixel_id"]
        if key in seen:
            raise ValueError("Duplicate Earth Engine coordinate")
        seen[key] = (props, project.transform(*item["geometry"]["coordinates"]))
    if set(seen) != set(requested.pixel_id):
        raise ValueError(
            f"Earth Engine row identity mismatch: expected {len(requested)}, got {len(seen)}"
        )
    results = []
    for i, row in enumerate(requested.itertuples(index=False)):
        props, xy = seen[row.pixel_id]
        if max(abs(row.x - xy[0]), abs(row.y - xy[1])) > 0.05:
            raise ValueError(f"Earth Engine pixel centre mismatch: {row.pixel_id}")
        reviewed = row.label_source == "REVIEWED_TRAIN"
        if (
            props["eligible"] != 1
            or props["common_features"] != 1
            or (not reviewed and props["dw_candidate"] != row.label)
            or (reviewed and (row.label not in reviewed_classes or row.split != "train"))
        ):
            raise ValueError(f"Proxy eligibility or label mismatch: {row.pixel_id}")
        values = np.array([props[key] for key in FEATURES], dtype=float)
        alpha = values[:64]
        if (
            not np.isfinite(values).all()
            or (values == -9999).any()
            or abs(np.linalg.norm(alpha) - 1) > 0.15
        ):
            raise ValueError(f"Invalid paired features at {row.pixel_id}")
        if not np.allclose(values[64:], local_sentinel[i], atol=1e-5, rtol=0):
            raise ValueError(f"Earth Engine and local Sentinel features disagree: {row.pixel_id}")
        results.append(values.astype("float32"))
    return pd.concat(
        [requested.reset_index(drop=True), pd.DataFrame(results, columns=FEATURES)], axis=1
    )


def _local_features(requested, tile, year, phase1, grid):
    from rasterio.transform import rowcol

    data = phase1.read(
        year, tile, grid, ("eligible", "common_features", "dw_candidate", *S2_FEATURES)
    )
    i, j = rowcol(tile.transform(grid), requested["x"], requested["y"])
    reviewed = requested.label_source.eq("REVIEWED_TRAIN").to_numpy()
    if not (
        (data["common_features"][i, j] == 1)
        & (
            reviewed
            | ((data["eligible"][i, j] == 1) & (data["dw_candidate"][i, j] == requested["label"]))
        )
    ).all():
        raise ValueError("Candidate table no longer agrees with Phase 1 eligibility")
    return np.stack([data[key][i, j] for key in S2_FEATURES], axis=1)


def _sample(ee, graph, batch, grid):
    collection = ee.FeatureCollection(
        [
            ee.Feature(ee.Geometry.Point([row.x, row.y], proj=grid.crs), {"pixel_id": row.pixel_id})
            for row in batch.itertuples(index=False)
        ]
    )
    return graph.sample(collection, copy_properties=["pixel_id"]).getInfo()


def _cached_batch(ee, graph, batch, grid, phase1, year, tile, directory, reviewed_classes=(4,)):
    identity = fingerprint({"year": year, "tile": tile.id, "points": batch.to_dict("records")})[:24]
    artifact, journal = directory / f"{identity}.parquet", directory / f"{identity}.json"
    with tile_lease(journal.with_suffix(".lock")):
        state = (
            read_json(journal)
            if journal.is_file()
            else {"attempts": [], "year": year, "tile": tile.id, "rows": len(batch)}
        )
        if (
            state.get("status") == "VERIFIED"
            and artifact.is_file()
            and sha256_file(artifact) == state["sha256"]
        ):
            return artifact
        if state.get("status") == "RUNNING":
            state["attempts"][-1]["status"] = "INTERRUPTED"
        local = _local_features(batch, tile, year, phase1, grid)
        for retry in range(3):
            attempt = {"status": "RUNNING"}
            state["attempts"].append(attempt)
            state["status"] = "RUNNING"
            write_json(journal, state)
            temp = artifact.with_suffix(f".{uuid4().hex}.part")
            try:
                result = verified_features(
                    batch, _sample(ee, graph, batch, grid), grid, local, reviewed_classes
                )
                result.to_parquet(temp, index=False)
                if not pd.read_parquet(temp).equals(result):
                    raise ValueError("Paired table changed after writing")
                os.replace(temp, artifact)
                attempt["status"] = "VERIFIED"
                state.update(status="VERIFIED", sha256=sha256_file(artifact))
                write_json(journal, state)
                LOG.info("Matched %s %s: %d rows", year, tile.id, len(batch))
                return artifact
            except Exception as exc:
                if isinstance(exc, (ValueError, KeyError, TypeError)):
                    category, message = "row_validation", str(exc)
                else:
                    _, category, message = _failure(exc)
                attempt.update(status="FAILED", category=category, message=message)
                state["status"] = "FAILED"
                write_json(journal, state)
                if retry == 2 or category not in {"network", "quota"}:
                    LOG.error("Paired batch failed %s/%s: %s", year, tile.id, message)
                    return None
                time.sleep(2 ** (retry + 1))
            finally:
                temp.unlink(missing_ok=True)
    raise AssertionError("unreachable")


def extract(settings, prep_path: Path, *, workers=4, probe=False):
    prepared = verify_manifest(settings, prep_path)
    details = prepared["details"]
    directory = settings.local(details["directory"])
    phase1 = PhaseOne.load(settings, settings.local(details["phase1_manifest"]), verify=False)
    grid = Grid.from_settings(settings)
    batch_dir = directory / ("matched_probe_batches" if probe else "matched_batches")
    batch_dir.mkdir(parents=True, exist_ok=True)
    candidates = [directory / "nested_samples.parquet", directory / "development_proxy.parquet"]
    points = pd.concat(
        [pd.read_parquet(path).drop(columns=["seed", "rank"]) for path in candidates],
        ignore_index=True,
    ).drop_duplicates()
    if points.duplicated(["year", "pixel_id"]).any():
        raise ValueError("A paired coordinate has conflicting labels or splits")
    points = points.sort_values(["year", "pixel_id"]).reset_index(drop=True)
    if probe:
        points = (
            points.groupby(["year", "split", "label"], sort=True).head(2).reset_index(drop=True)
        )
    if points.empty:
        raise ValueError("No eligible paired coordinates")
    if not points.label_source.isin({"PROXY", "REVIEWED_TRAIN"}).all():
        raise ValueError("Unknown training label source")
    expanded_stages = {"phase2a.prepare_supplement", "phase2b.prepare_supplement"}
    approved = prepared["stage"] in {
        "phase2.prepare_supplement",
        *expanded_stages,
    } and details.get("approved_amendment")
    reviewed_classes = tuple(details.get("approved_reviewed_classes", [4]))
    if reviewed_classes not in ((4,), (3, 4)) or (
        reviewed_classes != (4,) and prepared["stage"] not in expanded_stages
    ):
        raise ValueError("Unapproved reviewed class scope")
    if points.label_source.eq("REVIEWED_TRAIN").any() and not approved:
        raise ValueError("Reviewed labels may only come from the approved supplementation manifest")
    size_m = next(iter(phase1.tiles.values())).size_m
    points["tile_id"] = [route(row, grid, size_m) for row in points.itertuples()]
    expected = len(points)
    reused = pd.DataFrame()
    inherited = None
    if approved and prepared["stage"] in expanded_stages:
        inherited = settings.local(details["baseline_matched"])
        frozen = verify_manifest(settings, inherited)
        if frozen["status"] != "PASSED" or frozen["details"]["mode"] != "supported_proxy_pool":
            raise ValueError("The baseline feature cache is not verified")
        cache_path = next(
            settings.local(item["path"])
            for item in frozen["outputs"]
            if Path(item["path"]).name == "matched_supported.parquet"
        )
        matches = pd.read_parquet(cache_path)
        metadata = list(points.columns)
        reused = points.merge(matches, on=metadata, validate="one_to_one")
        remaining = points.merge(reused[metadata], on=metadata, how="left", indicator=True)
        points = remaining.loc[remaining["_merge"].eq("left_only"), metadata]
    ee = _connect(settings, 240)
    aoi = ee_geometry(ee, study_geometry(settings, grid), grid)
    sources = read_json(phase1.sources_path)["details"]["years"]
    expected_batches, artifacts = 0, []
    for year, part in points.groupby("year", sort=True):
        graph = build_graph(ee, sources[str(year)], grid, aoi, settings.values["quality"])
        graphs = {"PROXY": graph}
        if approved:
            common = graph.quality.select("common_features").rename("eligible")
            graphs["REVIEWED_TRAIN"] = replace(
                graph, quality=graph.quality.addBands(common, overwrite=True)
            )
        jobs = [
            (tile, source, group.iloc[i : i + BATCH_ROWS].reset_index(drop=True))
            for (tile, source), group in part.groupby(["tile_id", "label_source"], sort=True)
            for i in range(0, len(group), BATCH_ROWS)
        ]
        expected_batches += len(jobs)

        def send(item, graphs=graphs, year=year):
            tile, source, batch = item
            return _cached_batch(
                ee,
                graphs[source],
                batch,
                grid,
                phase1,
                year,
                phase1.tiles[tile],
                batch_dir,
                reviewed_classes,
            )

        with ThreadPoolExecutor(max_workers=workers) as pool:
            artifacts.extend(p for p in pool.map(send, jobs) if p is not None)
    complete = len(artifacts) == expected_batches
    matched = (
        pd.concat([reused, *(pd.read_parquet(path) for path in artifacts)], ignore_index=True)
        if artifacts or len(reused)
        else pd.DataFrame()
    )
    matched = (
        matched.sort_values(["year", "pixel_id"]).reset_index(drop=True)
        if len(matched)
        else matched
    )
    if complete and (len(matched) != expected or matched.duplicated(["year", "pixel_id"]).any()):
        raise ValueError("Matched batch union does not match unique selected coordinates")
    results = {
        "status": "PASSED" if complete else "FAILED",
        "mode": "probe" if probe else "supported_proxy_pool",
        "run": details["run"],
        "requested_rows": expected,
        "rows": len(matched),
        "expected_batches": expected_batches,
        "verified_batches": len(artifacts),
        "reused_baseline_rows": len(reused),
        "four_class_training": details["completion"],
        "batch_directory": batch_dir.relative_to(settings.root).as_posix(),
        "support": matched.groupby(["year", "split", "label"])
        .size()
        .rename("rows")
        .reset_index()
        .to_dict("records")
        if len(matched)
        else [],
    }
    table = directory / (
        ("matched_probe" if probe else "matched_supported")
        + ("" if complete else "_partial")
        + ".parquet"
    )
    matched.to_parquet(table, index=False)
    report = settings.output(
        "provenance", f"phase2_matched_{details['run']}_{'probe' if probe else 'full'}.json"
    )
    write_json(
        report,
        make_manifest(
            settings,
            stage="phase2.matched",
            status=results["status"],
            data_status="real",
            inputs=[prep_path, phase1.sources_path, *([inherited] if inherited else [])],
            outputs=[table, *artifacts],
            details=results,
        ),
    )
    return report, results
