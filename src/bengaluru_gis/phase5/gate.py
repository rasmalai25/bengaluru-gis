"""Stage 5.0: Phase 3.5/4 dependency gate and protected baseline hash snapshot."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import rasterio
from affine import Affine

from ..provenance import sha256_file, write_json
from ..sampling.inputs import verify_manifest
from .common import finish_stage, load_phase5_config, run_dir, verify_stage

EXPECTED_AFFINE = Affine(10.0, 0.0, 765000.0, 0.0, -10.0, 1455000.0)
EXPECTED_SHAPE = (3500, 4000)

PHASE35_READINESS = "data/interim/phase3_5/readiness_c2f9693a32af72cc/manifest.json"
PHASE4_DEPENDENCY = "data/interim/phase4/dependency_52483a4aae81d52e/manifest.json"
PHASE4_CHANGE = "data/interim/phase4/change_35c398f9121d46fd/manifest.json"
PHASE4_SPATIAL = "data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json"

PHASE3_CLASS_MOSAICS = (
    "outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif",
    "outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif",
    "outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif",
    "outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif",
)
PHASE4_REQUIRED_RASTERS = (
    "outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_transition.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/sentinel_transition.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_gain.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_loss.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/sentinel_gain.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/sentinel_loss.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/mask_A.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/mask_B.tif",
    "outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif",
)


def _validate_phase4_raster(path: Path) -> dict:
    with rasterio.open(path) as src:
        if src.crs is None or src.crs.to_epsg() != 32643:
            raise ValueError(f"Unexpected CRS in {path}: {src.crs}")
        if src.shape != EXPECTED_SHAPE:
            raise ValueError(f"Unexpected shape in {path}: {src.shape}")
        if src.transform != EXPECTED_AFFINE:
            raise ValueError(f"Unexpected transform in {path}: {src.transform}")
        return {
            "path": path.as_posix(),
            "sha256": sha256_file(path),
            "dtype": src.dtypes[0],
            "nodata": src.nodata,
            "shape": list(src.shape),
        }


def run_dependency_gate(settings) -> Path:
    """Validate all Phase 3.5 and Phase 4 inputs and snapshot protected baseline hashes."""
    cfg_path, cfg = load_phase5_config(settings)
    boundary_path = settings.boundary
    p35_path = settings.local(PHASE35_READINESS)
    p4_dep_path = settings.local(PHASE4_DEPENDENCY)
    p4_chg_path = settings.local(PHASE4_CHANGE)
    p4_spa_path = settings.local(PHASE4_SPATIAL)
    gpkg_path = settings.local("data/interim/phase4/spatial_db1f0b9f6867d185/spatial_summary.gpkg")
    grid_csv_path = settings.local("data/interim/phase4/spatial_db1f0b9f6867d185/grid_500m.csv")

    raster_paths = [
        *(settings.local(rel) for rel in PHASE3_CLASS_MOSAICS),
        *(settings.local(rel) for rel in PHASE4_REQUIRED_RASTERS),
    ]
    inputs = [
        cfg_path,
        boundary_path,
        p35_path,
        p4_dep_path,
        p4_chg_path,
        p4_spa_path,
        gpkg_path,
        grid_csv_path,
        *raster_paths,
    ]
    root = run_dir(settings, "gate", inputs, [Path(__file__)])
    manifest_path = root / "manifest.json"
    if manifest_path.is_file():
        verify_stage(settings, manifest_path, "gate")
        return manifest_path
    root.mkdir(parents=True, exist_ok=True)

    p35_doc = verify_manifest(settings, p35_path)
    p4_dep_doc = verify_manifest(settings, p4_dep_path)
    p4_chg_doc = verify_manifest(settings, p4_chg_path)
    p4_spa_doc = verify_manifest(settings, p4_spa_path)

    raster_meta = [_validate_phase4_raster(p) for p in raster_paths]

    grid_gdf = gpd.read_file(gpkg_path, layer="grid_500m")
    grid_csv = pd.read_csv(grid_csv_path)
    if len(grid_gdf) != len(grid_csv):
        raise ValueError("Phase 4 grid_500m GeoPackage and CSV row counts differ")

    protected_rows = [
        {
            "path": p.resolve().relative_to(settings.root).as_posix(),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
        for p in inputs
    ]
    protected_index = root / "protected_baseline_hashes.json"
    write_json(protected_index, {"files": protected_rows, "count": len(protected_rows)})

    details = {
        "phase35_decision": p35_doc.get("details", {}).get("decision", "CONDITIONAL_GO_PHASE_5"),
        "phase4_status": p4_dep_doc.get("details", {}).get("status", "PHASE4_PROVISIONAL_COMPLETE"),
        "phase4_change_run": p4_chg_doc.get("details", {}).get("run"),
        "phase4_spatial_run": p4_spa_doc.get("details", {}).get("run"),
        "phase4_grid_500m_cells": int(len(grid_gdf)),
        "raster_count_validated": len(raster_meta),
        "protected_file_count": len(protected_rows),
        "missing_prerequisites": [
            "Landsat 8/9 C2 T1 L2 L2SP thermal composites (2019, 2024)",
            "Full-city AlphaEarth 2019-2024 embedding angular-change raster",
        ],
        "config_analysis": cfg["analysis"],
    }
    return finish_stage(settings, root, "gate", inputs, [protected_index], details)


def verify_baseline_integrity(settings, gate_manifest_path: Path) -> dict:
    """Recheck all protected Phase 0-4 baseline hashes recorded at Stage 5.0."""
    gate_doc = verify_stage(settings, gate_manifest_path, "gate")
    hash_file = settings.local(gate_doc["outputs"][0]["path"])
    import json

    recorded = json.loads(hash_file.read_text("utf-8"))["files"]
    mismatches = []
    missing = []
    for row in recorded:
        p = settings.local(row["path"])
        if not p.is_file():
            missing.append(row["path"])
            continue
        actual = sha256_file(p)
        if actual != row["sha256"]:
            mismatches.append({"path": row["path"], "expected": row["sha256"], "actual": actual})
    return {
        "checked": len(recorded),
        "missing": missing,
        "mismatches": mismatches,
        "passed": len(missing) == 0 and len(mismatches) == 0,
    }
