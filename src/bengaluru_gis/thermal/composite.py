"""Temporal LST compositing, two-year common support, anomalies, and GeoTIFF I/O."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

NODATA_FLOAT = -9999.0


@dataclass(frozen=True)
class CommonThermalResult:
    """Paired two-year thermal products on identical common support."""

    common_mask: np.ndarray
    mu_2019: float
    mu_2024: float
    anomaly_2019: np.ndarray
    anomaly_2024: np.ndarray
    raw_diff: np.ndarray
    anomaly_diff: np.ndarray
    identity_max_abs_error: float
    valid_pixels: int


def temporal_median_lst(
    dated_celsius: np.ndarray,
    dated_valid: np.ndarray,
    *,
    min_dates: int = 3,
    nodata: float = NODATA_FLOAT,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute per-pixel median LST (°C) requiring at least `min_dates` valid unique dates."""
    vals = np.asarray(dated_celsius, dtype="float64")
    mask = np.asarray(dated_valid, dtype=bool) & np.isfinite(vals)
    if vals.shape != mask.shape or vals.ndim != 3:
        raise ValueError("dated_celsius and dated_valid must be 3D arrays of identical shape")

    obs_count = np.sum(mask, axis=0).astype("int16")
    valid = obs_count >= min_dates
    median_lst = np.full(vals.shape[1:], nodata, dtype="float32")
    if np.any(valid):
        masked_vals = np.where(mask[:, valid], vals[:, valid], np.nan)
        median_lst[valid] = np.nanmedian(masked_vals, axis=0).astype("float32")
    return median_lst, obs_count, valid


def compute_common_support_and_anomalies(
    lst_2019: np.ndarray,
    valid_2019: np.ndarray,
    lst_2024: np.ndarray,
    valid_2024: np.ndarray,
    *,
    pixel_areas: np.ndarray | None = None,
    nodata: float = NODATA_FLOAT,
) -> CommonThermalResult:
    """Compute common two-year support, area-weighted city means, anomalies, and differences."""
    t19 = np.asarray(lst_2019, dtype="float64")
    t24 = np.asarray(lst_2024, dtype="float64")
    v19 = np.asarray(valid_2019, dtype=bool) & np.isfinite(t19) & (t19 != nodata)
    v24 = np.asarray(valid_2024, dtype=bool) & np.isfinite(t24) & (t24 != nodata)
    common = v19 & v24
    if t19.shape != t24.shape:
        raise ValueError("2019 and 2024 LST arrays must have identical shape")

    n_valid = int(np.count_nonzero(common))
    a19 = np.full(t19.shape, nodata, dtype="float32")
    a24 = np.full(t19.shape, nodata, dtype="float32")
    raw_diff = np.full(t19.shape, nodata, dtype="float32")
    anom_diff = np.full(t19.shape, nodata, dtype="float32")

    if n_valid == 0:
        return CommonThermalResult(
            common_mask=common,
            mu_2019=float("nan"),
            mu_2024=float("nan"),
            anomaly_2019=a19,
            anomaly_2024=a24,
            raw_diff=raw_diff,
            anomaly_diff=anom_diff,
            identity_max_abs_error=0.0,
            valid_pixels=0,
        )

    if pixel_areas is None:
        weights = np.ones(n_valid, dtype="float64")
    else:
        weights = np.asarray(pixel_areas, dtype="float64")[common]
        if np.any(weights < 0) or np.sum(weights) <= 0:
            raise ValueError("pixel_areas must have positive total weight on common support")

    mu_19 = float(np.average(t19[common], weights=weights))
    mu_24 = float(np.average(t24[common], weights=weights))

    a19_c = (t19[common] - mu_19).astype("float32")
    a24_c = (t24[common] - mu_24).astype("float32")
    raw_c = (t24[common] - t19[common]).astype("float32")
    adiff_c = (a24_c.astype("float64") - a19_c.astype("float64")).astype("float32")

    a19[common] = a19_c
    a24[common] = a24_c
    raw_diff[common] = raw_c
    anom_diff[common] = adiff_c

    expected_adiff = raw_c.astype("float64") - (mu_24 - mu_19)
    max_err = float(np.max(np.abs(adiff_c.astype("float64") - expected_adiff)))

    return CommonThermalResult(
        common_mask=common,
        mu_2019=mu_19,
        mu_2024=mu_24,
        anomaly_2019=a19,
        anomaly_2024=a24,
        raw_diff=raw_diff,
        anomaly_diff=anom_diff,
        identity_max_abs_error=max_err,
        valid_pixels=n_valid,
    )


def write_float_geotiff(
    path: Path,
    array: np.ndarray,
    transform: Affine,
    *,
    crs: str = "EPSG:32643",
    nodata: float = NODATA_FLOAT,
    description: str = "",
    tags: dict[str, str] | None = None,
) -> Path:
    """Write a single-band Float32 COG/GeoTIFF atomically with explicit NoData and tags."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        suffix=".tif", dir=path.parent, delete=False, prefix=path.stem + "_"
    ) as tmp:
        tmp_path = Path(tmp.name)
    try:
        arr = np.asarray(array, dtype="float32")
        with rasterio.open(
            tmp_path,
            "w",
            driver="GTiff",
            height=arr.shape[0],
            width=arr.shape[1],
            count=1,
            dtype="float32",
            crs=crs,
            transform=transform,
            nodata=nodata,
            compress="DEFLATE",
            tiled=True,
            blockxsize=256,
            blockysize=256,
        ) as dst:
            dst.write(arr, 1)
            if description:
                dst.set_band_description(1, description)
            if tags:
                dst.update_tags(**tags)
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return path


def write_mask_geotiff(
    path: Path,
    array: np.ndarray,
    transform: Affine,
    *,
    crs: str = "EPSG:32643",
    dtype: str = "uint8",
    nodata: int = 255,
    description: str = "",
    tags: dict[str, str] | None = None,
) -> Path:
    """Write a single-band integer mask/count GeoTIFF atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        suffix=".tif", dir=path.parent, delete=False, prefix=path.stem + "_"
    ) as tmp:
        tmp_path = Path(tmp.name)
    try:
        arr = np.asarray(array, dtype=dtype)
        with rasterio.open(
            tmp_path,
            "w",
            driver="GTiff",
            height=arr.shape[0],
            width=arr.shape[1],
            count=1,
            dtype=dtype,
            crs=crs,
            transform=transform,
            nodata=nodata,
            compress="DEFLATE",
            tiled=True,
            blockxsize=256,
            blockysize=256,
        ) as dst:
            dst.write(arr, 1)
            if description:
                dst.set_band_description(1, description)
            if tags:
                dst.update_tags(**tags)
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return path
