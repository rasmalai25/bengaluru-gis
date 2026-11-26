"""Inspect genuine GeoTIFF arrays before promoting an export."""

from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile

from ..acquisition.graphs import NODATA, PRODUCT_BANDS, QA_BANDS
from ..acquisition.grid import Grid, Tile
from ..features.spectral import INDEX_INPUTS, MIN_DENOMINATOR


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def pixel_center_mask(polygon, tile: Tile, grid: Grid):
    return geometry_mask(
        [polygon], out_shape=tile.shape(grid), transform=tile.transform(grid), invert=True
    )


def _check_grid(dataset, tile: Tile, grid: Grid, count: int):
    _require((dataset.height, dataset.width) == tile.shape(grid), "Unexpected raster dimensions")
    _require(dataset.crs == CRS.from_string(grid.crs), "Unexpected raster CRS")
    _require(
        dataset.transform.almost_equals(tile.transform(grid), precision=1e-7),
        "Raster grid or pixel centres differ from the planned affine",
    )
    _require(dataset.count == count, "Unexpected raster band count")
    _require(all(dtype == "float32" for dtype in dataset.dtypes), "Unexpected raster data type")


def _valid_features(arrays, keys):
    valid = arrays[keys[0]] != NODATA
    for name in keys[1:]:
        _require(np.array_equal(arrays[name] != NODATA, valid), f"Partial vector mask in {name}")
    return valid


def _alpha_metrics(arrays, keys, inside):
    valid = _valid_features(arrays, keys)
    _require(not np.any(valid & ~inside), "AlphaEarth data outside the study footprint")
    if not np.any(valid):
        return {"alpha_valid": 0}
    matrix = np.stack([arrays[k][valid] for k in keys], axis=0)
    _require(np.max(np.abs(matrix)) <= 1.001, "AlphaEarth component outside unit-vector range")
    norms = np.linalg.norm(matrix, axis=0)
    _require(np.max(np.abs(norms - 1)) <= 0.15, "AlphaEarth vector far from unit norm")
    centre = tuple(np.argwhere(valid)[len(norms) // 2].tolist())
    return {
        "alpha_valid": int(valid.sum()),
        "norm_range": [float(norms.min()), float(norms.max())],
        "sample_row_col": list(centre),
        "sample_a00_a01_a63": [float(arrays[k][centre]) for k in ("A00", "A01", "A63")],
    }


def _sentinel_metrics(arrays, keys, inside):
    valid = _valid_features(arrays, keys)
    _require(not np.any(valid & ~inside), "Sentinel data outside the study footprint")
    result = {"s2_valid": int(valid.sum())}
    if not np.any(valid):
        return result
    spectra = np.stack([arrays[k][valid] for k in keys[:10]], axis=0)
    _require(
        spectra.min() >= -1e-6 and spectra.max() <= 6.553501,
        "Reflectance outside scaled uint16 range",
    )
    result["reflectance_range"] = [float(spectra.min()), float(spectra.max())]
    result["reflectance_values_over_one"] = int(np.count_nonzero(spectra > 1))
    result["index_ranges"] = {}
    for name, (a, b) in INDEX_INPUTS.items():
        values = arrays[name][valid]
        numerator = arrays[a][valid] - arrays[b][valid]
        denominator = arrays[a][valid] + arrays[b][valid]
        _require(
            np.all(np.abs(denominator) >= MIN_DENOMINATOR - 1e-9),
            "A valid index has a near-zero denominator",
        )
        _require(
            np.allclose(values, numerator / denominator, atol=1e-5),
            f"Wrong normalized difference in {name}",
        )
        _require(np.max(np.abs(values)) <= 1.00001, f"Index outside [-1,1]: {name}")
        result["index_ranges"][name] = [float(values.min()), float(values.max())]
    return result


def _quality_metrics(arrays, inside, q):
    bits = ("aoi", "alpha_valid", "s2_valid", "common_features", "eligible", "dw_homogeneous")
    for key in bits:
        _require(np.isin(arrays[key][inside], [0, 1]).all(), f"Invalid {key} flag")
    for key in QA_BANDS:
        _require(np.all(arrays[key][~inside] == NODATA), f"Outside AOI data in {key}")
    _require(np.array_equal(arrays["aoi"] == 1, inside), "AOI mask disagrees with pixel centres")
    ints = (
        "alpha_tile_count",
        "s2_native_days",
        "s2_matched_days",
        "s2_scl_days",
        "s2_clear_days",
        "dw_days",
        "dw_quarters",
        "dw_winner",
        "dw_candidate",
        "dw_exclusion",
    )
    pixels = {key: arrays[key][inside] for key in QA_BANDS}
    for key in ints:
        values = pixels[key]
        if key == "dw_winner":
            values = values[values != NODATA]
        _require(np.all(values >= 0) and np.all(values == np.floor(values)), f"Invalid {key}")
    for key in ("dw_probability", "dw_margin", "dw_agreement"):
        values = pixels[key]
        valid = values != NODATA
        _require(np.array_equal(valid, pixels["dw_days"] > 0), f"Invalid support in {key}")
        _require(np.all((values[valid] >= 0) & (values[valid] <= 1.00001)), f"Invalid {key}")
    _require(np.isin(pixels["dw_candidate"], range(5)).all(), "Invalid candidate class")
    _require(np.isin(pixels["dw_winner"], [NODATA, *range(1, 7)]).all(), "Invalid annual winner")
    _require(np.isin(pixels["dw_exclusion"], range(10)).all(), "Invalid exclusion reason")
    _require(
        np.all(pixels["dw_quarters"] <= 4) and np.all(pixels["dw_quarters"] <= pixels["dw_days"]),
        "Impossible quarter or observation count",
    )
    _require(
        np.all(pixels["s2_native_days"] >= pixels["s2_matched_days"])
        and np.all(pixels["s2_matched_days"] >= pixels["s2_scl_days"])
        and np.all(pixels["s2_scl_days"] >= pixels["s2_clear_days"]),
        "Inconsistent Sentinel observation cascade",
    )
    _require(
        np.array_equal(pixels["alpha_tile_count"] > 0, pixels["alpha_valid"] == 1),
        "Inconsistent AlphaEarth tile validity",
    )
    common = (pixels["alpha_valid"] == 1) & (pixels["s2_valid"] == 1)
    _require(np.array_equal(common, pixels["common_features"] == 1), "Inconsistent common coverage")
    eligible = pixels["eligible"] == 1
    _require(np.array_equal(eligible, pixels["dw_exclusion"] == 0), "Inconsistent exclusion mask")
    _require(
        np.array_equal(pixels["dw_candidate"] > 0, pixels["dw_exclusion"] % 9 == 0),
        "Candidate mask disagrees with proxy-only exclusions",
    )
    _require(
        np.all(common[eligible]) and np.all(pixels["dw_candidate"][eligible] > 0),
        "An eligible pixel lacks a paired feature or proxy class",
    )
    _require(
        np.all(pixels["s2_clear_days"][pixels["s2_valid"] == 1] >= q["s2_min_dates"]),
        "Sentinel accepted a pixel below the minimum clear-day threshold",
    )
    for name, threshold in (
        ("dw_days", "dw_min_dates"),
        ("dw_quarters", "dw_min_quarters"),
        ("dw_probability", "dw_min_probability"),
        ("dw_margin", "dw_min_margin"),
        ("dw_agreement", "dw_min_agreement"),
    ):
        _require(
            np.all(pixels[name][eligible] >= q[threshold] - 1e-6),
            f"Eligible pixel fails {threshold}",
        )
    return {
        "alpha_valid": int(pixels["alpha_valid"].sum()),
        "s2_valid": int(pixels["s2_valid"].sum()),
        "common_features": int(common.sum()),
        "eligible": int(eligible.sum()),
        "alpha_overlap_pixels": int((pixels["alpha_tile_count"] > 1).sum()),
        "eligible_by_class": {
            str(code): int((pixels["dw_candidate"][eligible] == code).sum()) for code in range(1, 5)
        },
        "proxy_by_class": {
            str(code): int((pixels["dw_candidate"] == code).sum()) for code in range(1, 5)
        },
        "exclusion_by_code": {
            str(code): int((pixels["dw_exclusion"] == code).sum()) for code in range(10)
        },
        "observation_sums": {key: int(pixels[key].sum()) for key in (*ints[1:7],)},
    }


def validate_arrays(data, names, inside, thresholds):
    _require(np.isfinite(data).all(), "Raster contains nonfinite values")
    _require(np.all(data[:, ~inside] == NODATA), "Raster contains data outside the study footprint")
    stats = {"aoi_pixel_centres": int(inside.sum())}
    arrays = dict(zip(names, data, strict=True))
    if "A00" in arrays:
        stats.update(_alpha_metrics(arrays, PRODUCT_BANDS["alphaearth"], inside))
    if "NDVI" in arrays:
        stats.update(_sentinel_metrics(arrays, PRODUCT_BANDS["sentinel"], inside))
    if "aoi" in arrays:
        if "NDVI" in arrays:
            _require(
                np.array_equal(arrays["NDVI"] != NODATA, arrays["s2_valid"] == 1),
                "Sentinel feature and quality masks disagree",
            )
        stats.update(_quality_metrics(arrays, inside, thresholds))
    return stats


def prepare_geotiff(
    raw: bytes,
    path: Path,
    product: str,
    tile: Tile,
    grid: Grid,
    polygon,
    thresholds,
    year: int,
    identity: str,
) -> dict:
    names = PRODUCT_BANDS[product]
    inside = pixel_center_mask(polygon, tile, grid)
    with MemoryFile(raw) as memory, memory.open() as source:
        _check_grid(source, tile, grid, len(names))
        descriptions = source.descriptions
        if any(descriptions):
            _require(descriptions == names, f"Unexpected source band metadata: {descriptions}")
        data = source.read()
        # Require an exported support mask for every expected centre. The local
        # polygon defines the centre rule at exterior pixel edges.
        data[:, ~inside] = NODATA
        stats = validate_arrays(data, names, inside, thresholds)
        profile = source.profile
    profile.update(nodata=NODATA, compress="deflate", tiled=True, blockxsize=128, blockysize=128)
    with rasterio.open(path, "w", **profile) as out:
        out.write(data)
        out.descriptions = names
        out.update_tags(year=str(year), product=product, tile_id=tile.id, export_id=identity)
    return stats


def verify_geotiff(
    path: Path, product: str, tile: Tile, grid: Grid, polygon, thresholds, year: int, identity: str
) -> dict:
    names = PRODUCT_BANDS[product]
    with rasterio.open(path) as dataset:
        _check_grid(dataset, tile, grid, len(names))
        _require(
            dataset.descriptions == names and dataset.nodata == NODATA,
            "Persisted band schema or nodata changed",
        )
        tags = dataset.tags()
        _require(
            tags.get("year") == str(year)
            and tags.get("export_id") == identity
            and tags.get("tile_id") == tile.id
            and tags.get("product") == product,
            "Persisted raster provenance changed",
        )
        return validate_arrays(
            dataset.read(), names, pixel_center_mask(polygon, tile, grid), thresholds
        )
