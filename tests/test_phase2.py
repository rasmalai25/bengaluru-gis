"""Synthetic Phase 2 tests. Real-data audits have separate run manifests."""

import numpy as np
import pandas as pd
import pytest
import rasterio
from pyproj import Transformer
from shapely.geometry import box

from bengaluru_gis.acquisition.grid import Grid, Tile
from bengaluru_gis.classification.inference import predict_export
from bengaluru_gis.classification.models import (
    FAMILIES,
    classifier,
    fit_model,
    load_model,
    save_model,
)
from bengaluru_gis.evaluation.reference import (
    apply_replacements,
    draw_reference,
    reviewer_templates,
    validate_reviews,
)
from bengaluru_gis.labels.review_ops import _confirmed_bare
from bengaluru_gis.sampling.blocks import allocate, block_pixels, ranked, split_distance
from bengaluru_gis.sampling.budgets import common_budget, nested
from bengaluru_gis.sampling.matched import FEATURES, _cached_batch, verified_features

GRID = Grid("EPSG:32643", 10, 0, 0)


def test_sha_block_allocation_and_exact_buffer_distances():
    geometry = box(0, 0, 12000, 12000)
    blocks = allocate(geometry, GRID, 2000, 703)
    assert blocks == allocate(geometry, GRID, 2000, 703)
    assert blocks != allocate(geometry, GRID, 2000, 704)
    for quadrant in ("NE", "NW", "SE", "SW"):
        ordered = sorted(
            (b for b in blocks.values() if b.quadrant == quadrant),
            key=lambda b: ranked(703, b.identifier),
        )
        assert [b.split for b in ordered] == ["calibration"] * 2 + ["final"] * 2 + ["train"] * 5
    fragment = Tile(0, 0, 4000)
    parts = list(
        block_pixels(fragment, np.ones(fragment.shape(GRID), dtype=bool), GRID, blocks, 2000, 250)
    )
    for _, _, _, _, distances, eligible in parts:
        assert np.array_equal(distances > 250, eligible)
    same = {}
    for block, _, _, pixels, _, eligible in parts:
        same.setdefault(block.split, []).extend(pixels[eligible])
    assert all(value > 500 for value in split_distance(same, GRID).values())


def test_round_robin_prefix_reproducible_and_minority_budget_missing():
    pools = {
        f"b{i}": np.array([(i * 100 + x * 6, y * 6) for x in range(10) for y in range(10)])
        for i in range(10)
    }
    sample, by_budget = nested(pools, [50, 100, 200], 5, 11)
    assert sample == nested(pools, [50, 100, 200], 5, 11)[0]
    assert sample != nested(pools, [50, 100, 200], 5, 23)[0]
    assert sample[:100] == nested(pools, [50, 100], 5, 11)[0]
    assert len({(x, y) for _, x, y in sample}) == 200
    assert all(by_budget[n]["available"] for n in (50, 100, 200))
    for n in (50, 100, 200):
        assert pd.Series(block for block, _, _ in sample[:n]).value_counts().max() <= n // 5
        xy = np.array([(x, y) for _, x, y in sample[:n]])
        d2 = np.square(xy[:, None] - xy).sum(axis=2)
        assert np.all(d2[np.triu_indices(len(xy), 1)] >= 25)
    _, scarce = nested({"only": pools["b1"]}, [50, 100], 5, 11)
    assert not scarce[50]["available"] and not scarce[100]["available"]
    support = pd.DataFrame(
        [{"year": 2019, "seed": 11, "label": c, "budget": 50, "available": True} for c in (1, 2, 3)]
    )
    assert common_budget(support, [2019], [50], [11]) is None


def test_reference_probabilities_blinding_and_second_review():
    populations = {}
    for i, split in enumerate(("calibration", "final")):
        for label in (0, 1, 2, 3):
            populations[split, label] = [
                (
                    f"b_{i}_{b}",
                    np.column_stack([np.arange(60) + 200 * b, np.full(60, 1000 * i + label)]),
                )
                for b in range(6)
            ]
    frame = draw_reference(populations, GRID, 1703)
    primary = frame[frame.role.eq("primary")]
    assert primary.split.value_counts().to_dict() == {"final": 120, "calibration": 40}
    assert primary.loc[primary.split.eq("final"), "double_review"].sum() == 30
    assert np.allclose(
        primary.inclusion_probability, primary.stratum_draws / primary.stratum_pixels
    )
    assert frame.pixel_id.is_unique and frame.site_id.is_unique
    assignments = reviewer_templates(frame, [2019, 2024], 10)
    assert not {"stratum", "split", "label_source"} & set(assignments.columns)
    assert assignments.class_code.eq("").all()
    assert set(assignments.site_id) == set(primary.site_id)
    first = primary.iloc[0]
    opposite = frame[(frame.role == "reserve") & (frame.split != first.split)].iloc[0]
    changes = pd.DataFrame(
        [
            {
                "failed_site_id": first.site_id,
                "reserve_site_id": opposite.site_id,
                "reason": "imagery gap",
            }
        ]
    )
    with pytest.raises(ValueError, match="crossed"):
        apply_replacements(frame, changes)


def _review_row(site, reviewer, slot, label, year=2019):
    return {
        "site_id": site,
        "slot": slot,
        "year": year,
        "reviewer_id": reviewer,
        "capture_date_start": f"{year}-02-01",
        "capture_date_end": f"{year}-02-01",
        "imagery_provider": "synthetic_fixture",
        "image_reference": "fixture only",
        "license_or_terms": "test only",
        "resolution_m": 1,
        "class_code": label,
        "confidence": "high",
        "decision": "interpretable",
        "uncertainty_reason": "",
        "interpretation": "synthetic fixture",
        "surface_subtype": "test exposed soil",
    }


def test_reference_adjudication_needs_independent_same_year_inputs():
    frame = pd.DataFrame(
        [{"site_id": "s", "role": "primary", "split": "calibration", "double_review": True}]
    )
    labels = pd.DataFrame([_review_row("s", "A", "R1", 1), _review_row("s", "B", "R2", 2)])
    empty = pd.DataFrame(
        columns=["site_id", "year", "adjudicator_id", "decision", "class_code", "rationale"]
    )
    with pytest.raises(ValueError, match="adjudication"):
        validate_reviews(frame, labels, empty, [2019])
    decision = pd.DataFrame(
        [
            {
                "site_id": "s",
                "year": 2019,
                "adjudicator_id": "C",
                "decision": "interpretable",
                "class_code": 1,
                "rationale": "synthetic decision",
            }
        ]
    )
    frozen = validate_reviews(frame, labels, decision, [2019])
    assert frozen.class_code.tolist() == [1] and frozen.split.tolist() == ["calibration"]
    assert not frozen.reviewers_agree.iloc[0]
    labels.loc[1, "reviewer_id"] = "A"
    with pytest.raises(ValueError, match="independent"):
        validate_reviews(frame, labels, decision, [2019])


def test_supplement_requires_two_confirmations_per_site():
    queue = pd.DataFrame([{"review_id": "b", "year": 2019}])
    records = pd.DataFrame([_review_row("b", "A", "R1", 4), _review_row("b", "B", "R2", 2)])
    records["review_id"] = "b"
    assert _confirmed_bare(queue, records).empty
    records.loc[1, "class_code"] = 4
    assert _confirmed_bare(queue, records).review_id.tolist() == ["b"]
    with pytest.raises(ValueError, match="two different"):
        _confirmed_bare(queue, records.iloc[:1])


def paired_fixture():
    x, y = 782005.0, 1436995.0
    point = pd.DataFrame(
        [
            {
                "pixel_id": "p78200_143699",
                "label": 3,
                "x": x,
                "y": y,
                "col": 78200,
                "north": 143699,
                "split": "train",
                "label_source": "PROXY",
            }
        ]
    )
    local = np.full((1, 13), 0.15, dtype="float32")
    coordinates = list(Transformer.from_crs(GRID.crs, 4326, always_xy=True).transform(x, y))
    values = [1.0, *([0.0] * 63), *local[0].tolist()]
    props = {
        **dict(zip(FEATURES, values, strict=True)),
        "eligible": 1,
        "common_features": 1,
        "dw_candidate": 3,
        "pixel_id": point.pixel_id.iloc[0],
    }
    response = {"features": [{"geometry": {"coordinates": coordinates}, "properties": props}]}
    return point, response, local


def test_matched_id_geometry_band_order_and_resume(tmp_path, monkeypatch):
    point, response, local = paired_fixture()
    table = verified_features(point, response, GRID, local)
    assert table.label.tolist() == [3]
    assert tuple(table.columns[-77:]) == FEATURES
    item = response["features"][0]
    for bad in ({"features": []}, {"features": [item, item]}):
        with pytest.raises(ValueError):
            verified_features(point, bad, GRID, local)
    with pytest.raises(ValueError, match="centre"):
        verified_features(point.assign(x=point.x + 10), response, GRID, local)
    with pytest.raises(ValueError, match="local Sentinel"):
        verified_features(point, response, GRID, local + 0.1)
    calls = []

    def fetch(*args):
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("transient network error")
        return response

    monkeypatch.setattr("bengaluru_gis.sampling.matched._local_features", lambda *args: local)
    monkeypatch.setattr("bengaluru_gis.sampling.matched._sample", fetch)
    monkeypatch.setattr("bengaluru_gis.sampling.matched.time.sleep", lambda value: None)
    args = (None, None, point, GRID, None, 2019, Tile(780000, 1435000, 5000), tmp_path)
    first = _cached_batch(*args)
    assert first.is_file() and _cached_batch(*args) == first and len(calls) == 2


def test_phase2a_reviewed_water_requires_scope_and_still_uses_common_mask():
    point, response, local = paired_fixture()
    reviewed = point.assign(label_source="REVIEWED_TRAIN")
    props = response["features"][0]["properties"]
    props["dw_candidate"] = 0
    with pytest.raises(ValueError, match="eligibility or label mismatch"):
        verified_features(reviewed, response, GRID, local)
    paired = verified_features(reviewed, response, GRID, local, reviewed_classes=(3, 4))
    assert paired.label.tolist() == [3] and tuple(paired.columns[-77:]) == FEATURES
    with pytest.raises(ValueError, match="eligibility or label mismatch"):
        verified_features(reviewed.assign(split="final"), response, GRID, local, (3, 4))
    props["common_features"] = 0
    with pytest.raises(ValueError, match="eligibility or label mismatch"):
        verified_features(reviewed, response, GRID, local, (3, 4))


def synthetic_table(family):
    rng = np.random.default_rng(703)
    labels = np.repeat([1, 2, 3, 4], 8)
    bands = FAMILIES[family]
    predictors = rng.normal(0, 0.001, (len(labels), len(bands)))
    predictors[np.arange(len(labels)), labels - 1] += 1
    if family == "alphaearth":
        predictors /= np.linalg.norm(predictors, axis=1)[:, None]
    return pd.DataFrame(
        {
            "pixel_id": [f"synthetic_{r}" for r in range(len(labels))],
            "year": 2019,
            "label": labels,
            "split": "train",
            "label_source": "SYNTHETIC_TEST",
        }
    ).join(pd.DataFrame(predictors, columns=bands))


@pytest.mark.parametrize("family", ["alphaearth", "sentinel"])
@pytest.mark.parametrize("name", ["rf", "linear", "knn"])
def test_models_frozen_hyperparameters_and_class_codes(name, family):
    table = synthetic_table(family)
    model, info = fit_model(
        table, family, name, 11, expected_budget=8, data_status="synthetic_test"
    )
    assert model.classes_.tolist() == [1, 2, 3, 4]
    assert info["bands"] == list(FAMILIES[family])
    assert classifier(name, family, 11).get_params().keys() == model.get_params().keys()
    values = table.loc[:, list(FAMILIES[family])].to_numpy()
    assert np.array_equal(model.predict(values), table.label.to_numpy())
    if name == "rf":
        assert (
            model.n_estimators == 500 and model.random_state == 11 and model.min_samples_leaf == 2
        )
    if name == "linear":
        assert model[-1].C == 1 and model[-1].max_iter == 2000 and model[-1].solver == "lbfgs"


def test_inference_raster_alignment_resume_and_research_gate(tmp_path):
    table = synthetic_table("sentinel")
    with pytest.raises(ValueError, match="Four supported"):
        fit_model(
            table[table.label.ne(4)],
            "sentinel",
            "rf",
            11,
            expected_budget=8,
            data_status="synthetic_test",
        )
    with pytest.raises(ValueError, match="training blocks"):
        fit_model(
            table.assign(split="final"),
            "sentinel",
            "rf",
            11,
            expected_budget=8,
            data_status="synthetic_test",
        )
    reordered = table[list(table.columns[:5]) + list(reversed(table.columns[5:]))]
    with pytest.raises(ValueError, match="out of order"):
        fit_model(reordered, "sentinel", "rf", 11, expected_budget=8, data_status="synthetic_test")
    model, meta = fit_model(
        table, "sentinel", "rf", 11, expected_budget=8, data_status="synthetic_test"
    )
    input_path = tmp_path / "test_source.csv"
    table.to_csv(input_path, index=False)
    save_model(tmp_path / "model", model, meta, [input_path])
    model, info = load_model(tmp_path / "model")
    block = Tile(780000, 1435000, 40)
    values = table.loc[::8, list(FAMILIES["sentinel"])].to_numpy()
    calls = []

    def reader(window, child):
        calls.append(child)
        data = np.broadcast_to(values[int(window.col_off) // 2][:, None, None], (13, 2, 2)).copy()
        if window.row_off == 0:
            data[:, 0, 0] = -9999
        return data, np.ones((2, 2), dtype=bool)

    kwargs = {"source_id": "synthetic fixture", "window_size": 2}
    output = tmp_path / "synthetic_maps"
    first = predict_export(model, info, block, GRID, reader, output, **kwargs)
    assert first["qa"]["predicted_pixels"] == 14 and len(calls) == 4
    assert (
        predict_export(model, info, block, GRID, reader, output, **kwargs) == first
        and len(calls) == 4
    )
    class_file = output / f"{block.id}_class.tif"
    with rasterio.open(class_file) as ds:
        assert ds.transform == block.transform(GRID) and ds.nodata == 0
        assert ds.tags()["data_status"] == "synthetic_test"
    class_file.write_bytes(b"synthetic file corruption")
    corrected = predict_export(model, info, block, GRID, reader, output, **kwargs)
    assert corrected["attempt_count"] == 2 and len(calls) == 8
