"""Tests for Phase 6 QGIS bundle validation, dashboard data loading, and table consistency."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bengaluru_gis.config import load_settings
from bengaluru_gis.dashboard.data import load_dashboard_data
from bengaluru_gis.reporting.gis_bundle import validate_bundle_index
from bengaluru_gis.visualization.layers import load_raster_preview


def test_phase6_bundle_and_dashboard_data_consistency():
    root = Path(__file__).resolve().parents[1]
    index_path = root / "outputs/maps/phase6/phase6_bundle_index.json"
    if not index_path.is_file():
        pytest.skip("Phase 6 bundle not built yet")

    data = load_dashboard_data(root)
    assert data.bundle["independent_validation"] == "REFERENCE_GROUND_TRUTH_UNAVAILABLE"
    assert len(data.rasters) == 19
    assert len(data.vectors) == 2
    assert len(data.tables) == 11

    # Verify dashboard table values match Phase 5 source CSVs exactly
    assoc = data.tables["associations"]
    assert int(assoc.loc[0, "n"]) == 1929

    # Verify raster preview preserves CRS and downsamples cleanly
    arr, meta = load_raster_preview(
        data.settings.local(data.rasters["lst_2019_l8_c"]["path"]), max_dim=150
    )
    assert meta["crs"] == "EPSG:32643"
    assert max(arr.shape) <= 150


def test_phase6_bundle_rejects_missing_and_model_files(tmp_path):
    root = Path(__file__).resolve().parents[1]
    settings = load_settings(root)

    bad_missing = tmp_path / "missing.json"
    bad_missing.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "independent_validation": "REFERENCE_GROUND_TRUTH_UNAVAILABLE",
                "tables": [{"id": "x", "path": "data/does_not_exist.csv", "sha256": "00"}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError):
        validate_bundle_index(settings, bad_missing)

    bad_model = tmp_path / "model.json"
    bad_model.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "independent_validation": "REFERENCE_GROUND_TRUTH_UNAVAILABLE",
                "tables": [{"id": "m", "path": "outputs/models/fake.joblib", "sha256": "00"}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Model artifacts are forbidden"):
        validate_bundle_index(settings, bad_model)
