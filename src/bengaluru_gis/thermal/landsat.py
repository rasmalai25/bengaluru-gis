"""Landsat Collection 2 Level-2 thermal QA, Celsius conversion, and EE graph builders."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ..datasets import CELSIUS_OFFSET, LANDSAT_BANDS, ST_OFFSET_K, ST_SCALE_K

# QA_PIXEL bits 0-5: 0=Fill, 1=Dilated cloud, 2=Cirrus, 3=Cloud, 4=Cloud shadow, 5=Snow.
# Bit 7 (Water) is intentionally NOT in this mask so valid water pixels are preserved.
QA_PIXEL_REJECT_BITS = (0, 1, 2, 3, 4, 5)
QA_PIXEL_REJECT_MASK = sum(1 << bit for bit in QA_PIXEL_REJECT_BITS)  # 63 (0b111111)
ST_QA_SCALE_K = 0.01
ST_CDIST_SCALE_KM = 0.01


@dataclass(frozen=True)
class QAResult:
    """Per-pixel thermal QA mask and rejection diagnostics."""

    valid: np.ndarray
    clear_qa_pixel: np.ndarray
    clear_radsat: np.ndarray
    clear_st_qa: np.ndarray
    clear_st_cdist: np.ndarray
    valid_st_b10: np.ndarray
    counts: dict[str, int]


def st_b10_to_celsius(
    st_b10: np.ndarray,
    valid_mask: np.ndarray | None = None,
    *,
    min_c: float = -50.0,
    max_c: float = 90.0,
    nodata: float = -9999.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Convert Landsat Collection 2 ST_B10 digital numbers to degrees Celsius."""
    raw = np.asarray(st_b10, dtype="float64")
    finite = np.isfinite(raw) & (raw > 0)
    if valid_mask is not None:
        finite = finite & np.asarray(valid_mask, dtype=bool)
    celsius = np.full(raw.shape, nodata, dtype="float32")
    if np.any(finite):
        kelvin = raw[finite] * ST_SCALE_K + ST_OFFSET_K
        converted = kelvin - CELSIUS_OFFSET
        plausible = np.isfinite(converted) & (converted >= min_c) & (converted <= max_c)
        valid_idx = np.flatnonzero(finite)[plausible]
        celsius.reshape(-1)[valid_idx] = converted[plausible].astype("float32")
        final_mask = np.zeros(raw.shape, dtype=bool)
        final_mask.reshape(-1)[valid_idx] = True
    else:
        final_mask = np.zeros(raw.shape, dtype=bool)
    return celsius, final_mask


def qa_mask_components(
    qa_pixel: np.ndarray,
    qa_radsat: np.ndarray,
    st_qa: np.ndarray,
    st_cdist: np.ndarray,
    st_b10: np.ndarray | None = None,
    *,
    native_mask: np.ndarray | None = None,
    max_uncertainty_k: float = 3.0,
    min_cloud_distance_km: float = 1.0,
) -> QAResult:
    """Evaluate all documented Landsat Level-2 thermal QA criteria and count rejections."""
    qp = np.asarray(qa_pixel)
    qr = np.asarray(qa_radsat)
    sq = np.asarray(st_qa, dtype="float64")
    sc = np.asarray(st_cdist, dtype="float64")

    base = np.ones(qp.shape, dtype=bool) if native_mask is None else np.asarray(native_mask, bool)
    base = base & np.isfinite(qp) & np.isfinite(qr) & np.isfinite(sq) & np.isfinite(sc)

    clear_qa_pixel = (qp.astype("int64") & QA_PIXEL_REJECT_MASK) == 0
    clear_radsat = qr.astype("int64") == 0
    clear_st_qa = (sq >= 0) & ((sq * ST_QA_SCALE_K) <= max_uncertainty_k)
    clear_st_cdist = (sc >= 0) & ((sc * ST_CDIST_SCALE_KM) >= min_cloud_distance_km)

    if st_b10 is not None:
        _, valid_st_b10 = st_b10_to_celsius(st_b10, valid_mask=base)
    else:
        valid_st_b10 = base.copy()

    valid = base & clear_qa_pixel & clear_radsat & clear_st_qa & clear_st_cdist & valid_st_b10
    total = int(qp.size)
    in_mask = int(np.count_nonzero(base))
    counts = {
        "total_pixels": total,
        "native_valid_pixels": in_mask,
        "rejected_qa_pixel": int(np.count_nonzero(base & ~clear_qa_pixel)),
        "rejected_qa_radsat": int(np.count_nonzero(base & ~clear_radsat)),
        "rejected_st_qa": int(np.count_nonzero(base & ~clear_st_qa)),
        "rejected_st_cdist": int(np.count_nonzero(base & ~clear_st_cdist)),
        "rejected_st_b10": int(np.count_nonzero(base & ~valid_st_b10)),
        "valid_pixels": int(np.count_nonzero(valid)),
    }
    return QAResult(
        valid=valid,
        clear_qa_pixel=clear_qa_pixel,
        clear_radsat=clear_radsat,
        clear_st_qa=clear_st_qa,
        clear_st_cdist=clear_st_cdist,
        valid_st_b10=valid_st_b10,
        counts=counts,
    )


def deduplicate_by_date(
    dates: list[str],
    arrays: list[np.ndarray],
    valid_masks: list[np.ndarray],
    *,
    nodata: float = -9999.0,
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Combine same-day overlapping scenes deterministically so each date counts once."""
    if not (len(dates) == len(arrays) == len(valid_masks)):
        raise ValueError("dates, arrays, and valid_masks must have the same length")
    if not dates:
        raise ValueError("At least one observation is required")

    shape = np.asarray(arrays[0]).shape
    grouped: dict[str, list[tuple[np.ndarray, np.ndarray]]] = {}
    for d, arr, mask in zip(dates, arrays, valid_masks, strict=True):
        grouped.setdefault(d, []).append(
            (np.asarray(arr, dtype="float32"), np.asarray(mask, dtype=bool))
        )

    unique_dates = sorted(grouped)
    out_arrays = np.full((len(unique_dates), *shape), nodata, dtype="float32")
    out_masks = np.zeros((len(unique_dates), *shape), dtype=bool)
    for idx, d in enumerate(unique_dates):
        day_arr = np.full(shape, nodata, dtype="float32")
        day_mask = np.zeros(shape, dtype=bool)
        for arr, mask in grouped[d]:
            fill = (~day_mask) & mask
            day_arr[fill] = arr[fill]
            day_mask |= mask
        out_arrays[idx] = day_arr
        out_masks[idx] = day_mask
    return unique_dates, out_arrays, out_masks


def build_landsat_ee_collection(
    ee: Any,
    collection_id: str,
    region: Any,
    start_date: str,
    end_date: str,
    *,
    max_uncertainty_k: float = 3.0,
    min_cloud_distance_km: float = 1.0,
) -> Any:
    """Filter Landsat C2 T1 L2 L2SP scenes and apply documented thermal QA in Earth Engine."""
    col = (
        ee.ImageCollection(collection_id)
        .filterBounds(region)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("PROCESSING_LEVEL", "L2SP"))
        .select(list(LANDSAT_BANDS))
    )

    def _mask_and_convert(image: Any) -> Any:
        qp = image.select("QA_PIXEL")
        qr = image.select("QA_RADSAT")
        sq = image.select("ST_QA").multiply(ST_QA_SCALE_K)
        sc = image.select("ST_CDIST").multiply(ST_CDIST_SCALE_KM)
        st = image.select("ST_B10")
        lst_c = st.multiply(ST_SCALE_K).add(ST_OFFSET_K).subtract(CELSIUS_OFFSET)
        clear = (
            qp.bitwiseAnd(QA_PIXEL_REJECT_MASK)
            .eq(0)
            .And(qr.eq(0))
            .And(sq.gte(0))
            .And(sq.lte(max_uncertainty_k))
            .And(sc.gte(min_cloud_distance_km))
            .And(st.gt(0))
            .And(lst_c.gte(-50.0))
            .And(lst_c.lte(90.0))
        )
        return (
            lst_c.updateMask(clear)
            .rename("LST_C")
            .toFloat()
            .copyProperties(image, ["system:index", "system:time_start", "DATE_ACQUIRED"])
        )

    return col.map(_mask_and_convert)
