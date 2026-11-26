"""Phase 5 stage execution for Earth Engine gate, associations, and spatial statistics."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd

from ..gee import run_check
from ..recovery.common import Study
from ..spatial_statistics.association import (
    assign_block_ids,
    pearson_spearman,
    spatial_block_bootstrap,
)
from ..spatial_statistics.hotspots import global_morans_i, local_getis_ord_gi_star
from ..spatial_statistics.weights import build_grid_weights
from ..thermal.grid import aggregate_to_500m, build_clipped_500m_grid, save_grid_outputs
from .common import finish_stage, load_phase5_config, run_dir, verify_stage


def check_earth_engine_gate(settings, gate_manifest_path: Path) -> Path:
    """Check whether Earth Engine credentials and project are ready for Stage 5.1."""
    cfg_path, _ = load_phase5_config(settings)
    inputs = [gate_manifest_path, cfg_path]
    root = run_dir(settings, "ee_gate", inputs, [Path(__file__)])
    root.mkdir(parents=True, exist_ok=True)

    probe = run_check(settings)
    status = "PASSED" if probe.get("status") == "PASSED" else "BLOCKED"
    return finish_stage(
        settings,
        root,
        "ee_gate",
        inputs,
        [],
        {"earth_engine_probe": probe},
        status=status,
        data_status="diagnostic",
    )


def run_associations_stage(
    settings,
    grid_csv_path: Path,
    *,
    upstream_manifest: Path,
    data_status: str = "real",
) -> Path:
    """Run Stage 5.4 primary & secondary associations and paired spatial-block bootstrap."""
    cfg_path, cfg = load_phase5_config(settings)
    inputs = [grid_csv_path, upstream_manifest, cfg_path]
    root = run_dir(settings, "associations", inputs, [Path(__file__)])
    root.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(grid_csv_path)
    elig = df[df["eligible"].astype(bool)].copy()
    elig["block_1km"] = assign_block_ids(elig["grid_col"], elig["grid_north"], block_m=1000)
    elig["block_2km"] = assign_block_ids(elig["grid_col"], elig["grid_north"], block_m=2000)
    elig["block_3km"] = assign_block_ids(elig["grid_col"], elig["grid_north"], block_m=3000)

    n_boot = int(cfg["associations"]["bootstrap_repetitions"])
    seed = int(cfg["associations"]["bootstrap_seed"])

    primary_pairs = [
        ("primary_ae_built_vs_anom_diff", "ae_built_delta", "anomaly_diff_c"),
        ("primary_s2_built_vs_anom_diff", "s2_built_delta", "anomaly_diff_c"),
        ("primary_angle_vs_anom_diff", "mean_embedding_angle", "anomaly_diff_c"),
        ("identity_ae_built_vs_raw_diff", "ae_built_delta", "raw_lst_diff_c"),
        ("identity_s2_built_vs_raw_diff", "s2_built_delta", "raw_lst_diff_c"),
        ("identity_angle_vs_raw_diff", "mean_embedding_angle", "raw_lst_diff_c"),
    ]
    secondary_pairs = [
        ("secondary_ae_veg_vs_anom_diff", "ae_veg_delta", "anomaly_diff_c"),
        ("secondary_s2_veg_vs_anom_diff", "s2_veg_delta", "anomaly_diff_c"),
        ("secondary_ae_gain_vs_lst2024", "ae_built_gain", "lst_2024_c"),
        ("secondary_s2_gain_vs_lst2024", "s2_built_gain", "lst_2024_c"),
        ("secondary_ae_loss_vs_anom_diff", "ae_built_loss", "anomaly_diff_c"),
    ]

    rows = []
    for name, x_col, y_col in primary_pairs + secondary_pairs:
        res = spatial_block_bootstrap(
            elig, x_col, y_col, block_col="block_2km", n_boot=n_boot, seed=seed
        )
        rows.append({"relationship": name, "x": x_col, "y": y_col, "block_m": 2000, **res})

    sens_rows = []
    for block_m in cfg["associations"]["sensitivity_block_m"]:
        bcol = f"block_{int(block_m)}km" if block_m % 1000 == 0 else f"block_{block_m}m"
        if bcol not in elig.columns:
            elig[bcol] = assign_block_ids(elig["grid_col"], elig["grid_north"], block_m=block_m)
        for name, x_col, y_col in primary_pairs[:3]:
            res = spatial_block_bootstrap(
                elig, x_col, y_col, block_col=bcol, n_boot=n_boot, seed=seed
            )
            sens_rows.append(
                {"relationship": name, "x": x_col, "y": y_col, "block_m": block_m, **res}
            )

    primary_df = pd.DataFrame(rows)
    sens_df = pd.DataFrame(sens_rows)

    # Check raw vs anomaly correlation identity on identical support.
    pair_map = {p[0]: p[1] for p in primary_pairs}
    identity_checks = {}
    for base, raw in (
        ("primary_ae_built_vs_anom_diff", "identity_ae_built_vs_raw_diff"),
        ("primary_s2_built_vs_anom_diff", "identity_s2_built_vs_raw_diff"),
        ("primary_angle_vs_anom_diff", "identity_angle_vs_raw_diff"),
    ):
        a = pearson_spearman(elig[pair_map[base]], elig["anomaly_diff_c"])
        r = pearson_spearman(elig[pair_map[raw]], elig["raw_lst_diff_c"])
        identity_checks[base] = {
            "pearson_abs_diff": abs(a["pearson_r"] - r["pearson_r"]),
            "spearman_abs_diff": abs(a["spearman_rho"] - r["spearman_rho"]),
        }

    assoc_csv = root / "associations_primary_secondary.csv"
    sens_csv = root / "associations_block_sensitivity.csv"
    primary_df.to_csv(assoc_csv, index=False)
    sens_df.to_csv(sens_csv, index=False)

    return finish_stage(
        settings,
        root,
        "associations",
        inputs,
        [assoc_csv, sens_csv],
        {
            "eligible_cells": int(len(elig)),
            "total_cells": int(len(df)),
            "identity_checks": identity_checks,
        },
        data_status=data_status,
    )


def run_spatial_statistics_stage(
    settings,
    grid_gpkg_path: Path,
    *,
    upstream_manifest: Path,
    layer_name: str = "grid_500m_thermal",
    data_status: str = "real",
) -> Path:
    """Run Stage 5.5 Global Moran's I and Local Getis-Ord Gi* with BY FDR."""
    cfg_path, cfg = load_phase5_config(settings)
    inputs = [grid_gpkg_path, upstream_manifest, cfg_path]
    root = run_dir(settings, "spatial_stats", inputs, [Path(__file__)])
    root.mkdir(parents=True, exist_ok=True)

    gdf = gpd.read_file(grid_gpkg_path, layer=layer_name)
    elig = gdf[gdf["eligible"].astype(bool)].copy().reset_index(drop=True)

    perms = int(cfg["spatial_statistics"]["permutations"])
    seed = int(cfg["spatial_statistics"]["statistics_seed"])
    fdr_q = float(cfg["spatial_statistics"]["fdr_q"])

    variables = ("ae_built_delta", "s2_built_delta", "mean_embedding_angle", "anomaly_diff_c")
    moran_rows = []
    for adj in ("queen", "rook"):
        w = build_grid_weights(
            elig["grid_col"].to_numpy(),
            elig["grid_north"].to_numpy(),
            adjacency=adj,
            row_standardize=True,
            include_self=False,
        )
        for var in variables:
            res = global_morans_i(elig[var].to_numpy(), w, permutations=perms, seed=seed)
            moran_rows.append({"variable": var, **res})

    moran_df = pd.DataFrame(moran_rows)
    moran_csv = root / "global_morans_i.csv"
    moran_df.to_csv(moran_csv, index=False)

    w_gi_queen = build_grid_weights(
        elig["grid_col"].to_numpy(),
        elig["grid_north"].to_numpy(),
        adjacency="queen",
        row_standardize=False,
        include_self=True,
    )
    hotspot_gdf = elig[["grid_id", "grid_col", "grid_north", "geometry"]].copy()
    gi_summary = {}
    for var in variables:
        res = local_getis_ord_gi_star(
            elig[var].to_numpy(), w_gi_queen, permutations=perms, seed=seed, fdr_q=fdr_q
        )
        hotspot_gdf[f"{var}_gi_star"] = res["gi_star"]
        hotspot_gdf[f"{var}_p"] = res["p_value"]
        hotspot_gdf[f"{var}_q"] = res["q_value"]
        hotspot_gdf[f"{var}_sig"] = res["significant"]
        hotspot_gdf[f"{var}_dir"] = res["direction"]
        gi_summary[var] = {
            "n_effective": res["n_effective"],
            "n_comparisons": res["n_comparisons"],
            "hotspots": int((hotspot_gdf[f"{var}_dir"] == "hotspot").sum()),
            "coldspots": int((hotspot_gdf[f"{var}_dir"] == "coldspot").sum()),
        }

    hotspot_gpkg = root / "hotspots_gi_star_500m.gpkg"
    hotspot_gdf.to_file(
        hotspot_gpkg, layer="hotspots_gi_star_500m", driver="GPKG", engine="pyogrio"
    )

    return finish_stage(
        settings,
        root,
        "spatial_stats",
        inputs,
        [moran_csv, hotspot_gpkg],
        {"permutations": perms, "seed": seed, "fdr_q": fdr_q, "gi_summary": gi_summary},
        data_status=data_status,
    )


def run_grid_stage(settings, *, gate_manifest: Path, thermal_manifest: Path) -> Path:
    """Run Stage 5.3: 500 m clipped grid integration of Phase 4 + thermal + angle rasters."""
    import numpy as np
    import rasterio

    verify_stage(settings, gate_manifest, "gate")
    verify_stage(settings, thermal_manifest, "thermal_acquire")
    cfg_path, cfg = load_phase5_config(settings)
    inputs = [gate_manifest, thermal_manifest, cfg_path]
    root = run_dir(settings, "grid", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify_stage(settings, root / "manifest.json", "grid")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)

    study = Study.load(settings, full_hash=False)
    grid = build_clipped_500m_grid(
        study.polygon,
        origin_xy=tuple(cfg["grid"]["origin_xy"]),
        grid_m=int(cfg["grid"]["grid_m"]),
        min_clipped_fraction=float(cfg["grid"]["min_clipped_fraction"]),
    )

    p_therm = settings.local("outputs/maps/phase5/thermal_primary")
    with (
        rasterio.open(p_therm / "lst_2019_l8_c.tif") as s19,
        rasterio.open(p_therm / "lst_2024_l8_c.tif") as s24,
        rasterio.open(p_therm / "anomaly_2019_l8_c.tif") as a19,
        rasterio.open(p_therm / "anomaly_2024_l8_c.tif") as a24,
        rasterio.open(p_therm / "raw_lst_diff_l8_c.tif") as rd,
        rasterio.open(p_therm / "anomaly_diff_l8_c.tif") as ad,
        rasterio.open(p_therm / "obs_count_2019_l8.tif") as o19,
        rasterio.open(p_therm / "obs_count_2024_l8.tif") as o24,
        rasterio.open(p_therm / "common_valid_mask_l8.tif") as cm,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif")
        ) as ae19,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif")
        ) as ae24,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif")
        ) as s219,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif")
        ) as s224,
        rasterio.open(
            settings.local("outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif")
        ) as mc,
        rasterio.open(p_therm / "alphaearth_angle_2019_2024_rad.tif") as ang,
    ):
        t_transform = s19.transform
        lc_transform = ae19.transform
        ang_arr = ang.read(1)
        out_gdf = aggregate_to_500m(
            grid,
            thermal_transform=t_transform,
            lst_2019=s19.read(1),
            lst_2024=s24.read(1),
            anomaly_2019=a19.read(1),
            anomaly_2024=a24.read(1),
            raw_diff=rd.read(1),
            anomaly_diff=ad.read(1),
            obs_2019=o19.read(1),
            obs_2024=o24.read(1),
            thermal_common_mask=cm.read(1) == 1,
            lc_transform=lc_transform,
            ae_2019=ae19.read(1),
            ae_2024=ae24.read(1),
            s2_2019=s219.read(1),
            s2_2024=s224.read(1),
            lc_common_mask=mc.read(1) == 1,
            embedding_angle=ang_arr,
            embedding_valid_mask=np.isfinite(ang_arr) & (ang_arr != -9999.0),
            min_clipped_fraction=float(cfg["grid"]["min_clipped_fraction"]),
            min_joint_coverage=float(cfg["grid"]["min_joint_coverage"]),
        )

    gpkg_path = root / "grid_500m_thermal.gpkg"
    csv_path = root / "grid_500m_thermal.csv"
    pq_path = root / "grid_500m_thermal.parquet"
    save_grid_outputs(out_gdf, gpkg_path=gpkg_path, csv_path=csv_path, parquet_path=pq_path)

    counts = out_gdf["exclusion_reason"].value_counts().to_dict()
    return finish_stage(
        settings,
        root,
        "grid",
        inputs,
        [gpkg_path, csv_path, pq_path],
        {"total_cells": int(len(out_gdf)), "eligibility_counts": counts},
    )


def run_l9_sensitivity_stage(settings, *, thermal_manifest: Path, grid_manifest: Path) -> Path:
    """Run Stage 5.6: Compare 2024 Landsat 8 vs Landsat 9-only vs pooled L8+L9."""
    import numpy as np
    import rasterio

    t_doc = verify_stage(settings, thermal_manifest, "thermal_acquire")
    g_doc = verify_stage(settings, grid_manifest, "grid")
    cfg_path, cfg = load_phase5_config(settings)
    inputs = [thermal_manifest, grid_manifest, cfg_path]
    root = run_dir(settings, "l9_sensitivity", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify_stage(settings, root / "manifest.json", "l9_sensitivity")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)

    p_prim = settings.local("outputs/maps/phase5/thermal_primary")
    p_sens = settings.local("outputs/maps/phase5/thermal_sensitivity")

    rows = []
    for label, lst_p, obs_p, val_p in (
        (
            "landsat8_2024",
            p_prim / "lst_2024_l8_c.tif",
            p_prim / "obs_count_2024_l8.tif",
            p_prim / "valid_mask_2024_l8.tif",
        ),
        (
            "landsat9_2024",
            p_sens / "lst_2024_l9_c.tif",
            p_sens / "obs_count_2024_l9.tif",
            p_sens / "valid_mask_2024_l9.tif",
        ),
        (
            "pooled_l8_l9_2024",
            p_sens / "lst_2024_pooled_c.tif",
            p_sens / "obs_count_2024_pooled.tif",
            p_sens / "valid_mask_2024_pooled.tif",
        ),
    ):
        with (
            rasterio.open(lst_p) as sl,
            rasterio.open(obs_p) as so,
            rasterio.open(val_p) as sv,
        ):
            v = sv.read(1) == 1
            arr = sl.read(1)[v]
            obs = so.read(1)[v]
            rows.append(
                {
                    "variant": label,
                    "valid_pixels_30m": int(np.count_nonzero(v)),
                    "valid_area_km2": float(np.count_nonzero(v) * 900.0 / 1e6),
                    "mean_obs_dates": float(np.mean(obs)) if obs.size else float("nan"),
                    "mean_lst_2024_c": float(np.mean(arr)) if arr.size else float("nan"),
                    "median_lst_2024_c": float(np.median(arr)) if arr.size else float("nan"),
                    "std_lst_2024_c": float(np.std(arr)) if arr.size else float("nan"),
                }
            )

    comp_csv = root / "landsat9_2024_sensitivity.csv"
    pd.DataFrame(rows).to_csv(comp_csv, index=False)

    # Also evaluate primary 500 m associations for L9-only and pooled L8+L9 2024 variants.
    study = Study.load(settings, full_hash=False)
    grid = build_clipped_500m_grid(
        study.polygon,
        origin_xy=tuple(cfg["grid"]["origin_xy"]),
        grid_m=int(cfg["grid"]["grid_m"]),
        min_clipped_fraction=float(cfg["grid"]["min_clipped_fraction"]),
    )
    from ..thermal.composite import compute_common_support_and_anomalies

    assoc_rows = []
    with (
        rasterio.open(p_prim / "lst_2019_l8_c.tif") as s19,
        rasterio.open(p_prim / "obs_count_2019_l8.tif") as o19,
        rasterio.open(p_prim / "valid_mask_2019_l8.tif") as v19,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif")
        ) as ae19,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif")
        ) as ae24,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif")
        ) as s219,
        rasterio.open(
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif")
        ) as s224,
        rasterio.open(
            settings.local("outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif")
        ) as mc,
        rasterio.open(p_prim / "alphaearth_angle_2019_2024_rad.tif") as ang,
    ):
        t_transform = s19.transform
        lc_transform = ae19.transform
        lst19 = s19.read(1)
        obs19 = o19.read(1)
        val19 = v19.read(1) == 1
        ae19_a, ae24_a = ae19.read(1), ae24.read(1)
        s219_a, s224_a = s219.read(1), s224.read(1)
        mc_a = mc.read(1) == 1
        ang_a = ang.read(1)
        ang_v = np.isfinite(ang_a) & (ang_a != -9999.0)

        for vname, lst24_p, obs24_p, val24_p in (
            (
                "landsat9_2024",
                p_sens / "lst_2024_l9_c.tif",
                p_sens / "obs_count_2024_l9.tif",
                p_sens / "valid_mask_2024_l9.tif",
            ),
            (
                "pooled_l8_l9_2024",
                p_sens / "lst_2024_pooled_c.tif",
                p_sens / "obs_count_2024_pooled.tif",
                p_sens / "valid_mask_2024_pooled.tif",
            ),
        ):
            with (
                rasterio.open(lst24_p) as s24,
                rasterio.open(obs24_p) as o24,
                rasterio.open(val24_p) as v24,
            ):
                lst24 = s24.read(1)
                obs24 = o24.read(1)
                val24 = v24.read(1) == 1
            com = compute_common_support_and_anomalies(lst19, val19, lst24, val24)
            gdf_v = aggregate_to_500m(
                grid,
                thermal_transform=t_transform,
                lst_2019=lst19,
                lst_2024=lst24,
                anomaly_2019=com.anomaly_2019,
                anomaly_2024=com.anomaly_2024,
                raw_diff=com.raw_diff,
                anomaly_diff=com.anomaly_diff,
                obs_2019=obs19,
                obs_2024=obs24,
                thermal_common_mask=com.common_mask,
                lc_transform=lc_transform,
                ae_2019=ae19_a,
                ae_2024=ae24_a,
                s2_2019=s219_a,
                s2_2024=s224_a,
                lc_common_mask=mc_a,
                embedding_angle=ang_a,
                embedding_valid_mask=ang_v,
                min_clipped_fraction=float(cfg["grid"]["min_clipped_fraction"]),
                min_joint_coverage=float(cfg["grid"]["min_joint_coverage"]),
            )
            elig_v = gdf_v[gdf_v["eligible"].astype(bool)].copy()
            elig_v["block_2km"] = assign_block_ids(
                elig_v["grid_col"], elig_v["grid_north"], block_m=2000
            )
            for rel, xcol, ycol in (
                ("ae_built_vs_anom_diff", "ae_built_delta", "anomaly_diff_c"),
                ("s2_built_vs_anom_diff", "s2_built_delta", "anomaly_diff_c"),
                ("angle_vs_anom_diff", "mean_embedding_angle", "anomaly_diff_c"),
            ):
                res = spatial_block_bootstrap(
                    elig_v,
                    xcol,
                    ycol,
                    block_col="block_2km",
                    n_boot=int(cfg["associations"]["bootstrap_repetitions"]),
                    seed=int(cfg["associations"]["bootstrap_seed"]),
                )
                assoc_rows.append({"variant": vname, "relationship": rel, **res})

    assoc_csv = root / "landsat9_2024_associations.csv"
    pd.DataFrame(assoc_rows).to_csv(assoc_csv, index=False)

    return finish_stage(
        settings,
        root,
        "l9_sensitivity",
        inputs,
        [comp_csv, assoc_csv],
        {
            "l8_common_pixels": t_doc["details"]["l8_common_valid_pixels"],
            "l9_common_pixels": t_doc["details"]["l9_common_valid_pixels"],
            "pooled_common_pixels": t_doc["details"]["pooled_common_valid_pixels"],
            "grid_cells": g_doc["details"]["total_cells"],
        },
    )
