"""Stage 5.7 figure generation for Phase 5 thermal and spatial statistics."""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from ..thermal.composite import NODATA_FLOAT
from .common import finish_stage, run_dir, verify_stage


def _import_plt(use_base_matplotlib: bool):
    if use_base_matplotlib:
        base_site = Path(sys.base_prefix) / "Lib" / "site-packages"
        if str(base_site) not in sys.path:
            sys.path.append(str(base_site))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def render_phase5_figures(
    settings,
    *,
    thermal_manifest: Path,
    grid_manifest: Path,
    assoc_manifest: Path,
    spatial_manifest: Path,
    use_base_matplotlib: bool = True,
) -> Path:
    """Render publication figures from actual Phase 5 rasters and tables."""
    t_doc = verify_stage(settings, thermal_manifest, "thermal_acquire")
    g_doc = verify_stage(settings, grid_manifest, "grid")
    verify_stage(settings, assoc_manifest, "associations")
    s_doc = verify_stage(settings, spatial_manifest, "spatial_stats")

    plt = _import_plt(use_base_matplotlib)
    inputs = [thermal_manifest, grid_manifest, assoc_manifest, spatial_manifest]
    root = run_dir(settings, "figures", inputs, [Path(__file__)])
    fig_dir = settings.local("outputs/figures/phase5")
    fig_dir.mkdir(parents=True, exist_ok=True)
    root.mkdir(parents=True, exist_ok=True)

    # 1. Paired 2019 & 2024 LST maps (shared scale)
    with (
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/lst_2019_l8_c.tif")
        ) as s19,
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/lst_2024_l8_c.tif")
        ) as s24,
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/raw_lst_diff_l8_c.tif")
        ) as srd,
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/anomaly_diff_l8_c.tif")
        ) as sad,
    ):
        a19 = np.where(s19.read(1) == NODATA_FLOAT, np.nan, s19.read(1))
        a24 = np.where(s24.read(1) == NODATA_FLOAT, np.nan, s24.read(1))
        ard = np.where(srd.read(1) == NODATA_FLOAT, np.nan, srd.read(1))
        aad = np.where(sad.read(1) == NODATA_FLOAT, np.nan, sad.read(1))

    vmin = float(np.nanpercentile(np.concatenate([a19[~np.isnan(a19)], a24[~np.isnan(a24)]]), 2))
    vmax = float(np.nanpercentile(np.concatenate([a19[~np.isnan(a19)], a24[~np.isnan(a24)]]), 98))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    im1 = axes[0].imshow(a19, cmap="inferno", vmin=vmin, vmax=vmax)
    axes[0].set_title(
        f"2019 Landsat 8 Median LST (°C)\nMean = {t_doc['details']['l8_mu_2019_c']:.2f} °C"
    )
    axes[0].axis("off")
    axes[1].imshow(a24, cmap="inferno", vmin=vmin, vmax=vmax)
    axes[1].set_title(
        f"2024 Landsat 8 Median LST (°C)\nMean = {t_doc['details']['l8_mu_2024_c']:.2f} °C"
    )
    axes[1].axis("off")
    fig.colorbar(im1, ax=axes, shrink=0.8, label="LST (°C)")
    p1 = fig_dir / "phase5_lst_2019_2024.png"
    fig.savefig(p1, dpi=200)
    plt.close(fig)

    # 2. Raw & Anomaly LST Difference Maps
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    im_r = axes[0].imshow(ard, cmap="RdBu_r", vmin=-5, vmax=5)
    axes[0].set_title("Raw LST Difference (2024 − 2019, °C)")
    axes[0].axis("off")
    fig.colorbar(im_r, ax=axes[0], shrink=0.75, label="ΔLST (°C)")
    im_a = axes[1].imshow(aad, cmap="RdBu_r", vmin=-3, vmax=3)
    axes[1].set_title("City-Demeaned Anomaly Difference (°C)")
    axes[1].axis("off")
    fig.colorbar(im_a, ax=axes[1], shrink=0.75, label="ΔAnomaly (°C)")
    p2 = fig_dir / "phase5_lst_differences.png"
    fig.savefig(p2, dpi=200)
    plt.close(fig)

    # 3. Primary Scatterplots
    grid_csv = [settings.local(o["path"]) for o in g_doc["outputs"] if o["path"].endswith(".csv")][
        0
    ]
    df = pd.read_csv(grid_csv)
    elig = df[df["eligible"].astype(bool)].copy()

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    for ax, (xcol, title) in zip(
        axes,
        (
            ("ae_built_delta", "AlphaEarth ΔBuilt-up Fraction"),
            ("s2_built_delta", "Sentinel-2 ΔBuilt-up Fraction"),
            ("mean_embedding_angle", "Mean AlphaEarth Angle (rad)"),
        ),
        strict=True,
    ):
        ax.scatter(elig[xcol], elig["anomaly_diff_c"], s=8, alpha=0.35, edgecolors="none")
        ax.axhline(0, color="gray", lw=0.8, ls="--")
        ax.set_xlabel(title)
        ax.set_ylabel("ΔAnomaly LST (°C)")
        ax.set_title(f"{title} vs ΔAnomaly LST (n={len(elig)})")
    p3 = fig_dir / "phase5_primary_scatterplots.png"
    fig.savefig(p3, dpi=200)
    plt.close(fig)

    # 4. Gi* Hotspot Maps
    hotspot_gpkg = [
        settings.local(o["path"]) for o in s_doc["outputs"] if o["path"].endswith(".gpkg")
    ][0]
    hgdf = gpd.read_file(hotspot_gpkg, layer="hotspots_gi_star_500m")
    cmap_map = {"hotspot": "#d73027", "coldspot": "#4575b4", "not_significant": "#e0e0e0"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), constrained_layout=True)
    for ax, (col, label) in zip(
        axes,
        (
            ("ae_built_delta_dir", "AlphaEarth ΔBuilt-up Gi* (BY q=0.05)"),
            ("mean_embedding_angle_dir", "Embedding Angle Gi* (BY q=0.05)"),
            ("anomaly_diff_c_dir", "ΔAnomaly LST Gi* (BY q=0.05)"),
        ),
        strict=True,
    ):
        colors = hgdf[col].map(cmap_map).fillna("#ffffff")
        hgdf.plot(ax=ax, color=colors, linewidth=0.05, edgecolor="#cccccc")
        ax.set_title(label)
        ax.axis("off")
    p4 = fig_dir / "phase5_gi_star_hotspots.png"
    fig.savefig(p4, dpi=200)
    plt.close(fig)

    outputs = [p1, p2, p3, p4]

    # 5. Thermal QA / Clear Observation-Date Coverage
    with (
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/obs_count_2019_l8.tif")
        ) as o19,
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/obs_count_2024_l8.tif")
        ) as o24,
        rasterio.open(
            settings.local("outputs/maps/phase5/thermal_primary/common_valid_mask_l8.tif")
        ) as cm,
    ):
        c19 = np.where(o19.read(1) == 255, np.nan, o19.read(1).astype("float32"))
        c24 = np.where(o24.read(1) == 255, np.nan, o24.read(1).astype("float32"))
        cm_a = cm.read(1).astype("float32")
        cm_a[cm_a == 255] = np.nan
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    im_c1 = axes[0].imshow(c19, cmap="YlGnBu", vmin=0, vmax=6)
    axes[0].set_title("2019 L8 Clear Dates")
    axes[0].axis("off")
    axes[1].imshow(c24, cmap="YlGnBu", vmin=0, vmax=6)
    axes[1].set_title("2024 L8 Clear Dates")
    axes[1].axis("off")
    fig.colorbar(im_c1, ax=axes[:2], shrink=0.75, label="Unique Clear Dates")
    axes[2].imshow(cm_a, cmap="Greens", vmin=0, vmax=1)
    axes[2].set_title("Common Two-Year Support (>=3 dates)")
    axes[2].axis("off")
    p5 = fig_dir / "phase5_thermal_qa_coverage.png"
    fig.savefig(p5, dpi=200)
    plt.close(fig)
    outputs.append(p5)

    # 6. Built-up Gain + 2024 LST Overlay (500 m Grid)
    gdf_grid = gpd.read_file(
        [settings.local(o["path"]) for o in g_doc["outputs"] if o["path"].endswith(".gpkg")][0],
        layer="grid_500m_thermal",
    )
    elig_g = gdf_grid[gdf_grid["eligible"].astype(bool)].copy()
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    gdf_grid.plot(ax=axes[0], color="#eeeeee", edgecolor="none")
    elig_g.plot(ax=axes[0], column="lst_2024_c", cmap="inferno", legend=True)
    high_gain = elig_g[elig_g["ae_built_gain"] >= 0.15]
    if not high_gain.empty:
        high_gain.boundary.plot(ax=axes[0], color="#00ffff", linewidth=0.7)
    axes[0].set_title("2024 LST (°C) + AlphaEarth Gain >= 15% (cyan)")
    axes[0].axis("off")
    gdf_grid.plot(ax=axes[1], color="#eeeeee", edgecolor="none")
    elig_g.plot(
        ax=axes[1], column="anomaly_diff_c", cmap="RdBu_r", vmin=-2.5, vmax=2.5, legend=True
    )
    if not high_gain.empty:
        high_gain.boundary.plot(ax=axes[1], color="#111111", linewidth=0.6)
    axes[1].set_title("ΔAnomaly LST (°C) + AlphaEarth Gain >= 15% (black)")
    axes[1].axis("off")
    p6 = fig_dir / "phase5_builtup_lst_overlay.png"
    fig.savefig(p6, dpi=200)
    plt.close(fig)
    outputs.append(p6)

    # 7. Landsat 9 Sensitivity Comparison
    l9_dirs = sorted(settings.local("data/interim/phase5").glob("l9_sensitivity_*"))
    if l9_dirs:
        l9_csv = l9_dirs[-1] / "landsat9_2024_sensitivity.csv"
        if l9_csv.is_file():
            l9_df = pd.read_csv(l9_csv)
            fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
            axes[0].bar(
                l9_df["variant"], l9_df["mean_lst_2024_c"], color=["#d95f02", "#1b9e77", "#7570b3"]
            )
            axes[0].set_ylabel("Mean 2024 LST (°C)")
            axes[0].set_title("2024 Mean LST by Sensor Variant")
            axes[0].tick_params(axis="x", rotation=15)
            axes[1].bar(
                l9_df["variant"], l9_df["valid_area_km2"], color=["#d95f02", "#1b9e77", "#7570b3"]
            )
            axes[1].set_ylabel("Valid Area (km²)")
            axes[1].set_title("2024 Valid Support (>=3 dates)")
            axes[1].tick_params(axis="x", rotation=15)
            p7 = fig_dir / "phase5_landsat9_sensitivity.png"
            fig.savefig(p7, dpi=200)
            plt.close(fig)
            outputs.append(p7)

    return finish_stage(settings, root, "figures", inputs, outputs, {"figure_count": len(outputs)})
