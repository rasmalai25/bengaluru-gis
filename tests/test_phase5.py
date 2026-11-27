"""Deterministic unit and integration tests for Phase 5 thermal and spatial statistics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import rasterio
from affine import Affine
from shapely.geometry import box

from bengaluru_gis.config import load_settings
from bengaluru_gis.phase5.common import run_dir
from bengaluru_gis.phase5.pipeline import run_associations_stage, run_spatial_statistics_stage
from bengaluru_gis.spatial_statistics import (
    assign_block_ids,
    benjamini_yekutieli,
    build_grid_weights,
    global_morans_i,
    local_getis_ord_gi_star,
    pearson_spearman,
    spatial_block_bootstrap,
)
from bengaluru_gis.thermal import (
    aggregate_to_500m,
    build_clipped_500m_grid,
    compute_common_support_and_anomalies,
    deduplicate_by_date,
    qa_mask_components,
    st_b10_to_celsius,
    temporal_median_lst,
    write_float_geotiff,
)
from bengaluru_gis.thermal.grid import save_grid_outputs


def test_st_b10_to_celsius_and_implausible_rejection():
    dn = np.array([[45000.0, 0.0], [np.nan, 100000.0]], dtype="float64")
    c, mask = st_b10_to_celsius(dn)
    expected = 45000.0 * 0.00341802 + 149.0 - 273.15
    assert bool(mask[0, 0]) is True
    assert float(c[0, 0]) == pytest.approx(expected, abs=1e-4)
    assert bool(mask[0, 1]) is False
    assert bool(mask[1, 0]) is False
    assert bool(mask[1, 1]) is False  # > 90 C rejected


def test_qa_mask_components_rejects_bits_0_to_5_and_preserves_water():
    # 8 pixels: 0=clear, 1..6=bits 0..5, 7=water bit (bit 7 = 128)
    qp = np.array([0, 1, 2, 4, 8, 16, 32, 128], dtype="int32")
    qr = np.zeros(8, dtype="int32")
    sq = np.full(8, 150, dtype="int32")  # 1.5 K <= 3.0 K
    sc = np.full(8, 200, dtype="int32")  # 2.0 km >= 1.0 km
    st = np.full(8, 45000, dtype="float64")

    res = qa_mask_components(qp, qr, sq, sc, st)
    assert res.valid.tolist() == [True, False, False, False, False, False, False, True]
    assert res.counts["rejected_qa_pixel"] == 6
    assert res.counts["valid_pixels"] == 2

    # Test radsat, st_qa > 3 K, st_cdist < 1 km individually
    res_rad = qa_mask_components(
        np.zeros(2, dtype="int32"),
        np.array([0, 1], dtype="int32"),
        np.full(2, 100),
        np.full(2, 200),
        np.full(2, 45000),
    )
    assert res_rad.valid.tolist() == [True, False]
    assert res_rad.counts["rejected_qa_radsat"] == 1

    res_qa = qa_mask_components(
        np.zeros(2, dtype="int32"),
        np.zeros(2, dtype="int32"),
        np.array([300, 301]),  # 3.00 K passes, 3.01 K fails
        np.full(2, 200),
        np.full(2, 45000),
    )
    assert res_qa.valid.tolist() == [True, False]
    assert res_qa.counts["rejected_st_qa"] == 1

    res_cd = qa_mask_components(
        np.zeros(2, dtype="int32"),
        np.zeros(2, dtype="int32"),
        np.full(2, 100),
        np.array([100, 99]),  # 1.00 km passes, 0.99 km fails
        np.full(2, 45000),
    )
    assert res_cd.valid.tolist() == [True, False]
    assert res_cd.counts["rejected_st_cdist"] == 1


def test_deduplicate_by_date_and_temporal_median_min_3_dates():
    dates = ["2024-03-10", "2024-03-10", "2024-04-01", "2024-05-01"]
    a1 = np.array([[30.0, 31.0]], dtype="float32")
    a2 = np.array([[30.0, 99.0]], dtype="float32")  # duplicate date, pixel 0 already valid
    a3 = np.array([[32.0, 33.0]], dtype="float32")
    a4 = np.array([[34.0, -9999.0]], dtype="float32")
    m1 = np.array([[True, True]])
    m2 = np.array([[True, True]])
    m3 = np.array([[True, True]])
    m4 = np.array([[True, False]])

    udates, arrs, masks = deduplicate_by_date(dates, [a1, a2, a3, a4], [m1, m2, m3, m4])
    assert udates == ["2024-03-10", "2024-04-01", "2024-05-01"]
    med, obs_count, valid = temporal_median_lst(arrs, masks, min_dates=3)
    assert obs_count.tolist() == [[3, 2]]
    assert valid.tolist() == [[True, False]]
    assert float(med[0, 0]) == pytest.approx(32.0, abs=1e-5)
    assert float(med[0, 1]) == -9999.0


def test_common_support_and_anomaly_identity():
    t19 = np.array([[30.0, 32.0], [34.0, -9999.0]], dtype="float32")
    v19 = np.array([[True, True], [True, False]])
    t24 = np.array([[33.0, -9999.0], [37.0, 35.0]], dtype="float32")
    v24 = np.array([[True, False], [True, True]])

    res = compute_common_support_and_anomalies(t19, v19, t24, v24)
    assert res.valid_pixels == 2
    assert res.mu_2019 == pytest.approx(32.0, abs=1e-5)
    assert res.mu_2024 == pytest.approx(35.0, abs=1e-5)
    assert res.identity_max_abs_error < 1e-5


def test_500m_grid_slivers_joint_coverage_and_geotiff_reopen(tmp_path):
    # Polygon covers full cell (0, 0) [0..500, 0..500] and a 20% sliver in cell (1, 0) [500..600, 0..500]
    poly = box(0, 0, 600, 500)
    grid = build_clipped_500m_grid(poly, origin_xy=(0, 0), grid_m=500, min_clipped_fraction=0.50)
    assert len(grid) == 2
    assert grid["clipped_fraction"].tolist() == pytest.approx([1.0, 0.2], abs=1e-6)
    assert grid["sliver_excluded"].tolist() == [False, True]

    # 30 m thermal raster covering [0..600, 0..500] -> 17 rows x 20 cols
    t_transform = Affine(30.0, 0.0, 0.0, 0.0, -30.0, 510.0)
    t_shape = (17, 20)
    lst19 = np.full(t_shape, 31.0, dtype="float32")
    lst24 = np.full(t_shape, 33.0, dtype="float32")
    obs = np.full(t_shape, 5, dtype="int16")
    t_mask = np.ones(t_shape, dtype=bool)
    common = compute_common_support_and_anomalies(lst19, t_mask, lst24, t_mask)

    # 10 m LC/embedding raster covering [0..600, 0..500] -> 50 rows x 60 cols
    lc_transform = Affine(10.0, 0.0, 0.0, 0.0, -10.0, 500.0)
    lc_shape = (50, 60)
    ae19 = np.full(lc_shape, 2, dtype="uint8")
    ae24 = np.full(lc_shape, 1, dtype="uint8")  # all vegetation -> built-up
    s219 = np.full(lc_shape, 2, dtype="uint8")
    s224 = np.full(lc_shape, 1, dtype="uint8")
    lc_mask = np.ones(lc_shape, dtype=bool)
    angle = np.full(lc_shape, 0.45, dtype="float32")

    out_gdf = aggregate_to_500m(
        grid,
        thermal_transform=t_transform,
        lst_2019=lst19,
        lst_2024=lst24,
        anomaly_2019=common.anomaly_2019,
        anomaly_2024=common.anomaly_2024,
        raw_diff=common.raw_diff,
        anomaly_diff=common.anomaly_diff,
        obs_2019=obs,
        obs_2024=obs,
        thermal_common_mask=common.common_mask,
        lc_transform=lc_transform,
        ae_2019=ae19,
        ae_2024=ae24,
        s2_2019=s219,
        s2_2024=s224,
        lc_common_mask=lc_mask,
        embedding_angle=angle,
        embedding_valid_mask=lc_mask,
    )
    assert out_gdf.loc[0, "eligible"] == True  # noqa: E712
    assert out_gdf.loc[0, "exclusion_reason"] == "eligible"
    assert out_gdf.loc[0, "ae_built_gain"] == pytest.approx(1.0, abs=1e-6)
    assert out_gdf.loc[0, "mean_embedding_angle"] == pytest.approx(0.45, abs=1e-5)
    assert out_gdf.loc[0, "raw_lst_diff_c"] == pytest.approx(2.0, abs=1e-5)

    assert out_gdf.loc[1, "eligible"] == False  # noqa: E712
    assert out_gdf.loc[1, "exclusion_reason"] == "sliver_below_50pct"
    assert np.isnan(out_gdf.loc[1, "ae_built_gain"])

    tif_path = write_float_geotiff(tmp_path / "lst19.tif", lst19, t_transform, description="LST_C")
    with rasterio.open(tif_path) as src:
        assert src.crs.to_epsg() == 32643
        assert src.nodata == -9999.0
        assert src.read(1).shape == t_shape


def test_associations_and_bootstrap_determinism():
    df = pd.DataFrame(
        {
            "grid_col": [0, 0, 1, 1, 4, 4, 5, 5, 8, 8, 9, 9],
            "grid_north": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
            "x": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2],
            "y": [1.0, 1.2, 1.1, 1.4, 1.5, 1.7, 1.8, 2.0, 2.1, 2.3, 2.4, 2.5],
        }
    )
    df["block_2km"] = assign_block_ids(df["grid_col"], df["grid_north"], block_m=2000)

    const = pearson_spearman(np.ones(5), np.arange(5, dtype="float64"))
    assert np.isnan(const["pearson_r"])

    b1 = spatial_block_bootstrap(df, "x", "y", block_col="block_2km", n_boot=50, seed=3703)
    b2 = spatial_block_bootstrap(df, "x", "y", block_col="block_2km", n_boot=50, seed=3703)
    assert b1["pearson_r"] == pytest.approx(b2["pearson_r"], abs=1e-12)
    assert b1["pearson_ci_low"] == pytest.approx(b2["pearson_ci_low"], abs=1e-12)
    assert b1["effective_reps"] > 0


def test_weights_moran_gi_star_and_by_fdr():
    # 4x4 grid with high cluster in top-left and low cluster in bottom-right + 1 island
    cols = [c for c in range(4) for _ in range(4)] + [10]
    norths = [r for _ in range(4) for r in range(4)] + [10]
    vals = np.array(
        [
            10.0,
            9.5,
            2.0,
            1.5,
            9.0,
            8.5,
            2.5,
            1.0,
            2.0,
            2.5,
            -8.0,
            -9.0,
            1.5,
            1.0,
            -9.5,
            -10.0,
            0.0,
        ]
    )
    wq = build_grid_weights(cols, norths, adjacency="queen", row_standardize=True)
    wr = build_grid_weights(cols, norths, adjacency="rook", row_standardize=True)
    assert wq.islands == 1
    assert wq.s0 > wr.s0

    m1 = global_morans_i(vals, wq, permutations=199, seed=2703)
    m2 = global_morans_i(vals, wq, permutations=199, seed=2703)
    assert m1["morans_i"] > 0.3
    assert m1["p_value"] < 0.05
    assert m1["p_value"] == m2["p_value"]

    wgi = build_grid_weights(
        cols, norths, adjacency="queen", row_standardize=False, include_self=True
    )
    gi = local_getis_ord_gi_star(vals, wgi, permutations=199, seed=2703, fdr_q=0.05)
    assert gi["isolate"][-1] == True  # noqa: E712
    assert gi["p_value"][-1] == 1.0
    assert gi["n_comparisons"] == 17

    q_vals, sig = benjamini_yekutieli([0.0001, 0.001, 0.5, 0.8], q=0.05)
    assert q_vals[0] <= q_vals[1] <= q_vals[2] <= q_vals[3]
    assert bool(sig[0]) is True
    assert bool(sig[3]) is False


def test_end_to_end_synthetic_stages_and_hash_invalidation(tmp_path):
    settings = load_settings(Path(__file__).resolve().parents[1])
    # Build synthetic grid files inside tmp_path
    g_root = tmp_path / "data/interim/phase5/synthetic_grid"
    g_root.mkdir(parents=True, exist_ok=True)
    poly = box(0, 0, 2000, 2000)
    grid = build_clipped_500m_grid(poly, origin_xy=(0, 0), grid_m=500)
    rng = np.random.default_rng(42)
    grid["eligible"] = True
    grid["exclusion_reason"] = "eligible"
    grid["ae_built_delta"] = rng.normal(0.05, 0.02, len(grid))
    grid["s2_built_delta"] = rng.normal(0.06, 0.03, len(grid))
    grid["ae_veg_delta"] = -grid["ae_built_delta"]
    grid["s2_veg_delta"] = -grid["s2_built_delta"]
    grid["ae_built_gain"] = np.maximum(0.0, grid["ae_built_delta"])
    grid["s2_built_gain"] = np.maximum(0.0, grid["s2_built_delta"])
    grid["ae_built_loss"] = 0.01
    grid["mean_embedding_angle"] = 0.2 + 1.5 * grid["ae_built_delta"]
    grid["lst_2024_c"] = 33.0 + 4.0 * grid["ae_built_delta"]
    grid["raw_lst_diff_c"] = 1.5 + 8.0 * grid["ae_built_delta"]
    grid["anomaly_diff_c"] = grid["raw_lst_diff_c"] - 1.5

    gpkg_path = g_root / "grid.gpkg"
    csv_path = g_root / "grid.csv"
    pq_path = g_root / "grid.parquet"
    save_grid_outputs(grid, gpkg_path=gpkg_path, csv_path=csv_path, parquet_path=pq_path)

    # Verify input-hash invalidation via run_dir
    d1 = run_dir(settings, "assoc_test", [csv_path])
    csv_path.write_text(csv_path.read_text("utf-8") + "\n", encoding="utf-8")
    d2 = run_dir(settings, "assoc_test", [csv_path])
    assert d1 != d2

    # Run associations & spatial stats on synthetic grid under temporary settings root
    import json
    from dataclasses import replace

    from bengaluru_gis.phase5.common import finish_stage, verify_stage

    tmp_settings = replace(settings, root=tmp_path)
    tmp_settings.init_paths()
    (tmp_path / "configs").mkdir(exist_ok=True)
    (tmp_path / "configs/phase5_thermal_v1.json").write_text(
        settings.local("configs/phase5_thermal_v1.json").read_text("utf-8"),
        encoding="utf-8",
    )
    cfg = json.loads((tmp_path / "configs/phase5_thermal_v1.json").read_text("utf-8"))
    cfg["associations"]["bootstrap_repetitions"] = 25
    cfg["spatial_statistics"]["permutations"] = 49
    (tmp_path / "configs/phase5_thermal_v1.json").write_text(json.dumps(cfg), encoding="utf-8")

    g_manifest = finish_stage(
        tmp_settings,
        g_root,
        "grid_v2",
        [],
        [gpkg_path, csv_path, pq_path],
        {"run": g_root.name, "total_cells": len(grid)},
        data_status="synthetic_test",
    )

    assoc_manifest = run_associations_stage(
        tmp_settings, csv_path, upstream_manifest=g_manifest, data_status="synthetic_test"
    )
    assert assoc_manifest.is_file()
    assoc_doc = verify_stage(tmp_settings, assoc_manifest, "associations_v2")
    assert assoc_doc["data_status"] == "synthetic_test"

    sp_manifest = run_spatial_statistics_stage(
        tmp_settings, gpkg_path, upstream_manifest=g_manifest, data_status="synthetic_test"
    )
    assert sp_manifest.is_file()
    sp_doc = verify_stage(tmp_settings, sp_manifest, "spatial_stats_v2")
    assert sp_doc["data_status"] == "synthetic_test"


def test_common_support_72pct_fixture_zero_outside_thermal():
    # Single 500x500 m cell [0..500, 0..500]
    poly = box(0, 0, 500, 500)
    grid = build_clipped_500m_grid(poly, origin_xy=(0, 0), grid_m=500, min_clipped_fraction=0.50)

    # 10 m thermal & LC rasters (50x50) so boundary is exact: top 36 rows (72%) valid thermal,
    # bottom 14 rows (28%) invalid thermal. Built-up change & angle exist ONLY in bottom 14 rows.
    tx = Affine(10.0, 0.0, 0.0, 0.0, -10.0, 500.0)
    shape = (50, 50)
    t_mask = np.zeros(shape, dtype=bool)
    t_mask[:36, :] = True  # 72% valid thermal
    lst19 = np.where(t_mask, 32.0, -9999.0).astype("float32")
    lst24 = np.where(t_mask, 34.0, -9999.0).astype("float32")
    obs = np.where(t_mask, 4, 0).astype("int16")
    common = compute_common_support_and_anomalies(lst19, t_mask, lst24, t_mask)

    ae19 = np.full(shape, 2, dtype="uint8")
    ae24 = np.full(shape, 2, dtype="uint8")
    ae24[36:, :] = 1  # built-up gain ONLY outside valid thermal support
    s219 = np.full(shape, 2, dtype="uint8")
    s224 = np.full(shape, 2, dtype="uint8")
    s224[36:, :] = 1
    lc_mask = np.ones(shape, dtype=bool)
    angle = np.zeros(shape, dtype="float32")
    angle[36:, :] = 1.0  # 0.28 rad overall if averaged without joint support!

    out_gdf = aggregate_to_500m(
        grid,
        thermal_transform=tx,
        lst_2019=lst19,
        lst_2024=lst24,
        anomaly_2019=common.anomaly_2019,
        anomaly_2024=common.anomaly_2024,
        raw_diff=common.raw_diff,
        anomaly_diff=common.anomaly_diff,
        obs_2019=obs,
        obs_2024=obs,
        thermal_common_mask=common.common_mask,
        lc_transform=tx,
        ae_2019=ae19,
        ae_2024=ae24,
        s2_2019=s219,
        s2_2024=s224,
        lc_common_mask=lc_mask,
        embedding_angle=angle,
        embedding_valid_mask=lc_mask,
    )
    assert bool(out_gdf.loc[0, "eligible"]) is True
    assert out_gdf.loc[0, "joint_coverage"] == pytest.approx(0.72, abs=1e-6)
    assert out_gdf.loc[0, "ae_built_delta"] == pytest.approx(0.0, abs=1e-9)
    assert out_gdf.loc[0, "s2_built_delta"] == pytest.approx(0.0, abs=1e-9)
    assert out_gdf.loc[0, "mean_embedding_angle"] == pytest.approx(0.0, abs=1e-9)
    assert out_gdf.loc[0, "joint_support_area_m2"] == pytest.approx(0.72 * 250000.0, abs=1e-3)


def test_different_resolution_and_partial_cell_conservation():
    # Partial cell [0..400, 0..500] = 80% of 500x500 cell (200,000 m2)
    poly = box(0, 0, 400, 500)
    grid = build_clipped_500m_grid(poly, origin_xy=(0, 0), grid_m=500, min_clipped_fraction=0.50)

    # 25 m thermal raster (20x20), top 16 rows valid; 10 m LC raster (50x50), left 40 cols valid
    t_tx = Affine(25.0, 0.0, 0.0, 0.0, -25.0, 500.0)
    t_mask = np.zeros((20, 20), dtype=bool)
    t_mask[:16, :] = True  # 80% of y=[100..500]
    lst19 = np.where(t_mask, 30.0, -9999.0).astype("float32")
    lst24 = np.where(t_mask, 33.0, -9999.0).astype("float32")
    obs = np.where(t_mask, 5, 0).astype("int16")
    com = compute_common_support_and_anomalies(lst19, t_mask, lst24, t_mask)

    lc_tx = Affine(10.0, 0.0, 0.0, 0.0, -10.0, 500.0)
    ae19 = np.full((50, 50), 2, dtype="uint8")
    ae24 = np.full((50, 50), 1, dtype="uint8")
    s219 = np.full((50, 50), 2, dtype="uint8")
    s224 = np.full((50, 50), 2, dtype="uint8")
    lc_mask = np.ones((50, 50), dtype=bool)
    angle = np.full((50, 50), 0.5, dtype="float32")

    out_gdf = aggregate_to_500m(
        grid,
        thermal_transform=t_tx,
        lst_2019=lst19,
        lst_2024=lst24,
        anomaly_2019=com.anomaly_2019,
        anomaly_2024=com.anomaly_2024,
        raw_diff=com.raw_diff,
        anomaly_diff=com.anomaly_diff,
        obs_2019=obs,
        obs_2024=obs,
        thermal_common_mask=com.common_mask,
        lc_transform=lc_tx,
        ae_2019=ae19,
        ae_2024=ae24,
        s2_2019=s219,
        s2_2024=s224,
        lc_common_mask=lc_mask,
        embedding_angle=angle,
        embedding_valid_mask=lc_mask,
    )
    # 80% clipped cell with 80% valid thermal -> joint_coverage = 0.80 >= 0.70 (eligible!)
    assert bool(out_gdf.loc[0, "eligible"]) is True
    assert out_gdf.loc[0, "exclusion_reason"] == "eligible"
    assert out_gdf.loc[0, "joint_coverage"] == pytest.approx(0.80, abs=1e-6)
    assert out_gdf.loc[0, "joint_support_area_m2"] == pytest.approx(160000.0, abs=1e-3)
    assert out_gdf.loc[0, "ae_built_delta"] == pytest.approx(1.0, abs=1e-6)
    assert out_gdf.loc[0, "raw_lst_diff_c"] == pytest.approx(3.0, abs=1e-6)
    assert out_gdf.loc[0, "joint_support_area_m2"] <= out_gdf.loc[0, "thermal_area_m2"] + 1e-6
    assert out_gdf.loc[0, "joint_support_area_m2"] <= out_gdf.loc[0, "lc_area_m2"] + 1e-6


def test_association_missingness_before_dropna_and_residual_morans_i():
    df = pd.DataFrame(
        {
            "grid_col": [0, 0, 1, 1, 4, 4, 5, 5, 8, 8, 9, 9],
            "grid_north": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
            "x": [0.1, np.nan, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2],
            "y": [1.0, 1.2, 1.1, np.nan, 1.5, 1.7, 1.8, 2.0, 2.1, 2.3, 2.4, 2.5],
        }
    )
    df["block_2km"] = assign_block_ids(df["grid_col"], df["grid_north"], block_m=2000)
    res = spatial_block_bootstrap(df, "x", "y", block_col="block_2km", n_boot=30, seed=42)
    assert res["initial_rows"] == 12
    assert res["missing"] == 2
    assert res["nonfinite_x"] == 1
    assert res["nonfinite_y"] == 1
    assert res["n"] == 10
    assert "naive_pearson_p_uncorrected" in res
    assert "spatial_bootstrap_pearson_p" in res
    assert np.isfinite(res["residual_morans_i"])


def test_verify_stage_rejects_invalid_and_unregistered_manifests(tmp_path):
    import json
    from dataclasses import replace

    from bengaluru_gis.phase5.common import finish_stage, verify_stage

    settings = load_settings(Path(__file__).resolve().parents[1])
    tmp_settings = replace(settings, root=tmp_path)
    tmp_settings.init_paths()
    (tmp_path / "configs").mkdir(exist_ok=True)
    (tmp_path / "configs/phase5_thermal_v1.json").write_text(
        settings.local("configs/phase5_thermal_v1.json").read_text("utf-8"),
        encoding="utf-8",
    )

    # 1. Plain text & invalid JSON
    txt = tmp_path / "plain.txt"
    txt.write_text("not a manifest", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed JSON"):
        verify_stage(tmp_settings, txt, "grid_v2")

    # 2. Build a real valid synthetic grid manifest and mutate copies to test each failure
    g_root = tmp_path / "data/interim/phase5/grid_v2_test"
    g_root.mkdir(parents=True, exist_ok=True)
    csv_path = g_root / "grid.csv"
    gpkg_path = g_root / "grid.gpkg"
    poly = box(0, 0, 1000, 1000)
    grid = build_clipped_500m_grid(poly, origin_xy=(0, 0), grid_m=500)
    grid["eligible"] = True
    grid["ae_built_delta"] = [0.1, 0.2, 0.3, 0.4]
    grid["s2_built_delta"] = [0.1, 0.2, 0.3, 0.4]
    grid["ae_veg_delta"] = -grid["ae_built_delta"]
    grid["s2_veg_delta"] = -grid["s2_built_delta"]
    grid["ae_built_gain"] = grid["ae_built_delta"]
    grid["s2_built_gain"] = grid["s2_built_delta"]
    grid["ae_built_loss"] = 0.0
    grid["mean_embedding_angle"] = [0.2, 0.3, 0.4, 0.5]
    grid["lst_2024_c"] = [31.0, 32.0, 33.0, 34.0]
    grid["raw_lst_diff_c"] = [1.0, 1.2, 1.4, 1.6]
    grid["anomaly_diff_c"] = [-0.2, -0.1, 0.1, 0.2]
    save_grid_outputs(
        grid, gpkg_path=gpkg_path, csv_path=csv_path, parquet_path=g_root / "grid.parquet"
    )

    m_path = finish_stage(
        tmp_settings,
        g_root,
        "grid_v2",
        [],
        [gpkg_path, csv_path],
        {"run": g_root.name},
        data_status="synthetic_test",
    )
    base_doc = json.loads(m_path.read_text("utf-8"))

    # Wrong stage
    bad_stage = tmp_path / "bad_stage.json"
    bad_stage.write_text(json.dumps({**base_doc, "stage": "phase5.other"}), encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected stage"):
        verify_stage(tmp_settings, bad_stage, "grid_v2")

    # Unsupported schema version
    bad_ver = tmp_path / "bad_ver.json"
    bad_ver.write_text(json.dumps({**base_doc, "schema_version": 99}), encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported manifest schema_version"):
        verify_stage(tmp_settings, bad_ver, "grid_v2")

    # Reject synthetic_test -> real elevation
    with pytest.raises(ValueError, match="synthetic_test"):
        run_associations_stage(tmp_settings, csv_path, upstream_manifest=m_path, data_status="real")

    # Unregistered CSV
    other_csv = tmp_path / "unregistered.csv"
    other_csv.write_text(csv_path.read_text("utf-8"), encoding="utf-8")
    with pytest.raises(ValueError, match="not registered"):
        run_associations_stage(
            tmp_settings, other_csv, upstream_manifest=m_path, data_status="synthetic_test"
        )

    # Hash mismatch after modifying registered CSV
    csv_path.write_text(csv_path.read_text("utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_stage(tmp_settings, m_path, "grid_v2")


def test_validate_cached_landsat_scene_rejects_corrupt_and_mismatched(tmp_path):
    from bengaluru_gis.datasets import LANDSAT_BANDS
    from bengaluru_gis.phase5.acquire import (
        THERMAL_AFFINE,
        THERMAL_HEIGHT,
        THERMAL_WIDTH,
        validate_cached_landsat_scene,
    )
    from bengaluru_gis.provenance import sha256_file

    scene_path = tmp_path / "LC08_L2SP_144051_20240305.tif"
    arr = np.zeros((len(LANDSAT_BANDS), THERMAL_HEIGHT, THERMAL_WIDTH), dtype="float32")
    with rasterio.open(
        scene_path,
        "w",
        driver="GTiff",
        height=THERMAL_HEIGHT,
        width=THERMAL_WIDTH,
        count=len(LANDSAT_BANDS),
        dtype="float32",
        crs="EPSG:32643",
        transform=THERMAL_AFFINE,
    ) as dst:
        dst.write(arr)

    kw = {
        "expected_scene_id": "LANDSAT/LC08/C02/T1_L2/LC08_144051_20240305",
        "expected_date": "2024-03-05",
        "expected_collection": "LANDSAT/LC08/C02/T1_L2",
        "expected_level": "L2SP",
    }
    ledger_entry = {
        "system_index": kw["expected_scene_id"],
        "date_acquired": kw["expected_date"],
        "collection": kw["expected_collection"],
        "processing_level": "L2SP",
        "bytes": scene_path.stat().st_size,
        "sha256": sha256_file(scene_path),
    }
    validate_cached_landsat_scene(scene_path, **kw, ledger_entry=ledger_entry)

    # Wrong hash
    with pytest.raises(ValueError, match="hash mismatch"):
        validate_cached_landsat_scene(
            scene_path, **kw, ledger_entry={**ledger_entry, "sha256": "0" * 64}
        )

    # Wrong processing level
    with pytest.raises(ValueError, match="processing level"):
        validate_cached_landsat_scene(
            scene_path,
            expected_scene_id=kw["expected_scene_id"],
            expected_date=kw["expected_date"],
            expected_collection=kw["expected_collection"],
            expected_level="L1TP",
            ledger_entry=ledger_entry,
        )

    # Wrong CRS
    bad_crs = tmp_path / "bad_crs.tif"
    with rasterio.open(
        bad_crs,
        "w",
        driver="GTiff",
        height=THERMAL_HEIGHT,
        width=THERMAL_WIDTH,
        count=len(LANDSAT_BANDS),
        dtype="float32",
        crs="EPSG:4326",
        transform=THERMAL_AFFINE,
    ) as dst:
        dst.write(arr)
    with pytest.raises(ValueError, match="Unexpected CRS"):
        validate_cached_landsat_scene(
            bad_crs,
            **kw,
            ledger_entry={
                **ledger_entry,
                "bytes": bad_crs.stat().st_size,
                "sha256": sha256_file(bad_crs),
            },
        )


def test_spatial_lag_and_error_ml_absorb_autocorrelation():
    from bengaluru_gis.spatial_statistics import compare_ols_sar_sem

    # 8x8 regular grid
    cols = [c for c in range(8) for _ in range(8)]
    norths = [r for _ in range(8) for r in range(8)]
    w = build_grid_weights(
        cols, norths, adjacency="queen", row_standardize=True, include_self=False
    )

    rng = np.random.default_rng(12345)
    n = len(cols)
    x = rng.normal(0.0, 1.0, size=n)
    eps = rng.normal(0.0, 0.4, size=n)

    # Synthetic SAR: y = 0.65 W y + 1.0 + 0.8 x + eps
    rho_true = 0.65
    y_sar = np.linalg.solve(np.eye(n) - rho_true * w.matrix, 1.0 + 0.8 * x + eps)
    rows_sar = compare_ols_sar_sem(x, y_sar, w, relationship="synth_sar", moran_perms=99, seed=2703)
    sar = next(r for r in rows_sar if r["model"] == "SAR")
    assert 0.4 < sar["spatial_param"] < 0.85
    assert sar["delta_aic_vs_ols"] < -5.0
    assert abs(sar["model_resid_morans_i"]) < abs(sar["ols_resid_morans_i"])

    # Synthetic SEM: y = 1.0 + 0.8 x + (I - 0.65 W)^-1 eps
    u_sem = np.linalg.solve(np.eye(n) - 0.65 * w.matrix, eps)
    y_sem = 1.0 + 0.8 * x + u_sem
    rows_sem = compare_ols_sar_sem(x, y_sem, w, relationship="synth_sem", moran_perms=99, seed=2703)
    sem = next(r for r in rows_sem if r["model"] == "SEM")
    assert 0.4 < sem["spatial_param"] < 0.85
    assert sem["delta_aic_vs_ols"] < -5.0
    assert abs(sem["model_resid_morans_i"]) < abs(sem["ols_resid_morans_i"])
