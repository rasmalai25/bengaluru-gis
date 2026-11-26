"""Synthetic test fixtures only. Real pixel evidence is in Phase 1 manifests."""

from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.io import MemoryFile
from shapely.geometry import box

from bengaluru_gis.acquisition.assets import group_dates, link_cloud_score
from bengaluru_gis.acquisition.exports import TileLedger, estimate_bytes, export_tile
from bengaluru_gis.acquisition.graphs import NODATA, PRODUCT_BANDS, QA_BANDS
from bengaluru_gis.acquisition.grid import Grid, Tile, smoke_tiles, study_geometry, tiles_for
from bengaluru_gis.config import load_settings
from bengaluru_gis.datasets import DW_PROBABILITIES, DW_TO_STUDY_CLASS
from bengaluru_gis.features.spectral import INDEX_INPUTS, REFLECTANCE_SCALE, normalized_difference
from bengaluru_gis.labels.dynamic_world import GROUPS
from bengaluru_gis.preprocessing.sentinel import BANDS_10, BANDS_20
from bengaluru_gis.validation.raster import validate_arrays

ROOT = Path(__file__).resolve().parents[1]
GRID = Grid("EPSG:32643", 10, 0, 0)


def test_complete_frozen_grid_and_reproducible_smoke_tile():
    polygon = study_geometry(load_settings(ROOT), GRID)
    tiles = tiles_for(polygon, GRID, 5000)
    assert 711.59 < polygon.area / 1e6 < 711.60
    assert len({tile.id for tile in tiles}) == len(tiles)
    assert sum(polygon.intersection(box(*tile.bounds)).area for tile in tiles) == pytest.approx(
        polygon.area, abs=0.1
    )
    tile = smoke_tiles(polygon, GRID)[0]
    assert tile.id == "e782000_n1436000_m1000"
    assert polygon.covers(box(*tile.bounds).buffer(50))
    assert tile.transform(GRID) @ (0.5, 0.5) == (782005, 1436995)
    with pytest.raises(ValueError, match="aligned"):
        Tile(1, 0, 100).shape(GRID)
    with pytest.raises(ValueError, match="request budget"):
        estimate_bytes(Tile(0, 0, 5000), GRID, "alphaearth")


def records(*pairs):
    return [{"index": index, "date": date, "id": f"test/{index}"} for date, index in pairs]


def test_date_compositing_and_exact_cloud_link():
    scenes = records(("2019-01-02", "B"), ("2019-01-01", "C"), ("2019-01-02", "A"))
    qa = records(("2019-01-02", "A"), ("2019-01-01", "X"))
    matches, missing = link_cloud_score(scenes, qa)
    assert [(s["index"], q["index"]) for s, q in matches] == [("A", "A")]
    assert missing == ["test/B", "test/C"]
    assert [(date, [item["index"] for item in day]) for date, day in group_dates(scenes)] == [
        ("2019-01-01", ["C"]),
        ("2019-01-02", ["A", "B"]),
    ]
    with pytest.raises(ValueError, match="Non-unique"):
        link_cloud_score(scenes, qa + qa)


def test_feature_order_and_original_dynamic_world_class_mapping():
    assert PRODUCT_BANDS["alphaearth"] == tuple(f"A{i:02d}" for i in range(64))
    assert PRODUCT_BANDS["sentinel"] == (
        "B2",
        "B3",
        "B4",
        "B5",
        "B6",
        "B7",
        "B8",
        "B8A",
        "B11",
        "B12",
        "NDVI",
        "NDBI",
        "MNDWI",
    )
    assert len(set(BANDS_10 + BANDS_20)) == 10
    flattened = [band for members in GROUPS.values() for band in members]
    assert set(flattened) == set(DW_PROBABILITIES) and len(flattened) == 9
    mapped = dict(zip(DW_PROBABILITIES, DW_TO_STUDY_CLASS, strict=True))
    assert [set(mapped[name] for name in members) for members in GROUPS.values()] == [
        {1},
        {2},
        {3},
        {4},
        {None},
        {None},
    ]
    assert 2500 * REFLECTANCE_SCALE == 0.25


class ArrayImage:
    """Minimal numerical stand-in for the image arithmetic used in index tests."""

    def __init__(self, values):
        self.values = np.asarray(values)

    def add(self, other):
        return ArrayImage(self.values + other.values)

    def subtract(self, other):
        return ArrayImage(self.values - other.values)

    def divide(self, other):
        return ArrayImage(self.values / other.values)

    def abs(self):
        return ArrayImage(abs(self.values))

    def gte(self, threshold):
        return ArrayImage(self.values >= threshold)

    def Not(self):
        return ArrayImage(~self.values)

    def where(self, condition, value):
        return ArrayImage(np.where(condition.values, value, self.values))

    def updateMask(self, condition):
        return ArrayImage(np.where(condition.values, self.values, NODATA))

    def rename(self, name):
        self.name = name
        return self


def test_normalized_difference_mask_and_formulas():
    bands = {
        name: ArrayImage([value, 0.0])
        for name, value in {"B8": 0.6, "B4": 0.2, "B11": 0.3, "B3": 0.1}.items()
    }
    for name, expected in {"NDVI": 0.5, "NDBI": -1 / 3, "MNDWI": -0.5}.items():
        a, b = INDEX_INPUTS[name]
        index = normalized_difference(bands[a], bands[b], name)
        assert index.name == name
        assert index.values == pytest.approx([expected, NODATA])


def test_numeric_qa_rejects_threshold_and_mask_inconsistency(tmp_path):
    threshold = load_settings(tmp_path).values["quality"]
    values = {
        "aoi": 1,
        "alpha_tile_count": 1,
        "alpha_valid": 1,
        "s2_valid": 1,
        "common_features": 1,
        "s2_native_days": 10,
        "s2_matched_days": 8,
        "s2_scl_days": 5,
        "s2_clear_days": 3,
        "dw_winner": 2,
        "dw_candidate": 2,
        "dw_days": 6,
        "dw_quarters": 3,
        "dw_probability": 0.75,
        "dw_margin": 0.3,
        "dw_agreement": 0.8,
        "dw_homogeneous": 1,
        "dw_exclusion": 0,
        "eligible": 1,
    }
    inside = np.array([[True, False]])
    data = np.array([[[values[name], NODATA]] for name in QA_BANDS], dtype="float32")
    stats = validate_arrays(data, QA_BANDS, inside, threshold)
    assert stats["eligible_by_class"]["2"] == 1
    data[QA_BANDS.index("dw_days"), 0, 0] = 5
    with pytest.raises(ValueError, match="dw_min_dates"):
        validate_arrays(data, QA_BANDS, inside, threshold)
    data[QA_BANDS.index("dw_days"), 0, 0] = 6
    data[QA_BANDS.index("eligible"), 0, 1] = 0
    with pytest.raises(ValueError, match="outside"):
        validate_arrays(data, QA_BANDS, inside, threshold)


def _synthetic_tiff(tile, grid, *, bad_grid=False):
    transform = tile.transform(grid)
    if bad_grid:
        transform = transform @ transform.translation(0.5, 0)
    with MemoryFile() as memory:
        with memory.open(
            driver="GTiff",
            width=1,
            height=1,
            count=64,
            dtype="float32",
            crs=grid.crs,
            transform=transform,
        ) as dataset:
            array = np.zeros((64, 1, 1), dtype="float32")
            array[0] = 1
            dataset.write(array)
            dataset.descriptions = PRODUCT_BANDS["alphaearth"]
        return memory.read()


def test_local_export_retry_resume_checksum_and_alignment(tmp_path, monkeypatch):
    monkeypatch.setattr("bengaluru_gis.acquisition.exports.time.sleep", lambda value: None)
    tile = Tile(10, 10, 10)
    grid = GRID
    calls = []

    def fetch(current):
        calls.append(current)
        if len(calls) == 1:
            raise ConnectionError("Temporary connection failure")
        return _synthetic_tiff(tile, grid)

    args = {
        "fetch": fetch,
        "tile": tile,
        "grid": grid,
        "polygon": box(*tile.bounds),
        "product": "alphaearth",
        "year": 2019,
        "signature": "synthetic test only",
        "threshold": load_settings(tmp_path).values["quality"],
        "destination": tmp_path / "out",
        "ledger": TileLedger(tmp_path / "ledger"),
    }
    row = export_tile(**args)
    assert row["status"] == "VERIFIED"
    assert [a["status"] for a in row["attempts"]] == ["FAILED", "VERIFIED"]
    assert TileLedger(tmp_path / "ledger").read(row["export_id"]) == row
    assert export_tile(**args) == row and len(calls) == 2
    with rasterio.open(row["path"]) as raster:
        assert raster.xy(0, 0) == (15, 15) and raster.nodata == NODATA
        assert raster.tags()["year"] == "2019"
    Path(row["path"]).write_bytes(b"synthetic corruption")
    failed = export_tile(
        **{**args, "fetch": lambda tile: _synthetic_tiff(tile, grid, bad_grid=True)}
    )
    assert failed["status"] == "FAILED"
    assert failed["attempts"][-1]["diagnostic"]["category"] == "validation_or_io"
    recovered = export_tile(**args)
    assert recovered["status"] == "VERIFIED" and len(calls) == 3
    interrupted = {
        **recovered,
        "status": "RUNNING",
        "attempts": [*recovered["attempts"], {"status": "RUNNING"}],
    }
    args["ledger"].write(interrupted)
    resumed = export_tile(**args)
    assert [attempt["status"] for attempt in resumed["attempts"][-2:]] == [
        "INTERRUPTED",
        "VERIFIED",
    ]
    assert len(calls) == 4
