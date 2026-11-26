"""Downsampled raster preview loader for responsive dashboard rendering."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio


def load_raster_preview(path: Path, *, max_dim: int = 700) -> tuple[np.ndarray, dict]:
    """Read a single-band GeoTIFF downsampled for display, preserving NoData as NaN."""
    with rasterio.open(path) as src:
        scale = max(src.height, src.width) / max_dim
        if scale > 1.0:
            out_h = max(1, int(round(src.height / scale)))
            out_w = max(1, int(round(src.width / scale)))
            arr = src.read(1, out_shape=(out_h, out_w))
        else:
            arr = src.read(1)
        data = arr.astype("float32")
        if src.nodata is not None:
            data[data == float(src.nodata)] = np.nan
        meta = {
            "crs": str(src.crs),
            "shape": [src.height, src.width],
            "nodata": src.nodata,
            "dtype": src.dtypes[0],
        }
    return data, meta
