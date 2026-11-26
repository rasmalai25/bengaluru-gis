"""Tests for Phase 7 final archival audit and report deliverables."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.final import run_phase7_final_audit


def test_phase7_final_audit_and_reports():
    root = Path(__file__).resolve().parents[1]
    bundle = root / "outputs/maps/phase6/phase6_bundle_index.json"
    if not bundle.is_file():
        pytest.skip("Phase 6 bundle not built yet")

    settings = load_settings(root)
    out = run_phase7_final_audit(settings)
    assert out.is_file()
    doc = json.loads(out.read_text("utf-8"))
    assert doc["status"] == "PASSED"
    assert doc["details"]["baseline_integrity"]["passed"] is True
    assert doc["details"]["independent_validation"] == "REFERENCE_GROUND_TRUTH_UNAVAILABLE"
    assert doc["details"]["recomputed_phase5_thermal"]["common_pixels_30m"] == 561404
    assert len(doc["details"]["datasets_and_licenses"]) == 6
