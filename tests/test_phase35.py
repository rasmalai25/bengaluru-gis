"""Regression coverage for independently reproduced Phase 3 evidence and corrections."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from affine import Affine
from rasterio.io import MemoryFile

from bengaluru_gis.phase3.design import label_arrays
from bengaluru_gis.phase3.metrics import worldcover_comparison
from bengaluru_gis.phase4.integrity import PHASE35
from bengaluru_gis.phase35 import labels, maps, metrics, report
from bengaluru_gis.phase35.common import AUDIT_STAGE, KEY, READINESS_STAGE
from bengaluru_gis.provenance import sha256_file


def _predictions():
    identities = [
        dict(zip(KEY, ("temporal", 2024, 50, 11, f, "rf"), strict=True))
        for f in ("alphaearth", "sentinel")
    ]
    frame = pd.DataFrame(
        {
            "year": [2024] * 4,
            "pixel_id": ["p0_0", "p1_0", "p2_0", "p3_0"],
            "label": [1, 2, 3, 4],
            "block_id": ["a", "a", "b", "b"],
        }
    )
    rows = pd.concat(
        [
            frame.assign(**r, predicted=frame.label, max_score=0.8, label_source="AUTO_PROXY_TEST")
            for r in identities
        ],
        ignore_index=True,
    )
    return rows, frame, pd.DataFrame(identities)


def test_full_factorial_design():
    cfg = {"primary": "temporal", "alternatives": ["a", "b", "c", "d", "e"]}
    exp = {"budgets": [50, 100, 200, 300, 500], "seeds": list(range(10))}
    grid = metrics.expect_grid(cfg, [2019, 2024], exp)
    assert len(grid) == 3600
    assert ("d", 2024, 500, 9, "sentinel", "knn") in grid


def test_matched_final_membership():
    p, t, i = _predictions()
    metrics.prediction_membership(p, t, i)


@pytest.mark.parametrize("kind", ["duplicate", "one_family", "changed_target", "missing_row"])
def test_prediction_incompleteness_is_fatal(kind):
    p, t, i = _predictions()
    if kind == "duplicate":
        p = pd.concat([p, p.iloc[:1]], ignore_index=True)
    if kind == "one_family":
        p = p[p.family.ne("sentinel")]
    if kind == "changed_target":
        p.loc[p.pixel_id.eq("p0_0"), "label"] = 2
    if kind == "missing_row":
        p = p.iloc[:-1]
    with pytest.raises(ValueError):
        metrics.prediction_membership(p, t, i)


def test_confusion_metrics_support_and_aggregation():
    a = np.array([1, 1, 2, 2, 3, 4])
    b = np.array([1, 2, 2, 2, 1, 4])
    count = metrics.confusion(a, b)
    assert count.tolist() == [[1, 1, 0, 0], [0, 2, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]]
    s = metrics.score(count)
    assert s["support"].tolist() == [2, 2, 1, 1]
    assert s["macro_f1"] == pytest.approx((0.5 + 0.8 + 0 + 1) / 4)
    assert s["balanced_accuracy"] == pytest.approx((0.5 + 1 + 0 + 1) / 4)
    assert s["overall_proxy_agreement"] == pytest.approx(4 / 6)
    assert np.isnan(s["precision"][2])


def test_unrecognized_target_is_rejected():
    with pytest.raises(ValueError, match="Invalid class"):
        metrics.confusion([1, 5], [1, 2])


def test_pooled_mean_median_are_distinct():
    x = np.diag([8, 2, 2, 2])
    y = np.array([[1, 0, 0, 0], [7, 1, 0, 0], [0, 0, 2, 0], [0, 0, 0, 2]])
    seed = np.array([float(metrics.score(k)["macro_f1"]) for k in (x, y, y)])
    pooled = metrics.score(x + y + y)["macro_f1"]
    assert seed.mean() != seed[1]
    assert pooled != seed.mean()


def test_bootstrap_pairs_blocks_replicates_and_seeds():
    a = np.broadcast_to(np.eye(4, dtype=int) * 7, (4, 3, 4, 4))
    out = metrics.bootstrap(a, a, 100, 11)
    for item in out:
        assert item["usable_draws"] == 100
        assert item["ci_2_5"] == item["ci_97_5"] == 0
        assert item["seeds"] == 4 and item["blocks"] == 3


def test_bootstrap_absent_class_replicates_and_exact_percentile():
    a = np.array([[np.diag([3, 3, 0, 0]), np.diag([0, 0, 3, 3])]])
    b = a.copy()
    b[0, 0, 0, 0] = 1
    b[0, 0, 0, 1] = 2
    result = metrics.bootstrap(a, b, 111, 3703)[1]
    assert 0 < result["usable_draws"] < 111
    assert result["ci_2_5"] == pytest.approx(result["alpha_minus_sentinel_mean"])
    assert result["ci_97_5"] == pytest.approx(result["alpha_minus_sentinel_mean"])
    b[0, 1, 0, 0] = 3
    with pytest.raises(ValueError, match="Unpaired"):
        metrics.bootstrap(a, b, 111, 3703)


def _bare_inputs():
    rule = {
        "annual": 0.34,
        "margin": 0.06,
        "daily_fraction": 0.50,
        "quarter_threshold": 0.31,
        "quarters_hits": 2,
        "daily_peak": 0.44,
        "homogeneous": True,
    }
    cfg = {
        "minimum_bare_days": 6,
        "minimum_bare_quarters": 3,
        "bare_rules": dict.fromkeys(("temporal", "conservative", "exploratory"), rule),
    }
    q = {
        k: np.array(vals)
        for k, vals in {
            "eligible": [1, 1, 1],
            "common_features": [1, 1, 1],
            "dw_candidate": [4, 4, 2],
            "dw_winner": [4, 4, 2],
            "dw_days": [6, 8, 6],
            "dw_quarters": [3, 4, 3],
            "dw_margin": [0.06, 0.10, 0.09],
            "dw_homogeneous": [1, 1, 1],
            "NDVI": [0.15, 0.14, 0.15],
            "MNDWI": [-0.16, -0.16, -0.12],
            "B11": [0.3, 0.3, 0.3],
            "B4": [0.2, 0.2, 0.2],
            "B8": [0.1, 0.1, 0.1],
            "B2": [0.08, 0.08, 0.08],
            "B3": [0.1, 0.1, 0.1],
        }.items()
    }
    e = {
        "annual_bare": np.array([0.34, 0.33, 0.40]),
        "bare_daily_peak": np.array([0.44, 0.50, 0.56]),
        "bare_days": np.array([3, 6, 4]),
        **{f"bare_q{k}": np.array([0.31, 0.40, 0.42]) for k in range(1, 5)},
    }
    return q, e, cfg, rule


def test_class4_cutoffs_and_archived_fallback_regression():
    q, e, cfg, r = _bare_inputs()
    checks = labels.bare_checks(q, e, cfg, r)
    assert np.logical_and.reduce(list(checks.values())).tolist() == [True, False, False]
    new = label_arrays(q, e, cfg)
    assert new["frozen_dw"].tolist() == [4, 4, 2]
    assert new["temporal"].tolist() == [4, 0, 2]
    assert new["spectral_corroborated"].tolist() == [4, 0, 2]
    independent, _, _ = labels._arrays(cfg, q, e)
    assert np.array_equal(independent["temporal"], new["temporal"])


def test_derived_spectral_recipe_requires_spectral_gate_even_for_frozen_bare():
    q, e, cfg, _ = _bare_inputs()
    q["NDVI"][0] = 0.50
    new = label_arrays(q, e, cfg)
    assert new["temporal"][0] == 4 and new["spectral_corroborated"][0] == 0


def test_split_reference_and_seam_exclusions(tmp_path):
    p = tmp_path / "reference_frame_PRIVATE.csv"
    p.write_text("x,y\n5,15\n", encoding="utf-8")
    study = SimpleNamespace(baseline_dir=tmp_path, settings=SimpleNamespace(years=(2019, 2024)))
    out = labels._exclusions(study, pd.DataFrame({"year": [2024], "x": [15], "y": [15]}))
    assert out[2019] == {(5, 15)} and out[2024] == {(5, 15), (15, 15)}


def test_worldcover_context_taxonomy_and_years():
    assert labels.context_year(2019) == 2020 and labels.context_year(2024) == 2021
    assert labels.worldcover_group(60) == 4
    assert labels.worldcover_group(90) == 0
    assert labels.context_status(90) == "UNMAPPED_CLASS"
    assert labels.context_status(-9999) == "NO_DATA"
    assert worldcover_comparison(90, 4) == (0, "UNMAPPED_CLASS", None)
    assert worldcover_comparison(-9999, 4) == (0, "NO_DATA", None)
    assert worldcover_comparison(60, 4) == (4, "COMPARABLE", True)
    assert worldcover_comparison(40, 4) == (2, "COMPARABLE", False)


def test_unique_active_defect_register_and_phase4_impact():
    old = [
        {"id": "P3-D01", "reproduction": "collision"},
        {"id": "P3-D02", "reproduction": "seam"},
        {"id": "P3-L01", "finding": "source dependence"},
        {"id": "P3-L02", "finding": "selective support"},
        {"id": "P3-L03", "classification": "UNRESOLVED"},
    ]
    result = report.impacts(old)
    assert result.id.is_unique
    assert {"P3-MASK01", "P3-REF01", "P3-WC01", "P35-LABEL01"} <= set(result.id)
    assert not result.invalidate_numeric_phase4.any()
    with pytest.raises(ValueError):
        report.impacts([*old, old[-1]])


def test_model_and_phase4_parent_fingerprints(tmp_path):
    path = tmp_path / "source.tif"
    path.write_bytes(b"expected pixels")
    settings = SimpleNamespace(root=tmp_path)
    child = {"inputs": [{"path": path.name, "sha256": sha256_file(path)}]}
    maps.register(child, path, settings)
    path.write_bytes(b"replacement pixels")
    with pytest.raises(ValueError, match="parent lineage"):
        maps.register(child, path, settings)


def test_raster_alignment_and_nodata():
    affine = Affine(10, 0, 770000, 0, -10, 1430000)
    with (
        MemoryFile() as f,
        f.open(
            driver="GTiff",
            width=4,
            height=3,
            count=1,
            dtype="uint8",
            nodata=0,
            crs="EPSG:32643",
            transform=affine,
        ) as r,
    ):
        assert maps.grid(r, affine, (3, 4), 0, "uint8")
        assert not maps.grid(r, affine, (3, 4), 255, "uint8")
        assert not maps.grid(r, Affine(10, 0, 770010, 0, -10, 1430000), (3, 4), 0, "uint8")


def test_common_scope_rejects_one_family_missing_and_preserves_gain_loss():
    x = [np.array(a) for a in ([2, 1, 4, 0], [3, 1, 1, 2], [1, 4, 1, 1], [1, 4, 3, 1])]
    mask, events = maps.events(*x)
    assert mask.tolist() == [True, True, True, False]
    assert events["alphaearth_gain"].tolist() == [True, False, True, False]
    assert events["sentinel_loss"].tolist() == [False, True, True, False]


@pytest.mark.parametrize(
    ("material", "limitation", "expected"),
    [
        (False, False, "GO_PHASE_5"),
        (False, True, "CONDITIONAL_GO_PHASE_5"),
        (True, True, "NO_GO_PHASE_5"),
    ],
)
def test_final_readiness(material, limitation, expected):
    assert report.readiness(material, limitation) == expected


def test_only_terminal_audit_registers_as_phase4_handoff():
    assert PHASE35.search(READINESS_STAGE)
    assert all(
        not PHASE35.search(f"{AUDIT_STAGE}.{stage}")
        for stage in ("metrics", "labels", "imagery", "maps")
    )
