"""Tests use engineering fixtures only."""

import sqlite3
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy.spatial import cKDTree

from bengaluru_gis.acquisition.grid import Grid
from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import sha256_file, write_json
from bengaluru_gis.recovery import promotion
from bengaluru_gis.recovery.discovery import STRATEGY, evidence_flags, order_pool
from bengaluru_gis.recovery.evidence import ANNUAL, BANDS, NODATA
from bengaluru_gis.recovery.records import PUBLIC, Ledger, RolePacket, sanitize
from bengaluru_gis.recovery.water import diagnose, sparse_pack
from bengaluru_gis.sampling.budgets import nested


def test_retrieval_nonwinning_bare_ancillary_invalid_and_impervious_risk():
    d = {
        k: np.full(5, v, dtype=float)
        for k, v in {
            "B2": 0.065,
            "B3": 0.09,
            "B4": 0.15,
            "B5": 0.14,
            "B8": 0.17,
            "B8A": 0.18,
            "B11": 0.26,
            "NDVI": 0.15,
            "MNDWI": -0.38,
            "NDBI": 0.21,
            "dw_margin": 0.09,
            "s2_clear_days": 8,
            "dw_quarters": 4,
            "common_features": 1,
        }.items()
    }
    e = {k: np.zeros(5) for k in BANDS}
    for k, v in zip(ANNUAL, (0.03, 0.2, 0.07, 0.1, 0.05, 0.05, 0.29, 0.21, 0), strict=True):
        e[k][:] = v
    e["bare_daily_peak"][0] = 0.7
    e["wc2021"][1] = 60
    e["annual_bare"][2] = NODATA
    d["common_features"][3] = 0
    d["MNDWI"][4] = 0.5
    reasons, winner, _, derivatives, risks = evidence_flags(d, e)
    assert winner[0] != 4
    assert reasons[4][0] & 4 and reasons[4][0] & 64
    assert reasons[4][1] & 128
    assert not reasons[4][2:4].any() and not reasons[4][4] & 64
    assert derivatives["bsi"][0] > 0.05
    e["wc2020"][0] = 50
    d["B4"][0] = 0.29
    assert evidence_flags(d, e)[4]["bright_impervious_risk"][0]
    assert not risks["bright_impervious_risk"][0]


def test_order_interleaves_sources_and_keeps_stable_ids():
    xy = np.array([[8, 0], [4, 0], [2, 0], [6, 0], [0, 0]])
    mask, score = np.array([1, 64, 1, 64, 128]), np.array([1, 1, 1, 0.5, 0.1])
    expected = [(2, 0), (4, 0), (0, 0), (8, 0), (6, 0)]
    assert list(map(tuple, order_pool(xy, mask, score, 4))) == expected
    assert list(map(tuple, order_pool(xy[::-1], mask[::-1], score[::-1], 4))) == expected


def test_water_capacity_packing_spacing_and_nesting():
    pools = {str(i): np.array([(i * 100 + x, 0) for x in range(21)]) for i in range(6)}
    packed = sparse_pack(pools, 5, 11)
    again = sparse_pack(pools, 5, 11)
    for block in pools:
        assert set(map(tuple, packed[block])) <= set(map(tuple, pools[block]))
        assert np.array_equal(packed[block], again[block])
    xy = np.concatenate(list(packed.values()))
    assert cKDTree(xy).query(xy, k=2)[0][:, 1].min() >= 5
    sample, status = nested(packed, [10, 20], 5, 11)
    assert all(check["available"] for check in status.values())
    assert sample[:10] == nested(packed, [10], 5, 11)[0]
    assert len(diagnose(pools, [10, 20], [11])) == 4
    assert not nested({"one_block": pools["0"]}, [10], 5, 11)[1][10]["available"]


def packet(settings, track, slot):
    phase = settings.root / "phase1.json"
    phase.write_text("synthetic engineering fixture", encoding="utf-8")
    path = settings.root / track / slot / "assignment.json"
    site = dict(zip(PUBLIC, (f"{track}_fixture", 2019, 5, 5, 77.6, 13, 10), strict=True))
    write_json(
        path,
        {
            "schema": 1,
            "slot": slot,
            "track": track,
            "rows": [site],
            "phase1_manifest": phase.name,
            "phase1_manifest_sha256": sha256_file(phase),
        },
    )
    return RolePacket.load(settings, path), site


def response():
    return {
        "decision": "interpretable",
        "class_code": "4",
        "mixed": "no",
        "ambiguity": "no",
        "surface_subtype": "exposed soil",
        "confidence": "medium",
        "interpretation": "SYNTHETIC ENGINEERING FIXTURE",
        "imagery_provider": "fixture only",
        "image_reference": "fixture only",
        "license_or_terms": "fixture only",
        "capture_date_start": "2019-01-02",
        "capture_date_end": "2019-01-03",
    }


@pytest.mark.parametrize(
    ("update", "error"),
    [
        ({"capture_date_end": "2024-03-01"}, "assignment year"),
        ({"capture_date_start": ""}, "actual imagery dates"),
        ({"mixed": "yes"}, "marked uncertain"),
        ({"image_reference": ""}, "provider, reference"),
        ({"surface_subtype": ""}, "bare/open subtype"),
        ({"decision": "uncertain", "class_code": "", "uncertainty_reason": ""}, "require a reason"),
    ],
)
def test_review_requires_dated_unambiguous_evidence(update, error):
    with pytest.raises(ValueError, match=error):
        sanitize(response() | update, {"year": 2019}, "training")


def test_blind_packets_and_workspace_no_leakage_append_only_resume_and_tamper(tmp_path):
    settings = load_settings(tmp_path)
    r1, site = packet(settings, "training", "R1")
    r2, _ = packet(settings, "training", "R2")
    ref, ref_site = packet(settings, "reference", "R1")
    workspace = tmp_path / "working_alice"
    alice = Ledger(r1, workspace, "alice_fixture")
    bob = Ledger(r2, tmp_path / "working_bob", "bob_fixture")
    empty = alice.export(settings)
    with pytest.raises(ValueError, match="separate workspace"):
        Ledger(r2, workspace, "alice_fixture")
    with pytest.raises(ValueError, match="separate workspace"):
        Ledger(ref, workspace, "alice_fixture")
    with pytest.raises(ValueError, match="not assigned"):
        alice.submit(ref_site["site_id"], 2019, response())
    alice.submit(site["site_id"], 2019, response())
    alice.submit(site["site_id"], 2019, response() | {"confidence": "high"})
    with alice.connection() as db, pytest.raises(sqlite3.IntegrityError, match="new review"):
        db.execute("UPDATE events SET site_id = 'different'")
    assert not bob.history() and len(alice.history()) == 2
    assert alice.latest()[site["site_id"], 2019]["confidence"] == "high"
    record = Ledger(r1, workspace, "alice_fixture").export(settings)
    assert empty != record and record == alice.export(settings)
    rows, reviewer, review_file = promotion.submission(settings, record, r1.path, "R1", "training")
    assert len(rows) == 1 and reviewer == "alice_fixture"
    with pytest.raises(ValueError, match="wrong frozen"):
        promotion.submission(settings, record, r2.path, "R2", "training")
    review_file.write_text("cannot change submission", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        alice.export(settings)
    write_json(r1.path, r1.document | {"rows": [site | {"target_class": 4}]})
    with pytest.raises(ValueError, match="Non-blinded"):
        RolePacket.load(settings, r1.path)


def test_conflict_independent_adjudication_and_consensus_is_unapproved():
    queue = pd.DataFrame([{"review_id": k, "year": 2019, "target_class": 4} for k in "abc"])
    a = pd.DataFrame([{"site_id": k, "year": 2019, **response()} for k in "ab"])
    b = a.copy()
    b.loc[1, "class_code"] = "2"
    notes = pd.DataFrame(
        [
            {
                "site_id": "b",
                "year": 2019,
                "adjudicator_id": "third",
                "adjudication": "exclude",
                "adjudication_evidence": "synthetic",
                "rationale": "synthetic",
            }
        ]
    )
    states, consensus = promotion.compare_rows(queue, a, b, notes, ("first", "second"))
    assert states.state.tolist() == [
        "HUMAN_REVIEWED",
        "ADJUDICATED_EXCLUDED",
        "PENDING_HUMAN_REVIEW",
    ]
    assert consensus.review_id.tolist() == ["a"] and set(consensus.state) == {"HUMAN_REVIEWED"}
    with pytest.raises(ValueError, match="different independent humans"):
        promotion.compare_rows(queue, a, b, notes, ("first", " FIRST "))
    notes.loc[0, "adjudicator_id"] = "first"
    with pytest.raises(ValueError, match="independent third reviewer"):
        promotion.compare_rows(queue, a, b, notes, ("first", "second"))


def test_approval_version_binding_and_gate(tmp_path):
    settings = load_settings(tmp_path)
    write_json(settings.local(promotion.BASELINE), {"config_sha256": "fixture"})
    discovery, decision = (tmp_path / name for name in ("discovery.json", "decision.json"))
    write_json(discovery, {"kind": "engineering fixture"})
    approved = {
        "status": "APPROVED",
        "strategy": STRATEGY,
        "amendment_version": promotion.VERSION,
        "baseline_sha256": promotion.BASELINE_SHA,
        "baseline_config_sha256": "fixture",
        "discovery_sha256": sha256_file(discovery),
        "sampling_policy": "frozen_nested_spacing_and_caps",
        "approved_by": "fictional test approver",
        "approved_at": "2026-01-01",
        "decision_reference": "engineering fixture",
        "reviewed_classes": [4],
    }
    write_json(decision, approved)
    assert promotion.approval_record(settings, decision, discovery) == approved
    for update in (
        {"status": "PROPOSED_ONLY"},
        {"decision_reference": ""},
        {"discovery_sha256": "stale"},
    ):
        write_json(decision, approved | update)
        with pytest.raises(ValueError, match="PENDING HUMAN APPROVAL"):
            promotion.approval_record(settings, decision, discovery)
    write_json(decision, approved | {"reviewed_classes": [1, 4]})
    with pytest.raises(ValueError, match="optionally water"):
        promotion.approval_record(settings, decision, discovery)


@pytest.fixture
def short_settings(tmp_path):
    # The default Windows pytest leaf can exceed MAX_PATH after adding run paths.
    with TemporaryDirectory(prefix="p2a", dir=tmp_path.parent) as directory:
        yield load_settings(Path(directory))


def test_approved_preparation_promotes_only_consensus_and_rebuilds_nested_prefixes(
    short_settings, monkeypatch
):
    settings = short_settings
    tmp_path = settings.root
    settings = replace(
        settings, values={**settings.values, "experiment": {"seeds": [11], "budgets": [5, 10]}}
    )
    baseline_dir = tmp_path / "engineering_fixture"
    baseline_dir.mkdir()
    study = SimpleNamespace(baseline_dir=baseline_dir, grid=Grid("EPSG:32643", 10, 0, 0))
    monkeypatch.setattr(promotion.Study, "load", lambda settings: study)
    monkeypatch.setattr(promotion, "approval_record", lambda *args: {"reviewed_classes": [4]})
    baseline, cache = (settings.local(name) for name in (promotion.BASELINE, promotion.MATCHED))
    discovery, notes, approval = (
        tmp_path / filename
        for filename in ("fixture_discovery", "fixture_notes", "fixture_approval")
    )
    for path in (cache, notes, approval, discovery):
        write_json(path, {"state": "ENGINEERING_SYNTHETIC"})
    write_json(baseline, {"details": {"mapping_seed": 11}})
    transcript = baseline_dir / "consensus_unapproved.csv"
    monkeypatch.setattr(
        promotion,
        "verify",
        lambda *args: {
            "inputs": [{"sha256": sha256_file(discovery)}],
            "outputs": [{"path": transcript.relative_to(tmp_path).as_posix()}],
        },
    )
    samples, support, consensus = [], [], []
    for year in settings.years:
        for label in (1, 2, 3):
            samples.extend(
                {
                    "year": year,
                    "seed": 11,
                    "label": label,
                    "rank": rank,
                    "split": "train",
                    "label_source": "PROXY",
                    "pixel_id": f"fixture_proxy_{label}_{rank}",
                }
                for rank in range(1, 11)
            )
            support.extend(
                {"year": year, "seed": 11, "label": label, "budget": budget, "available": True}
                for budget in (5, 10)
            )
        for index in range(10):
            x, y = index * 10, 1000
            consensus.append(
                {
                    "year": year,
                    "class_code": 4,
                    "state": "HUMAN_REVIEWED",
                    "block_id": f"fixture_block_{index % 5}",
                    "col": x,
                    "north": y,
                    "pixel_id": promotion.pixel_id(x, y),
                    "review_id": f"fixture_{year}_{index}",
                }
            )
    audited = []
    monkeypatch.setattr(
        promotion, "_audit_new_points", lambda study, rows: audited.extend(rows.review_id)
    )
    samples = pd.DataFrame(samples)
    samples.to_parquet(baseline_dir / "nested_samples.parquet")
    samples.iloc[:0].to_parquet(baseline_dir / "development_proxy.parquet")
    pd.DataFrame(support).to_csv(baseline_dir / "feasibility.csv", index=False)
    records = pd.DataFrame(consensus)
    records.assign(state="REAL_DATA_UNREVIEWED").to_csv(transcript, index=False)
    with pytest.raises(ValueError, match="Only actual verified consensus"):
        promotion.prepare_approved(settings, discovery, notes, approval)
    records.to_csv(transcript, index=False)
    manifest, details = promotion.prepare_approved(settings, discovery, notes, approval)
    assert details["mapping_budget"] == 10 and sorted(audited) == sorted(records.review_id)
    promoted = pd.read_parquet(manifest.parent / "nested_samples.parquet")
    reviewed = promoted[promoted.label_source.eq("REVIEWED_TRAIN")]
    assert set(reviewed.pixel_id) == set(records.pixel_id)
    for _, rows in reviewed.groupby("year"):
        assert rows[rows["rank"] <= 5].block_id.nunique() == 5
        assert rows.block_id.value_counts().max() == 2
    pd.testing.assert_frame_equal(pd.read_parquet(baseline_dir / "nested_samples.parquet"), samples)
