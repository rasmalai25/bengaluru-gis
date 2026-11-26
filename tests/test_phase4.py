"""Independent bounded examples and edge cases for exploratory change analysis."""

from itertools import product
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from rasterio.io import MemoryFile

from bengaluru_gis.phase4 import core, historical, robustness, spatial, variants, verification
from bengaluru_gis.phase4.integrity import audit_state, same_grid
from bengaluru_gis.provenance import sha256_file, write_json


@pytest.mark.parametrize(
    ("old", "new", "use"),
    [
        ([1, 2, 3, 4], [1, 2, 3, 4], [True] * 4),
        ([1, 2, 3, 4], [4, 3, 2, 1], [True] * 4),
        ([0, 1, 0, 4], [2, 0, 3, 2], [False, False, False, True]),
        ([0, 0], [0, 0], [False, False]),
        ([1, 1, 4, 2, 2, 2], [1, 4, 1, 1, 4, 4], [True] * 6),
    ],
)
def test_integer_matrix_and_area(old, new, use):
    expected = np.array(verification.reference_counts(old, new, use))
    actual = core.histogram(core.encode(np.array(old), np.array(new), np.array(use)))
    assert np.array_equal(expected, actual)
    transitions, areas, built, _ = core.frame_records({("alphaearth", "common"): actual})
    assert actual.sum() == sum(use)
    assert np.array_equal(areas.pixels_2019, expected.sum(axis=1))
    assert np.array_equal(areas.pixels_2024, expected.sum(axis=0))
    assert np.allclose(transitions.km2, expected.ravel() * 0.0001)
    assert areas.net_pixels.sum() == 0
    assert built.net_pixels[0] == built.gain_pixels[0] - built.loss_pixels[0]
    assert built.gross_turnover_pixels[0] == built.gain_pixels[0] + built.loss_pixels[0]


def test_every_rule_versus_scalar_reference():
    states = list(product(range(5), repeat=4))
    values = np.array(states, dtype="uint8").T.reshape(4, 25, 25)
    inside = np.ones((25, 25), bool)
    actual = core.layers(values, inside)
    for key, array in actual.items():
        expected = [verification.reference_pixel(*map(int, entry), True)[key] for entry in states]
        assert array.ravel().tolist() == expected
    assert set(np.unique(actual["transition_agreement"])) == set(range(7))


def test_masks_nodata_outside_bbmp():
    out = core.layers(np.zeros((4, 1, 2), np.uint8), np.array([[False, True]]))
    assert out["mask_A"].tolist() == [[255, 0]]
    assert out["mask_B"].tolist() == [[255, 0]]
    assert out["mask_C"].tolist() == [[255, 0]]
    assert out["invalid_footprint"].tolist() == [[255, 15]]
    assert out["alphaearth_gain"].tolist() == [[255, 255]]
    assert out["sentinel_transition"].tolist() == [[0, 0]]


def test_overlap_empty_and_nonempty():
    assert core.overlap({1: 80, 2: 0, 3: 0, 4: 0})["dice"] is None
    assert core.overlap({1: 80, 2: 0, 3: 0, 4: 0})["iou"] is None
    r = core.overlap({1: 80, 2: 7, 3: 3, 4: 4})
    assert r["union"] == 14 and r["intersection"] == 7
    assert r["iou"] == 0.5 and r["dice"] == pytest.approx(2 / 3)


def test_direction_assignment_clockwise():
    x = np.array([0, 1, 1, 1, 0, -1, -1, -1])
    y = np.array([1, 1, 0, -1, -1, -1, 0, 1])
    assert spatial.sector(x, y, 0, 0).tolist() == list(range(8))


def test_grids_with_partial_coverage():
    indices = spatial.labels_for_cells(Affine(10, 0, 490, 0, -10, 510), (2, 2), 500)
    boundary = np.array([[True, False], [True, True]])
    values = np.array([[True, True], [False, True]])
    cells, totals = spatial.aggregate_cells(indices, boundary, {"valid": values})
    assert cells.tolist() == [[0, 0], [0, 1], [1, 0]]
    assert totals["bbmp_centers"].tolist() == [1, 1, 1]
    assert totals["valid"].tolist() == [0, 1, 1]


def test_exclusive_score_cutpoints_and_narrow_water_edge():
    assert core.score_stratum(
        np.array([0.25, 0.499, 0.50, 0.699, 0.70, 1.0]), [0.50, 0.70]
    ).tolist() == [0, 0, 1, 1, 2, 2]
    assert spatial.edge(np.array([[0, 3, 2, 2]]), 3).tolist() == [[False, True, True, False]]
    assert spatial.mixed_vegetation(np.array([[0, 3, 2, 0]])).tolist() == [
        [False, True, True, False]
    ]


def test_disconnected_components_and_mmu_categories():
    mask = np.array([[1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0]], bool)
    label, counts = robustness.components(mask)
    assert counts.tolist() == [0, 4, 1, 1]
    assert label[0, 2] != label[1, 3]
    assert robustness.patch_bins(counts, [4, 9, 25]) == [
        (1, 4, 2, 2),
        (4, 9, 1, 4),
        (9, 25, 0, 0),
        (25, None, 0, 0),
    ]


def test_historical_cloud_context():
    values = np.full((5, 1, 4), 0.6, dtype=np.float64)
    values[3] = [[4, 9, 5, 6]]
    values[4] = [[0.6, 0.8, 0.599, 0.8]]
    values[0, 0, 3] = -9999
    observed, clear = historical.evaluate_context(values)
    assert observed.tolist() == [[True, True, True, False]]
    assert clear.tolist() == [[True, False, False, False]]


def test_baseline_bare_sensitivity_partition():
    rows = variants.agreement_rows(
        "sentinel",
        "temporal",
        23,
        np.array([11, 21, 41, 12]),
        np.array([11, 22, 41, 14]),
        ("p", "q"),
    )
    assert [(r["sites"], r["exact_transition_differences"]) for r in rows] == [
        (4, 2),
        (2, 1),
        (2, 1),
    ]
    assert rows[0]["baseline_net"] == 1 and rows[0]["variant_net"] == 0


def test_phase35_completion_and_explicit_blockers():
    assert audit_state([]) == "PENDING"
    assert audit_state([{"status": "PASSED"}]) == "PENDING"
    report = {
        "status": "PASSED",
        "details": {"phase4_impacts_resolved": True},
        "inputs": [],
        "outputs": [],
    }
    assert audit_state([report]) == "PASSED"
    assert audit_state([report, {"status": "BLOCKED"}]) == "BLOCKED"
    assert (
        audit_state([{"status": "PENDING", "details": {"material_unresolved_defect": "grid"}}])
        == "BLOCKED"
    )


def test_raster_grid_no_quiet_shift():
    with (
        MemoryFile() as memory,
        memory.open(
            driver="GTiff",
            width=2,
            height=2,
            count=1,
            dtype="uint8",
            crs="EPSG:32643",
            transform=Affine(10, 0, 500000, 0, -10, 1400000),
            nodata=0,
        ) as ds,
    ):
        same_grid(ds, ds.transform, (2, 2), 0, "uint8")
        with pytest.raises(ValueError):
            same_grid(ds, Affine(10, 0, 500010, 0, -10, 1400000), (2, 2), 0, "uint8")


def test_journal_is_deterministic_and_recovers_corrupt_checkpoint(tmp_path):
    values = np.ones((4, 2, 2), np.uint8)
    inside = np.ones((2, 2), bool)
    initial = core._chunk(tmp_path, "test", values, inside)
    rerun = core._chunk(tmp_path, "test", values, inside)
    assert np.array_equal(initial["transition_agreement"], rerun["transition_agreement"])
    (tmp_path / "test.npz").write_bytes(b"interrupted")
    restored = core._chunk(tmp_path, "test", values, inside)
    assert np.array_equal(initial["mask_C"], restored["mask_C"])


def test_source_hash_invalidates_downstream(tmp_path):
    settings = SimpleNamespace(root=tmp_path, local=lambda p: tmp_path / p)
    source = tmp_path / "source.tif"
    source.write_bytes(b"v1")
    stages = {}
    artifact = {"path": "source.tif", "bytes": 2, "sha256": sha256_file(source)}
    for stage in (
        "integrity",
        "change",
        "spatial",
        "robustness",
        "variants",
        "historical",
        "verification",
        "figures",
    ):
        path = tmp_path / (stage + ".json")
        write_json(
            path,
            {
                "stage": "phase4." + stage,
                "status": "PASSED",
                "inputs": [artifact] if stage == "integrity" else [],
                "outputs": [],
                "details": {"PHASE3_5_STATUS": "PENDING"},
            },
        )
        stages[stage] = path.name
    dep = tmp_path / "dependency.json"
    write_json(
        dep,
        {
            "stage": "phase4.dependency",
            "status": "PASSED",
            "details": {"PHASE3_5_STATUS": "PENDING", "stages": stages},
            "inputs": [],
            "outputs": [],
        },
    )
    assert verification.validate_dependencies(settings, dep) == dep
    source.write_bytes(b"v2")
    with pytest.raises(ValueError, match="results are stale"):
        verification.validate_dependencies(settings, dep)
    stale = list((tmp_path / "outputs" / "provenance").glob("phase4_invalidation_*.json"))
    assert len(stale) == 1
    assert b'"INVALIDATED"' in stale[0].read_bytes()
    assert b'"figures"' in stale[0].read_bytes()
    assert dep.is_file()
