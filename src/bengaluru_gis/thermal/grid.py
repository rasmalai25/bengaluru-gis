"""Aligned 500 m clipped analysis grid and common-support area-weighted aggregation."""

from __future__ import annotations

import math
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from affine import Affine
from shapely.geometry import box

from .composite import NODATA_FLOAT

PRIMARY_METRIC_COLS = (
    "ae_built_2019",
    "ae_built_2024",
    "ae_built_delta",
    "ae_built_gain",
    "ae_built_loss",
    "ae_veg_2019",
    "ae_veg_2024",
    "ae_veg_delta",
    "s2_built_2019",
    "s2_built_2024",
    "s2_built_delta",
    "s2_built_gain",
    "s2_built_loss",
    "s2_veg_2019",
    "s2_veg_2024",
    "s2_veg_delta",
    "mean_embedding_angle",
    "lst_2019_c",
    "lst_2024_c",
    "anomaly_2019_c",
    "anomaly_2024_c",
    "raw_lst_diff_c",
    "anomaly_diff_c",
    "obs_count_2019",
    "obs_count_2024",
)


def build_clipped_500m_grid(
    study_polygon,
    *,
    origin_xy: tuple[int, int] = (0, 0),
    grid_m: int = 500,
    min_clipped_fraction: float = 0.50,
    crs: str = "EPSG:32643",
) -> gpd.GeoDataFrame:
    """Build aligned 500 m grid cells clipped to the frozen BBMP polygon."""
    minx, miny, maxx, maxy = study_polygon.bounds
    ox, oy = origin_xy
    col_start = math.floor((minx - ox) / grid_m)
    col_end = math.ceil((maxx - ox) / grid_m)
    row_start = math.floor((miny - oy) / grid_m)
    row_end = math.ceil((maxy - oy) / grid_m)
    nominal_area = float(grid_m * grid_m)

    records = []
    geoms = []
    for col in range(col_start, col_end):
        x0 = ox + col * grid_m
        x1 = x0 + grid_m
        for north in range(row_start, row_end):
            y0 = oy + north * grid_m
            y1 = y0 + grid_m
            cell_box = box(x0, y0, x1, y1)
            if not cell_box.intersects(study_polygon):
                continue
            clipped = cell_box.intersection(study_polygon)
            area = float(clipped.area)
            if area <= 0.0:
                continue
            frac = area / nominal_area
            records.append(
                {
                    "grid_id": f"g{col}_{north}",
                    "grid_col": int(col),
                    "grid_north": int(north),
                    "nominal_area_m2": nominal_area,
                    "clipped_area_m2": area,
                    "clipped_fraction": frac,
                    "sliver_excluded": bool(frac < min_clipped_fraction),
                }
            )
            geoms.append(clipped)

    gdf = gpd.GeoDataFrame(records, geometry=geoms, crs=crs)
    return gdf.sort_values(["grid_col", "grid_north"]).reset_index(drop=True)


def _pixel_overlap_weights(
    cell_geom,
    cell_bounds: tuple[float, float, float, float],
    transform: Affine,
    shape: tuple[int, int],
    *,
    is_full_box: bool,
) -> tuple[slice, slice, np.ndarray]:
    """Compute exact area overlap (m²) between a cell geometry and overlapping raster pixels."""
    cx0, cy0, cx1, cy1 = cell_bounds
    px_w = float(transform.a)
    px_h = float(-transform.e)
    rows, cols = shape

    c0 = max(0, math.floor((cx0 - transform.c) / px_w))
    c1 = min(cols, math.ceil((cx1 - transform.c) / px_w))
    r0 = max(0, math.floor((transform.f - cy1) / px_h))
    r1 = min(rows, math.ceil((transform.f - cy0) / px_h))
    if r0 >= r1 or c0 >= c1:
        return slice(0, 0), slice(0, 0), np.zeros((0, 0), dtype="float64")

    xs0 = transform.c + np.arange(c0, c1, dtype="float64") * px_w
    xs1 = xs0 + px_w
    ys1 = transform.f - np.arange(r0, r1, dtype="float64") * px_h
    ys0 = ys1 - px_h

    wx = np.maximum(0.0, np.minimum(xs1, cx1) - np.maximum(xs0, cx0))
    wy = np.maximum(0.0, np.minimum(ys1, cy1) - np.maximum(ys0, cy0))
    weights = wy[:, None] * wx[None, :]
    if is_full_box:
        return slice(r0, r1), slice(c0, c1), weights

    exact = np.zeros_like(weights)
    for ir in range(r1 - r0):
        for ic in range(c1 - c0):
            if weights[ir, ic] <= 0.0:
                continue
            pbox = box(xs0[ic], ys0[ir], xs1[ic], ys1[ir])
            if cell_geom.contains(pbox):
                exact[ir, ic] = weights[ir, ic]
            elif cell_geom.intersects(pbox):
                exact[ir, ic] = float(cell_geom.intersection(pbox).area)
    return slice(r0, r1), slice(c0, c1), exact


def _weighted_mean(values: np.ndarray, weights: np.ndarray) -> tuple[float, float]:
    total_w = float(np.sum(weights))
    if total_w <= 0.0:
        return float("nan"), 0.0
    val = float(np.sum(np.asarray(values, dtype="float64") * weights) / total_w)
    return val, total_w


def _aligned_multiple(lc_transform: Affine, thermal_transform: Affine) -> bool:
    """Check whether thermal pixels cleanly tile integer multiples of LC pixels."""
    lw, lh = float(lc_transform.a), float(-lc_transform.e)
    tw, th = float(thermal_transform.a), float(-thermal_transform.e)
    if lw <= 0 or lh <= 0 or tw <= 0 or th <= 0:
        return False
    return (
        abs((tw / lw) - round(tw / lw)) < 1e-9
        and abs((th / lh) - round(th / lh)) < 1e-9
        and abs(
            ((thermal_transform.c - lc_transform.c) / lw)
            - round((thermal_transform.c - lc_transform.c) / lw)
        )
        < 1e-9
        and abs(
            ((thermal_transform.f - lc_transform.f) / lh)
            - round((thermal_transform.f - lc_transform.f) / lh)
        )
        < 1e-9
    )


def _thermal_on_lc_window(
    rs_lc: slice,
    cs_lc: slice,
    lc_transform: Affine,
    thermal_transform: Affine,
    t_valid: np.ndarray,
    thermal_arrays: dict[str, np.ndarray],
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Project 30 m (or arbitrary) thermal validity & values onto the 10 m LC window.

    Returns `(t_frac_10m, projected_arrays)` where `t_frac_10m` is the exact fraction
    [0, 1] of each 10 m pixel covered by valid thermal support, and `projected_arrays`
    contains area-weighted thermal values over each 10 m pixel's valid thermal overlap.
    """
    h_lc = rs_lc.stop - rs_lc.start
    w_lc = cs_lc.stop - cs_lc.start
    t_shape = t_valid.shape
    t_w = float(thermal_transform.a)
    t_h = float(-thermal_transform.e)
    lc_w = float(lc_transform.a)
    lc_h = float(-lc_transform.e)

    if _aligned_multiple(lc_transform, thermal_transform):
        px_x = lc_transform.c + (np.arange(cs_lc.start, cs_lc.stop) + 0.5) * lc_w
        px_y = lc_transform.f - (np.arange(rs_lc.start, rs_lc.stop) + 0.5) * lc_h
        tc = np.floor((px_x - thermal_transform.c) / t_w).astype("int64")
        tr = np.floor((thermal_transform.f - px_y) / t_h).astype("int64")
        in_t = (
            (tr[:, None] >= 0)
            & (tr[:, None] < t_shape[0])
            & (tc[None, :] >= 0)
            & (tc[None, :] < t_shape[1])
        )
        tr_safe = np.clip(tr[:, None], 0, t_shape[0] - 1)
        tc_safe = np.clip(tc[None, :], 0, t_shape[1] - 1)
        t_frac = np.where(in_t & t_valid[tr_safe, tc_safe], 1.0, 0.0)
        proj = {
            k: np.where(t_frac > 0.0, arr[tr_safe, tc_safe].astype("float64"), 0.0)
            for k, arr in thermal_arrays.items()
        }
        return t_frac, proj

    # General exact sub-pixel overlap for non-aligned or non-multiple thermal resolutions
    lx0 = lc_transform.c + np.arange(cs_lc.start, cs_lc.stop, dtype="float64") * lc_w
    lx1 = lx0 + lc_w
    ly1 = lc_transform.f - np.arange(rs_lc.start, rs_lc.stop, dtype="float64") * lc_h
    ly0 = ly1 - lc_h
    lc_area = lc_w * lc_h

    t_frac = np.zeros((h_lc, w_lc), dtype="float64")
    proj = {k: np.zeros((h_lc, w_lc), dtype="float64") for k in thermal_arrays}
    for ir in range(h_lc):
        r_start = max(0, math.floor((thermal_transform.f - ly1[ir]) / t_h))
        r_stop = min(t_shape[0], math.ceil((thermal_transform.f - ly0[ir]) / t_h))
        if r_start >= r_stop:
            continue
        ty1 = thermal_transform.f - np.arange(r_start, r_stop, dtype="float64") * t_h
        ty0 = ty1 - t_h
        wy = np.maximum(0.0, np.minimum(ty1, ly1[ir]) - np.maximum(ty0, ly0[ir]))
        for ic in range(w_lc):
            c_start = max(0, math.floor((lx0[ic] - thermal_transform.c) / t_w))
            c_stop = min(t_shape[1], math.ceil((lx1[ic] - thermal_transform.c) / t_w))
            if c_start >= c_stop:
                continue
            tx0 = thermal_transform.c + np.arange(c_start, c_stop, dtype="float64") * t_w
            tx1 = tx0 + t_w
            wx = np.maximum(0.0, np.minimum(tx1, lx1[ic]) - np.maximum(tx0, lx0[ic]))
            ov = wy[:, None] * wx[None, :]
            v_ov = np.where(t_valid[r_start:r_stop, c_start:c_stop], ov, 0.0)
            valid_area = float(np.sum(v_ov))
            if valid_area > 0.0:
                t_frac[ir, ic] = min(1.0, valid_area / lc_area)
                for k, arr in thermal_arrays.items():
                    proj[k][ir, ic] = float(
                        np.sum(arr[r_start:r_stop, c_start:c_stop].astype("float64") * v_ov)
                        / valid_area
                    )
    return t_frac, proj


def aggregate_to_500m(
    grid: gpd.GeoDataFrame,
    *,
    thermal_transform: Affine,
    lst_2019: np.ndarray,
    lst_2024: np.ndarray,
    anomaly_2019: np.ndarray,
    anomaly_2024: np.ndarray,
    raw_diff: np.ndarray,
    anomaly_diff: np.ndarray,
    obs_2019: np.ndarray,
    obs_2024: np.ndarray,
    thermal_common_mask: np.ndarray,
    lc_transform: Affine,
    ae_2019: np.ndarray,
    ae_2024: np.ndarray,
    s2_2019: np.ndarray,
    s2_2024: np.ndarray,
    lc_common_mask: np.ndarray,
    embedding_angle: np.ndarray,
    embedding_valid_mask: np.ndarray,
    min_clipped_fraction: float = 0.50,
    min_joint_coverage: float = 0.70,
    nodata: float = NODATA_FLOAT,
) -> gpd.GeoDataFrame:
    """Aggregate 30 m thermal and 10 m land-cover/embedding layers onto clipped 500 m cells.

    All primary metrics are computed strictly over the exact within-cell common joint support
    (2019 thermal & 2024 thermal & 2019/2024 AE LC & 2019/2024 S2 LC & embedding angle &
    clipped BBMP cell polygon).
    """
    t_shape = lst_2019.shape
    lc_shape = ae_2019.shape
    if embedding_angle.shape != lc_shape:
        raise ValueError("embedding_angle must match the 10 m land-cover grid shape")

    t_valid = (
        np.asarray(thermal_common_mask, dtype=bool)
        & np.isfinite(lst_2019)
        & (lst_2019 != nodata)
        & np.isfinite(lst_2024)
        & (lst_2024 != nodata)
        & np.isfinite(anomaly_2019)
        & (anomaly_2019 != nodata)
        & np.isfinite(anomaly_2024)
        & (anomaly_2024 != nodata)
        & np.isfinite(raw_diff)
        & (raw_diff != nodata)
        & np.isfinite(anomaly_diff)
        & (anomaly_diff != nodata)
    )
    lc_valid = (
        np.asarray(lc_common_mask, dtype=bool)
        & (ae_2019 > 0)
        & (ae_2024 > 0)
        & (s2_2019 > 0)
        & (s2_2024 > 0)
    )
    emb_valid = (
        np.asarray(embedding_valid_mask, dtype=bool)
        & np.isfinite(embedding_angle)
        & (embedding_angle != nodata)
    )
    lc_and_emb_valid = lc_valid & emb_valid

    thermal_arrays = {
        "lst_2019_c": lst_2019,
        "lst_2024_c": lst_2024,
        "anomaly_2019_c": anomaly_2019,
        "anomaly_2024_c": anomaly_2024,
        "raw_lst_diff_c": raw_diff,
        "anomaly_diff_c": anomaly_diff,
        "obs_count_2019": obs_2019,
        "obs_count_2024": obs_2024,
    }

    rows: list[dict] = []
    for row in grid.itertuples():
        geom = row.geometry
        clipped_area = float(row.clipped_area_m2)
        clipped_frac = float(row.clipped_fraction)
        is_full = abs(clipped_frac - 1.0) < 1e-9

        rs_t, cs_t, w_t = _pixel_overlap_weights(
            geom, geom.bounds, thermal_transform, t_shape, is_full_box=is_full
        )
        rs_lc, cs_lc, w_lc = _pixel_overlap_weights(
            geom, geom.bounds, lc_transform, lc_shape, is_full_box=is_full
        )

        t_area = float(np.sum(np.where(t_valid[rs_t, cs_t], w_t, 0.0))) if w_t.size else 0.0
        lc_area = float(np.sum(np.where(lc_valid[rs_lc, cs_lc], w_lc, 0.0))) if w_lc.size else 0.0
        emb_area = float(np.sum(np.where(emb_valid[rs_lc, cs_lc], w_lc, 0.0))) if w_lc.size else 0.0

        t_cov = min(1.0, t_area / clipped_area) if clipped_area > 0 else 0.0
        lc_cov = min(1.0, lc_area / clipped_area) if clipped_area > 0 else 0.0
        emb_cov = min(1.0, emb_area / clipped_area) if clipped_area > 0 else 0.0

        if w_t.size > 0 and w_lc.size > 0:
            t_frac_10m, t_proj = _thermal_on_lc_window(
                rs_lc, cs_lc, lc_transform, thermal_transform, t_valid, thermal_arrays
            )
            joint_weights = w_lc * np.where(lc_and_emb_valid[rs_lc, cs_lc], t_frac_10m, 0.0)
            joint_area = float(np.sum(joint_weights))
            joint_cov = min(1.0, joint_area / clipped_area) if clipped_area > 0 else 0.0
        else:
            joint_weights = np.zeros((0, 0), dtype="float64")
            t_proj = {}
            joint_area = 0.0
            joint_cov = 0.0

        if clipped_frac < min_clipped_fraction:
            eligible = False
            reason = "sliver_below_50pct"
        elif joint_cov < min_joint_coverage:
            eligible = False
            reason = "joint_coverage_below_70pct"
        else:
            eligible = True
            reason = "eligible"

        rec = {
            "grid_id": row.grid_id,
            "grid_col": int(row.grid_col),
            "grid_north": int(row.grid_north),
            "nominal_area_m2": float(row.nominal_area_m2),
            "clipped_area_m2": clipped_area,
            "clipped_fraction": clipped_frac,
            "thermal_area_m2": t_area,
            "lc_area_m2": lc_area,
            "embedding_area_m2": emb_area,
            "joint_support_area_m2": joint_area,
            "thermal_coverage": t_cov,
            "lc_coverage": lc_cov,
            "embedding_coverage": emb_cov,
            "joint_coverage": joint_cov,
            "eligible": eligible,
            "exclusion_reason": reason,
        }

        if eligible and joint_area > 0.0:
            ae19 = ae_2019[rs_lc, cs_lc]
            ae24 = ae_2024[rs_lc, cs_lc]
            s219 = s2_2019[rs_lc, cs_lc]
            s224 = s2_2024[rs_lc, cs_lc]

            rec["ae_built_2019"] = _weighted_mean(ae19 == 1, joint_weights)[0]
            rec["ae_built_2024"] = _weighted_mean(ae24 == 1, joint_weights)[0]
            rec["ae_built_delta"] = rec["ae_built_2024"] - rec["ae_built_2019"]
            rec["ae_built_gain"] = _weighted_mean((ae19 != 1) & (ae24 == 1), joint_weights)[0]
            rec["ae_built_loss"] = _weighted_mean((ae19 == 1) & (ae24 != 1), joint_weights)[0]
            rec["ae_veg_2019"] = _weighted_mean(ae19 == 2, joint_weights)[0]
            rec["ae_veg_2024"] = _weighted_mean(ae24 == 2, joint_weights)[0]
            rec["ae_veg_delta"] = rec["ae_veg_2024"] - rec["ae_veg_2019"]

            rec["s2_built_2019"] = _weighted_mean(s219 == 1, joint_weights)[0]
            rec["s2_built_2024"] = _weighted_mean(s224 == 1, joint_weights)[0]
            rec["s2_built_delta"] = rec["s2_built_2024"] - rec["s2_built_2019"]
            rec["s2_built_gain"] = _weighted_mean((s219 != 1) & (s224 == 1), joint_weights)[0]
            rec["s2_built_loss"] = _weighted_mean((s219 == 1) & (s224 != 1), joint_weights)[0]
            rec["s2_veg_2019"] = _weighted_mean(s219 == 2, joint_weights)[0]
            rec["s2_veg_2024"] = _weighted_mean(s224 == 2, joint_weights)[0]
            rec["s2_veg_delta"] = rec["s2_veg_2024"] - rec["s2_veg_2019"]

            rec["mean_embedding_angle"] = _weighted_mean(
                embedding_angle[rs_lc, cs_lc], joint_weights
            )[0]

            for tkey in (
                "lst_2019_c",
                "lst_2024_c",
                "anomaly_2019_c",
                "anomaly_2024_c",
                "raw_lst_diff_c",
                "anomaly_diff_c",
                "obs_count_2019",
                "obs_count_2024",
            ):
                rec[tkey] = _weighted_mean(t_proj[tkey], joint_weights)[0]
        else:
            for col_name in PRIMARY_METRIC_COLS:
                rec[col_name] = float("nan")
        rows.append(rec)

    return gpd.GeoDataFrame(rows, geometry=list(grid.geometry), crs=grid.crs)


def save_grid_outputs(
    gdf: gpd.GeoDataFrame,
    *,
    gpkg_path: Path,
    csv_path: Path,
    parquet_path: Path,
    layer_name: str = "grid_500m_thermal",
) -> None:
    """Persist the 500 m grid to GeoPackage, CSV, and Parquet."""
    gpkg_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_gpkg = gpkg_path.with_suffix(".partial.gpkg")
    tmp_gpkg.unlink(missing_ok=True)
    gdf.to_file(tmp_gpkg, layer=layer_name, driver="GPKG", engine="pyogrio")
    check = gpd.read_file(tmp_gpkg, layer=layer_name)
    if len(check) != len(gdf) or check.crs is None or check.crs.to_epsg() != 32643:
        raise ValueError("GeoPackage validation failed after write")
    tmp_gpkg.replace(gpkg_path)

    tabular = pd.DataFrame(gdf.drop(columns=["geometry"]))
    tabular.to_csv(csv_path, index=False)
    tabular.to_parquet(parquet_path, index=False)
