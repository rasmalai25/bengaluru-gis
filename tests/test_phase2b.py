"""Phase 2B engineering fixtures. No fixture constitutes a human observation."""

import sqlite3
from dataclasses import replace
from itertools import product

import pandas as pd
import pytest
from affine import Affine

from bengaluru_gis.acquisition.grid import Grid
from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import sha256_file, write_json
from bengaluru_gis.recovery import governance as gov
from bengaluru_gis.recovery import readiness as gate
from bengaluru_gis.recovery.operations import _registry
from bengaluru_gis.recovery.promotion import submission
from bengaluru_gis.recovery.records import PUBLIC, Ledger, RolePacket
from bengaluru_gis.recovery.reference_ops import REFERENCE_ADJ, _adjudication
from bengaluru_gis.recovery.seam import SEAM_EASTING, grid_request, summary
from bengaluru_gis.recovery.validation import budget_rows, execute_models


def test_explicit_edge_coordinate_and_no_half_pixel_shift():
    grid = Grid("EPSG:32643", 10, 0, 0)
    request = grid_request(grid, 800140, 1435000, 7, 500)
    a = request["affineTransform"]
    transform = Affine(
        a["scaleX"], a["shearX"], a["translateX"], a["shearY"], a["scaleY"], a["translateY"]
    )
    assert transform @ (3.5, 0.5) == (SEAM_EASTING, 1434995)
    assert transform @ (2.5, 0.5) == (SEAM_EASTING - 10, 1434995)
    assert request["dimensions"] == {"width": 7, "height": 500}


def seam_fixture():
    local = pd.DataFrame(
        [
            {
                "year": 2019,
                "pixel_id": "grid-test",
                "y": 1434995.0,
                "bbmp_boundary_distance_m": 40.0,
                "native_minus_frozen_probability": 0.03,
                "native_minus_frozen_margin": 0.01,
            }
        ]
    )
    controls = pd.DataFrame(
        [
            {
                "year": 2019,
                "pixel_id": "grid-test",
                "original_probability": 0.57,
                "dw_probability": 0.57,
                "original_margin": 0.19,
                "dw_margin": 0.19,
                "original_days": 20,
                "dw_days": 20,
                "original_quarters": 4,
                "dw_quarters": 4,
                "original_winner": 1,
                "dw_winner": 1,
                "unweighted_probability": 0.60,
                "native_probability": 0.60,
                "unweighted_margin": 0.20,
                "native_margin": 0.20,
            }
        ]
    )
    assets = pd.DataFrame(
        [
            {
                "year": 2019,
                "x": SEAM_EASTING,
                "native_mask": 0.95,
                "raw_built": 0.60,
                "weighted_built": 0.57,
                "unweighted_built": 0.60,
            }
        ]
    )
    return controls, assets, local


def test_reducer_attribution_requires_source_mask_and_corrected_same_centers():
    controls, assets, local = seam_fixture()
    result = summary(controls, assets, local)["2019"]
    assert result["quarantined"] == 1 and result["max_unweighted_vs_native_error"] == 0
    with pytest.raises(ValueError, match="localized discrepancy"):
        summary(controls, assets, local.assign(pixel_id="wrong-center"))
    with pytest.raises(ValueError, match="not proved"):
        summary(controls, assets.assign(native_mask=0.9), local)
    with pytest.raises(ValueError, match="not proved"):
        summary(controls.assign(unweighted_margin=0.17), assets, local)
    with pytest.raises(ValueError, match="frozen rasters"):
        summary(controls.assign(original_probability=0.56), assets, local)


def fixture(role="R1"):
    return {
        "decision": "interpretable",
        "class_code": "4",
        "mixed": "no",
        "ambiguity": "no",
        "surface_subtype": "exposed soil",
        "confidence": "high",
        "interpretation": "ENGINEERING ONLY",
        "imagery_provider": "synthetic",
        "image_reference": "synthetic",
        "license_or_terms": "fixture",
        "capture_date_start": "2019-01-03",
        "capture_date_end": "2019-01-08",
    }


def test_drafts_private_append_only_and_resume_after_invalid_submission(tmp_path):
    settings = load_settings(tmp_path)
    phase = tmp_path / "phase1.json"
    write_json(phase, {"data": "ENGINEERING_SYNTHETIC"})
    path = tmp_path / "assignment.json"
    site = dict(zip(PUBLIC, ("fixture", 2019, 5, 5, 77.6, 13, 10), strict=True))
    write_json(
        path,
        {
            "schema": 1,
            "track": "training",
            "slot": "R1",
            "phase1_manifest": phase.name,
            "phase1_manifest_sha256": sha256_file(phase),
            "assigned_reviewer": "fixture-a",
            "rows": [site],
        },
    )
    packet = RolePacket.load(settings, path)
    workspace = tmp_path / "workspace"
    with pytest.raises(ValueError, match="identity assigned"):
        Ledger(packet, workspace, "fixture-b")
    ledger = Ledger(packet, workspace, "fixture-a")
    ledger.save_draft("fixture", 2019, {"interpretation": "unfinished engineering fixture"})
    with pytest.raises(ValueError, match="Choose one class"):
        ledger.submit("fixture", 2019, fixture() | {"class_code": "7"})
    assert not ledger.latest()
    empty = ledger.export(settings)
    assert submission(settings, empty, path, "R1", "training")[0].empty
    with ledger.connection() as db, pytest.raises(sqlite3.IntegrityError, match="append only"):
        db.execute("DELETE FROM drafts")
    resumed = Ledger(packet, workspace, "fixture-a")
    assert resumed.latest_drafts()["fixture", 2019]["content"]["interpretation"].startswith(
        "unfinished"
    )
    resumed.submit("fixture", 2019, fixture())
    assert not resumed.latest_drafts() and resumed.draft_history()[-1]["submitted_revision"] == 1
    resumed.save_draft("fixture", 2019, {"interpretation": "unsubmitted revision fixture"})
    exported = resumed.export(settings)
    assert empty != exported
    released = submission(settings, exported, path, "R1", "training")[0]
    assert released.iloc[0].interpretation == "ENGINEERING ONLY"
    assert len(resumed.history()) == 1 and resumed.export(settings) == exported


def test_role_registry_requires_distinct_training_and_reference_identities(tmp_path):
    file = tmp_path / "roles.json"
    data = {"training": {"R1": "one", "R2": "two"}, "reference": {"R1": "three", "R2": "four"}}
    write_json(file, data)
    assert _registry(file) == data
    data["reference"]["R1"] = " ONE "
    write_json(file, data)
    with pytest.raises(ValueError, match="four distinct"):
        _registry(file)


def test_governance_rejects_blank_stale_and_coupled_water_approval(tmp_path, monkeypatch):
    settings = load_settings(tmp_path)
    discovery = tmp_path / "fixture_manifest.json"
    write_json(discovery, {"data": "ENGINEERING_SYNTHETIC"})
    write_json(settings.local(gov.BASELINE), {"config_sha256": "fixture"})
    monkeypatch.setattr(gov, "verify", lambda *a: None)
    bare, water = (tmp_path / f"{key}.json" for key in ("bare", "water"))
    unsigned = gov.decision_template(settings, discovery, "class4")
    write_json(bare, unsigned)
    with pytest.raises(ValueError, match="PENDING HUMAN APPROVAL"):
        gov.scoped_approval(settings, discovery, bare)
    fields = {
        "status": "APPROVED",
        "approved_by": "fixture coordinator",
        "approved_at": "2024-05-04",
        "decision_reference": "ENGINEERING_SYNTHETIC",
        "allowed_years": [2019, 2024],
        "max_training_budget": 50,
    }
    write_json(bare, unsigned | fields | {"reviewed_classes": [3, 4]})
    with pytest.raises(ValueError, match="authorize class 4 only"):
        gov.scoped_approval(settings, discovery, bare)
    write_json(bare, unsigned | fields)
    assert gov.scoped_approval(settings, discovery, bare)["reviewed_classes"] == [4]
    w = gov.decision_template(settings, discovery, "water") | fields
    write_json(water, w | {"water_option": "diagnostic_sensitivity_only"})
    assert gov.scoped_approval(settings, discovery, bare, water)["reviewed_classes"] == [4]
    write_json(
        water, w | {"water_option": "reviewed_water_frozen_sampler", "reviewed_classes": [3]}
    )
    assert gov.scoped_approval(settings, discovery, bare, water)["reviewed_classes"] == [3, 4]
    write_json(
        water,
        w
        | {
            "water_option": "reviewed_water_frozen_sampler",
            "reviewed_classes": [3],
            "extra": "unimplemented",
        },
    )
    with pytest.raises(ValueError, match="Unsupported approval conditions"):
        gov.scoped_approval(settings, discovery, bare, water)


def test_reference_adjudication_needs_third_identity_and_same_year_evidence():
    adjudication = {
        "site_id": "fixture",
        "year": 2019,
        "adjudicator_id": "third",
        "decision": "interpretable",
        "class_code": "2",
        "rationale": "engineering fixture",
        "capture_date_start": "2019-02-05",
        "capture_date_end": "2019-02-06",
        "imagery_provider": "fixture",
        "image_reference": "fixture",
        "license_or_terms": "fixture",
    }
    notes = pd.DataFrame([adjudication], columns=REFERENCE_ADJ)
    _adjudication(notes, {"first", "second"}, {("fixture", 2019)})
    with pytest.raises(ValueError, match="independent"):
        _adjudication(
            notes.assign(adjudicator_id=" FIRST "), {"first", "second"}, {("fixture", 2019)}
        )
    with pytest.raises(ValueError, match="same-year"):
        _adjudication(notes.assign(capture_date_end="2024-02-05"), set(), {("fixture", 2019)})
    with pytest.raises(ValueError, match="documented conflict"):
        _adjudication(notes, {"first", "second"}, set())


def test_budget_audit_needs_all_years_classes_seeds_and_matched_coordinates(tmp_path):
    settings = load_settings(tmp_path)
    settings = replace(
        settings, values={**settings.values, "experiment": {"seeds": [11], "budgets": [5, 10]}}
    )
    floors = []
    rows = []
    for year, code in product(settings.years, [1, 2, 3, 4]):
        for n in range(1, 11):
            floors.append(
                {
                    "year": year,
                    "label": code,
                    "seed": 11,
                    "rank": n,
                    "pixel_id": f"test_{year}_{code}_{n}",
                    "x": n * 60.0,
                    "y": float(code) * 1000,
                    "split": "train",
                    "block_id": f"b{n % 5}",
                    "label_source": "REVIEWED_TRAIN" if code == 4 else "PROXY",
                }
            )
        for budget in (5, 10):
            rows.append(
                {
                    "year": year,
                    "label": code,
                    "seed": 11,
                    "budget": budget,
                    "available": True,
                    "selected": budget,
                    "candidate_pixels": 10,
                }
            )
    chosen = pd.DataFrame(floors)
    checks = pd.DataFrame(rows)
    pair_fields = ["year", "pixel_id", "label", "label_source", "split", "block_id", "x", "y"]
    pairs = set(chosen[pair_fields].itertuples(index=False, name=None))
    result = budget_rows(settings, checks, chosen, pairs, ceiling=5, approved=True)
    assert set(result[result.four_class_fit_permitted].budget) == {5}
    assert not budget_rows(
        settings, checks, chosen, set(), ceiling=10, approved=True
    ).four_class_fit_permitted.any()
    with pytest.raises(ValueError, match="budget-year-class-seed"):
        budget_rows(settings, checks.iloc[1:], chosen, pairs, ceiling=10, approved=True)
    with pytest.raises(ValueError, match="prefix changed"):
        budget_rows(settings, checks, chosen.assign(x=0), pairs, ceiling=10, approved=True)


def test_model_gate_refuses_before_touching_feature_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "bengaluru_gis.recovery.validation.verify",
        lambda *a: {"details": {"fit_permitted_budgets": []}},
    )
    with pytest.raises(ValueError, match="no approved, matched"):
        execute_models(
            load_settings(tmp_path), None, None, None, budget=50, seed=11, tile="fixture"
        )


def test_readiness_with_no_human_inputs_does_not_collide_with_software_pass(tmp_path, monkeypatch):
    settings = load_settings(tmp_path)
    files = {
        k: tmp_path / k
        for k in (
            "integrity",
            "seam",
            "discovery",
            "plan",
            "consensus",
            "budgets",
            "reference",
            "software",
        )
    }
    for name, path in files.items():
        write_json(path, {"file": name, "state": "ENGINEERING_SYNTHETIC"})

    def manifest(inputs, details, stage=""):
        return {
            "inputs": [{"sha256": sha256_file(files[key])} for key in inputs],
            "details": details,
            "stage": stage,
            "status": "PASSED",
        }

    reports = {
        "integrity": manifest(["seam"], {"tile_count": 90}),
        "seam": manifest([], {"disposition": "CONFIRMED_SOURCE_GRAPH_SEMANTICS_DIFFERENCE"}),
        "discovery": manifest([], {}),
        "plan": manifest(["seam", "discovery"], {"train_rows": 5000}),
        "consensus": manifest(
            ["plan", "discovery"], {"unapproved_consensus": 0}, "phase2a.review_consensus"
        ),
        "budgets": manifest(
            [],
            {
                "fit_permitted_budgets": [],
                "phase2b_approved_preparation": False,
                "actual_class4_approved_sites": {"2019": 0, "2024": 0},
                "first_budget_seed_support": {"2019": 0, "2024": 0},
                "complete_paired_features": False,
            },
        ),
        "reference": manifest(
            ["plan"],
            {
                "frozen_manifest": None,
                "primary_sites": {"calibration": 40, "final": 120},
                "ranked_reserves": 320,
                "submitted_rows": {"R1": 0, "R2": 0},
                "unresolved": 0,
            },
        ),
        "software": manifest([], {"checks": [{"exit": 0}]}, "phase2b.software"),
    }
    monkeypatch.setattr(gate, "verify", lambda settings, path, stage: reports[path.name])
    monkeypatch.setattr(gate, "verify_manifest", lambda settings, path: reports[path.name])
    monkeypatch.setattr(gate, "artifact_dir", lambda *args: tmp_path)
    monkeypatch.setattr(
        gate, "current_review_state", lambda settings: {"local_submitted_site_records": 0}
    )
    _, out = gate.readiness(settings, **files)
    assert out["software"]["tests_passed"]
    assert out["phase3"] == "BLOCKED"
    assert out["training_labels"]["state"] == "PENDING_HUMAN_APPROVAL"
    assert out["models"]["genuine_rf"] == 0
    assert out["independent_evaluation"]["state"] == "PENDING_HUMAN_REVIEW"
