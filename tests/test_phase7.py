"""Tests for Phase 7 independent final archival audit and verification labels."""

from __future__ import annotations

import json
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.final import run_phase7_final_audit


def test_phase7_final_audit_independent_checks(tmp_path):
    root = Path(__file__).resolve().parents[1]
    bundle = root / "outputs/maps/phase6_v2/phase6_bundle_index.json"
    assert bundle.is_file(), f"Missing Phase 6 v2 bundle: {bundle}"

    settings = load_settings(root)
    out = run_phase7_final_audit(
        settings,
        out_path=tmp_path / "phase7_v2_test_manifest.json",
    )
    assert out.is_file()
    doc = json.loads(out.read_text("utf-8"))
    assert doc["status"] == "PASSED"
    assert doc["stage"] == "phase7.final_audit_v2"
    d = doc["details"]
    assert d["baseline_integrity"]["passed"] is True
    assert d["independent_validation"] == "REFERENCE_GROUND_TRUTH_UNAVAILABLE"
    assert d["source_reported_phase3_4"]["verification_status"] == "SOURCE_REPORTED"
    iv = d["independently_verified_phase5_7"]
    assert iv["verification_status"] == "INDEPENDENTLY_VERIFIED"
    assert iv["thermal_common_support_30m"]["common_pixels_30m"] == 561404
    assert iv["thermal_common_support_30m"]["max_abs_diff_vs_manifest"] < 1e-4
    assert iv["thermal_common_support_30m"]["anomaly_identity_max_abs_error"] < 1e-4
    assert iv["l9_matched_support_30m"]["max_abs_diff_vs_csv"] < 1e-4
    assert iv["associations_500m"]["max_abs_diff_vs_csv"] < 1e-4
    assert iv["spatial_autocorrelation_queen"]["max_abs_diff_vs_csv"] < 1e-10
    assert iv["gi_star_and_by_fdr"]["gi_star_max_abs_diff"] < 1e-10
    assert iv["gi_star_and_by_fdr"]["by_fdr_max_abs_diff"] < 1e-10
    assert len(d["datasets_and_licenses"]) == 6
