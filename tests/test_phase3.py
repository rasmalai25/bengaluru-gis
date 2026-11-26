"""Numerical and provenance regression fixtures. None are research observations."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import rasterio
from scipy.spatial import cKDTree

from bengaluru_gis.acquisition.grid import Grid, Tile
from bengaluru_gis.classification.models import FAMILIES, fit_model, save_model
from bengaluru_gis.datasets import DW_PROBABILITIES
from bengaluru_gis.phase3.common import MAP_LABEL
from bengaluru_gis.phase3.design import design, improve_pack, label_arrays
from bengaluru_gis.phase3.experiment import nested_training
from bengaluru_gis.phase3.mapping import verify_product
from bengaluru_gis.phase3.matching import KEYS, _cached, valid_matrix
from bengaluru_gis.phase3.metrics import confusion, paired_bootstrap, rates
from bengaluru_gis.phase3.remote import aggregate
from bengaluru_gis.phase3.reporting import decision
from bengaluru_gis.provenance import sha256_file
from bengaluru_gis.sampling.inputs import read_json


def test_model_provenance_retains_distinct_input_manifests_with_same_basename(tmp_path):
    first = tmp_path / "samples" / "manifest.json"
    second = tmp_path / "features" / "manifest.json"
    for path, contents in [(first, "train fixture"), (second, "paired feature fixture")]:
        path.parent.mkdir()
        path.write_text(contents, encoding="utf-8")
    _, record = save_model(
        tmp_path / "model", {"fixture": True}, {"kind": "synthetic"}, [first, second]
    )
    assert set(read_json(record)["training_inputs"].values()) == {
        sha256_file(first),
        sha256_file(second),
    }


def test_native_mosaics_normalize_and_equal_weight_quarters():
    distribution = np.zeros((4, 9, 1, 2))
    bare = DW_PROBABILITIES.index("bare")
    water = DW_PROBABILITIES.index("water")
    distribution[:, bare, :, :] = np.array([0.20, 0.30, 0.40, 0.90])[:, None, None]
    distribution[:, water, :, :] = 1 - distribution[:, bare, :, :]
    distribution[3, :, :, 1] = -9999
    annual, quarters, support, wins = aggregate(distribution, [0, 0, 0, 3])
    assert annual[bare, 0].tolist() == pytest.approx([0.60, 0.30])
    assert quarters[3, bare, 0].tolist() == pytest.approx([0.90, -9999])
    assert support.tolist() == [[4, 3]] and wins.tolist() == [[1, 0]]
    bad = distribution.copy()
    bad[0, water, 0, 0] += 0.05
    with pytest.raises(ValueError, match="not normalized"):
        aggregate(bad, [0, 0, 0, 3])


def test_pseudo_label_recipe_abstains_from_insufficient_time_or_features():
    from pathlib import Path

    cfg = read_json(Path("configs/phase3_auto_proxy_v1.json"))

    def row(*values):
        return np.asarray(values)[None, :]

    q = {
        "eligible": row(0, 0, 0, 1),
        "common_features": row(1, 1, 0, 1),
        "dw_candidate": row(0, 0, 0, 2),
        "dw_winner": row(4, 4, 4, 2),
        "dw_days": row(10, 10, 10, 20),
        "dw_quarters": row(4, 4, 4, 4),
        "dw_margin": row(0.11, 0.11, 0.11, 0.40),
        "dw_homogeneous": row(1, 1, 1, 1),
        "NDVI": row(0.2, 0.2, 0.2, 0.65),
        "MNDWI": row(-0.10, -0.10, -0.10, -0.20),
        "B11": row(0.3, 0.3, 0.3, 0.3),
        "B8": row(0.2, 0.2, 0.2, 0.2),
        "B2": row(0.1, 0.1, 0.1, 0.1),
        "B3": row(0.2, 0.2, 0.2, 0.2),
        "B4": row(0.2, 0.2, 0.2, 0.2),
    }
    evidence = {
        "bare_days": row(8, 3, 8, 0),
        "bare_daily_peak": row(0.55, 0.55, 0.55, 0.02),
        "annual_bare": row(0.43, 0.43, 0.43, 0.01),
        **{f"bare_q{k}": row(0.44, 0.44, 0.44, 0.01) for k in range(1, 5)},
    }
    out = label_arrays(q, evidence, cfg)
    assert out["frozen_dw"].tolist() == [[0, 0, 0, 2]]
    assert out["temporal"].tolist() == [[4, 0, 0, 2]]
    assert out["spectral_corroborated"].tolist() == [[4, 0, 0, 2]]
    assert np.array_equal(
        out["temporal"],
        label_arrays(q, evidence | {"wc2021": row(50, 60, 60, 60)}, cfg)["temporal"],
    )


def test_water_ordering_packs_unique_cells_deterministically():
    pools = {
        "left": np.array([(x, y) for x in range(0, 12) for y in range(4)]),
        "right": np.array([(x, y) for x in range(12, 22) for y in range(4)]),
    }
    a = improve_pack(pools, 11)
    b = improve_pack(pools, 11)
    assert all(np.array_equal(a[k], b[k]) for k in pools)
    pts = np.concatenate(list(a.values()))
    assert len(pts) > 1 and cKDTree(pts).query(pts, k=2)[0][:, 1].min() >= 5
    assert len(set(map(tuple, pts))) == len(pts)


def _training_fixture():
    labels = np.repeat(np.arange(1, 5), 6)
    rng = np.random.default_rng(703)
    values = np.eye(4)[labels - 1] @ rng.random((4, 77))
    columns = list(FAMILIES["alphaearth"] + FAMILIES["sentinel"])
    points = pd.DataFrame(
        {
            "year": 2019,
            "pixel_id": [f"p{i}" for i in range(len(labels))],
            "x": np.arange(len(labels)) * 100 + 5,
            "y": 5,
            "label": labels,
            "rank": np.tile(np.arange(1, 7), 4),
            "method": "temporal",
            "seed": 11,
            "split": "train",
            "label_source": "AUTO_PROXY_TRAIN",
        }
    )
    matched = points[KEYS].join(pd.DataFrame(values, columns=columns))
    return points, matched


@pytest.mark.parametrize("method", ["rf", "linear", "knn"])
def test_automated_fitting_keeps_labels_and_blocks_final_targets(method):
    points, matched = _training_fixture()
    spec = {"year": 2019, "method": "temporal", "seed": 11, "budget": 6}
    table = nested_training(points, matched, spec)
    assert list(table.pixel_id) == list(points.pixel_id)
    a, meta = fit_model(
        table, "sentinel", method, 11, expected_budget=6, automatic_protocol="1" * 64
    )
    b, _ = fit_model(table, "sentinel", method, 11, expected_budget=6, automatic_protocol="1" * 64)
    sample = table[list(FAMILIES["sentinel"])].to_numpy(dtype=float)
    assert np.array_equal(a.predict(sample), b.predict(sample)) and tuple(a.classes_) == (
        1,
        2,
        3,
        4,
    )
    assert meta["automatic_protocol_sha256"] == "1" * 64
    with pytest.raises(ValueError, match="training-only"):
        fit_model(
            table.assign(label_source="AUTO_PROXY_TEST"),
            "sentinel",
            method,
            11,
            expected_budget=6,
            automatic_protocol="1" * 64,
        )
    with pytest.raises(ValueError, match="partition"):
        nested_training(points.assign(split="final"), matched, spec)
    with pytest.raises(ValueError, match="omit"):
        nested_training(points, matched.iloc[:-1], spec)


def test_missing_class_is_reported_and_paired_bootstrap_uses_blocks():
    missing = rates(confusion([1, 1, 2], [1, 2, 2]))
    assert missing["support"].tolist() == [2, 1, 0, 0] and np.isnan(missing["recall"][3])
    good = np.broadcast_to(np.eye(4, dtype="int64"), (2, 4, 4, 4))
    worse = np.broadcast_to(np.roll(np.eye(4, dtype="int64"), 1, axis=1), (2, 4, 4, 4))
    stats = paired_bootstrap(good, worse, 50, 3703)
    assert all(
        r["alpha_minus_sentinel_mean"] == 1 and r["ci_2_5"] == 1 and r["blocks"] == 4 for r in stats
    )
    with pytest.raises(ValueError, match="blocks"):
        paired_bootstrap(good[:, :1], worse[:, :1], 50, 3703)


def test_final_design_fails_before_loading_any_labels_without_unlock():
    with pytest.raises(ValueError, match="locked"):
        design(None, None, "final")


def test_matched_batch_cache_checks_hash_and_can_resume(tmp_path, monkeypatch):
    from bengaluru_gis.phase3 import matching

    points = pd.DataFrame({"year": [2019], "pixel_id": ["fixture"], "x": [5.0], "y": [5.0]})
    data = points.join(pd.DataFrame(np.eye(1, 64), columns=matching.ALPHA))
    attempts = []

    def sample(*args):
        attempts.append(True)
        return data, 0.0

    monkeypatch.setattr(matching, "_sample", sample)
    args = (None, None, SimpleNamespace(), None, tmp_path, points, "test_fixture_sha")
    result, _ = _cached(*args)
    assert _cached(*args)[0] == result and len(attempts) == 1
    result.write_bytes(b"invalid fixture")
    assert _cached(*args)[0] == result and len(attempts) == 2
    with pytest.raises(ValueError, match="unit-vector"):
        valid_matrix(np.full((1, 64), 0.5), norm=True)


def test_map_requires_model_identity_and_exact_frozen_valid_mask(tmp_path):
    grid = Grid("EPSG:32643", 10, 0, 0)
    tile = Tile(0, 0, 20)
    valid = np.array([[True, True], [False, True]])
    phase = SimpleNamespace(
        tiles={tile.id: tile},
        read=lambda *args: {"alpha_valid": valid},
    )
    study = SimpleNamespace(grid=grid, phase1=phase)
    settings = SimpleNamespace(local=lambda name: tmp_path / name)
    info = {"year": 2019, "family": "alphaearth", "model_id": "synthetic"}
    data = {
        "class": (np.where(valid, 1, 0).astype("uint8"), 0),
        "confidence": (np.where(valid, 0.7, -9999).astype("float32"), -9999),
    }
    outputs = []
    for suffix, (value, nodata) in data.items():
        file = tmp_path / f"{tile.id}_{suffix}.tif"
        with rasterio.open(
            file,
            "w",
            driver="GTiff",
            count=1,
            width=2,
            height=2,
            dtype=value.dtype,
            nodata=nodata,
            crs=grid.crs,
            transform=tile.transform(grid),
        ) as src:
            src.write(value, 1)
            src.update_tags(model_id=info["model_id"], validation_status=MAP_LABEL)
        outputs.append({"path": file.name})
    report = {"outputs": outputs, "details": {"predicted_pixels": 3}}
    assert verify_product(settings, study, report, info, [tile.id]) == 3
    with rasterio.open(tmp_path / outputs[0]["path"], "r+") as src:
        src.write(np.ones((2, 2), dtype="uint8"), 1)
    with pytest.raises(ValueError, match="support"):
        verify_product(settings, study, report, info, [tile.id])
    assert decision(True, True) == "CONDITIONAL_GO_PHASE_4"
    assert decision(True, False) == "NO_GO_PHASE_4"
