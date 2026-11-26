"""Aligned 500 m clipped analysis grid and area-weighted raster aggregation."""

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


def _weighted_mean(
    values: np.ndarray, valid: np.ndarray, weights: np.ndarray
) -> tuple[float, float]:
    w = np.where(valid, weights, 0.0)
    total_w = float(np.sum(w))
    if total_w <= 0.0:
        return float("nan"), 0.0
    val = float(np.sum(np.where(valid, values, 0.0) * w) / total_w)
    return val, total_w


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
    """Aggregate 30 m thermal and 10 m land-cover/embedding layers onto clipped 500 m cells."""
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

        tv_sub = t_valid[rs_t, cs_t]
        lcv_sub = lc_valid[rs_lc, cs_lc]
        embv_sub = emb_valid[rs_lc, cs_lc]

        _, t_area = _weighted_mean(np.ones_like(w_t), tv_sub, w_t)
        _, lc_area = _weighted_mean(np.ones_like(w_lc), lcv_sub, w_lc)
        _, emb_area = _weighted_mean(np.ones_like(w_lc), embv_sub, w_lc)

        t_cov = min(1.0, t_area / clipped_area) if clipped_area > 0 else 0.0
        lc_cov = min(1.0, lc_area / clipped_area) if clipped_area > 0 else 0.0
        emb_cov = min(1.0, emb_area / clipped_area) if clipped_area > 0 else 0.0

        # Joint valid support: area where 10 m LC+embedding are valid AND overlapping 30 m thermal is valid.
        if w_t.size > 0 and w_lc.size > 0:
            # Map each 10 m pixel center in the window to its 30 m thermal pixel validity.
            px_x = lc_transform.c + (np.arange(cs_lc.start, cs_lc.stop) + 0.5) * lc_transform.a
            px_y = lc_transform.f + (np.arange(rs_lc.start, rs_lc.stop) + 0.5) * lc_transform.e
            tc = np.floor((px_x - thermal_transform.c) / thermal_transform.a).astype("int64")
            tr = np.floor((thermal_transform.f - px_y) / (-thermal_transform.e)).astype("int64")
            in_t = (
                (tr[:, None] >= 0)
                & (tr[:, None] < t_shape[0])
                & (tc[None, :] >= 0)
                & (tc[None, :] < t_shape[1])
            )
            tr_safe = np.clip(tr[:, None], 0, t_shape[0] - 1)
            tc_safe = np.clip(tc[None, :], 0, t_shape[1] - 1)
            t_at_10m = in_t & t_valid[tr_safe, tc_safe]
            joint_sub = lc_and_emb_valid[rs_lc, cs_lc] & t_at_10m
            _, joint_area = _weighted_mean(np.ones_like(w_lc), joint_sub, w_lc)
            joint_cov = min(1.0, joint_area / clipped_area) if clipped_area > 0 else 0.0
        else:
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
            "thermal_coverage": t_cov,
            "lc_coverage": lc_cov,
            "embedding_coverage": emb_cov,
            "joint_coverage": joint_cov,
            "eligible": eligible,
            "exclusion_reason": reason,
        }

        if eligible:
            ae19 = ae_2019[rs_lc, cs_lc]
            ae24 = ae_2024[rs_lc, cs_lc]
            s219 = s2_2019[rs_lc, cs_lc]
            s224 = s2_2024[rs_lc, cs_lc]

            rec["ae_built_2019"] = _weighted_mean(ae19 == 1, lcv_sub, w_lc)[0]
            rec["ae_built_2024"] = _weighted_mean(ae24 == 1, lcv_sub, w_lc)[0]
            rec["ae_built_delta"] = rec["ae_built_2024"] - rec["ae_built_2019"]
            rec["ae_built_gain"] = _weighted_mean((ae19 != 1) & (ae24 == 1), lcv_sub, w_lc)[0]
            rec["ae_built_loss"] = _weighted_mean((ae19 == 1) & (ae24 != 1), lcv_sub, w_lc)[0]
            rec["ae_veg_2019"] = _weighted_mean(ae19 == 2, lcv_sub, w_lc)[0]
            rec["ae_veg_2024"] = _weighted_mean(ae24 == 2, lcv_sub, w_lc)[0]
            rec["ae_veg_delta"] = rec["ae_veg_2024"] - rec["ae_veg_2019"]

            rec["s2_built_2019"] = _weighted_mean(s219 == 1, lcv_sub, w_lc)[0]
            rec["s2_built_2024"] = _weighted_mean(s224 == 1, lcv_sub, w_lc)[0]
            rec["s2_built_delta"] = rec["s2_built_2024"] - rec["s2_built_2019"]
            rec["s2_built_gain"] = _weighted_mean((s219 != 1) & (s224 == 1), lcv_sub, w_lc)[0]
            rec["s2_built_loss"] = _weighted_mean((s219 == 1) & (s224 != 1), lcv_sub, w_lc)[0]
            rec["s2_veg_2019"] = _weighted_mean(s219 == 2, lcv_sub, w_lc)[0]
            rec["s2_veg_2024"] = _weighted_mean(s224 == 2, lcv_sub, w_lc)[0]
            rec["s2_veg_delta"] = rec["s2_veg_2024"] - rec["s2_veg_2019"]

            rec["mean_embedding_angle"] = _weighted_mean(
                embedding_angle[rs_lc, cs_lc], embv_sub, w_lc
            )[0]

            rec["lst_2019_c"] = _weighted_mean(lst_2019[rs_t, cs_t], tv_sub, w_t)[0]
            rec["lst_2024_c"] = _weighted_mean(lst_2024[rs_t, cs_t], tv_sub, w_t)[0]
            rec["anomaly_2019_c"] = _weighted_mean(anomaly_2019[rs_t, cs_t], tv_sub, w_t)[0]
            rec["anomaly_2024_c"] = _weighted_mean(anomaly_2024[rs_t, cs_t], tv_sub, w_t)[0]
            rec["raw_lst_diff_c"] = _weighted_mean(raw_diff[rs_t, cs_t], tv_sub, w_t)[0]
            rec["anomaly_diff_c"] = _weighted_mean(anomaly_diff[rs_t, cs_t], tv_sub, w_t)[0]
            rec["obs_count_2019"] = _weighted_mean(obs_2019[rs_t, cs_t], tv_sub, w_t)[0]
            rec["obs_count_2024"] = _weighted_mean(obs_2024[rs_t, cs_t], tv_sub, w_t)[0]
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
