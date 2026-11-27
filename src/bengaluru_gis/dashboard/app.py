"""Six-view Streamlit dashboard for Bengaluru Urban Expansion and Thermal Footprint."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from matplotlib.colors import ListedColormap

from bengaluru_gis.dashboard.data import compute_overview_metrics, load_dashboard_data
from bengaluru_gis.visualization.charts import plot_learning_curves, plot_scatter
from bengaluru_gis.visualization.layers import load_raster_preview

CLASS_CMAP = ListedColormap(["#d95f02", "#1b9e77", "#386cb0", "#e6ab02"])


def main() -> None:
    st.set_page_config(page_title="Bengaluru GIS — Urban Expansion & LST", layout="wide")
    data = load_dashboard_data(Path.cwd())
    bundle = data.bundle
    overview = compute_overview_metrics(data)

    st.title(bundle["project_title"])
    st.caption(
        f"Study area: Historical BBMP 2012 ({bundle['study_area_km2']:.4f} km²) · "
        f"Years: {', '.join(map(str, bundle['years']))} · "
        f"Validation state: `{bundle['independent_validation']}`"
    )
    st.warning(
        "Proxy-supervised land-cover classification: independent ground-truth validation is "
        "unavailable. Thermal relationships are observational and descriptive, not causal."
    )

    view = st.sidebar.radio(
        "View",
        (
            "Overview",
            "Land-cover explorer",
            "Representation comparison",
            "Urban change",
            "Thermal analysis",
            "Research methods",
        ),
    )

    if view == "Overview":
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("BBMP Boundary Area", f"{bundle['study_area_km2']:.2f} km²")
        c2.metric(
            "Eligible 500 m Cells",
            f"{overview['eligible_cells']} / {overview['total_cells']}",
        )
        c3.metric(
            f"2019 30 m Citywide Mean LST (n={overview['common_pixels_30m']:,} px)",
            f"{overview['pixel_mu_2019_c']:.2f} °C",
        )
        c4.metric(
            f"2024 30 m Citywide Mean LST (n={overview['common_pixels_30m']:,} px)",
            f"{overview['pixel_mu_2024_c']:.2f} °C",
            delta=f"{overview['pixel_delta_mu_c']:+.2f} °C",
        )

        m1, m2 = st.columns(2)
        m1.metric(
            f"2019 500 m Eligible-Cell Unweighted Mean LST (n={overview['eligible_cells']} cells)",
            f"{overview['cell_mean_lst_2019_c']:.2f} °C",
        )
        m2.metric(
            f"2024 500 m Eligible-Cell Unweighted Mean LST (n={overview['eligible_cells']} cells)",
            f"{overview['cell_mean_lst_2024_c']:.2f} °C",
        )
        st.caption(
            "Denominator note: 30 m citywide mean (`μ_2019`, `μ_2024`) averages across all common-valid "
            "30 m Landsat 8 pixels inside BBMP and defines pixel anomalies (`LST − μ`); 500 m eligible-cell "
            "mean averages unweighted cell means across eligible grid cells (>=50% inside BBMP and >=70% joint support)."
        )

        st.subheader("Built-up Change Summary (Mask C, population = common)")
        st.dataframe(overview["built_up_common"], use_container_width=True)

    elif view == "Land-cover explorer":
        year = st.selectbox("Year", [2019, 2024])
        col1, col2 = st.columns(2)
        for col, fam, label in (
            (col1, "ae", "AlphaEarth"),
            (col2, "s2", "Sentinel-2"),
        ):
            key = f"{fam}_{year}_class"
            arr, meta = load_raster_preview(data.rasters[key]["abs_path"])
            fig, ax = plt.subplots(figsize=(5.5, 5))
            ax.imshow(arr, cmap=CLASS_CMAP, vmin=1, vmax=4, interpolation="nearest")
            ax.set_title(f"{year} {label} (1=Built, 2=Veg, 3=Water, 4=Bare)")
            ax.axis("off")
            col.pyplot(fig)
            plt.close(fig)
        st.subheader("Per-Class Area Table")
        st.dataframe(data.tables["class_area"], use_container_width=True)

    elif view == "Representation comparison":
        st.info("Evaluation uses automated Dynamic World proxy labels (`PROXY`), not ground truth.")
        year = st.selectbox("Study Year", [2019, 2024])
        clf = st.selectbox("Classifier", ["rf", "linear", "knn"])
        fig = plot_learning_curves(data.tables["learning_curves"], year=year, classifier=clf)
        st.pyplot(fig)
        plt.close(fig)
        st.subheader("Paired 2 km Spatial-Block Bootstrap (RF)")
        st.dataframe(data.tables["paired_block_bootstrap"], use_container_width=True)

    elif view == "Urban change":
        col1, col2 = st.columns(2)
        arr, _ = load_raster_preview(data.rasters["alphaearth_angle_rad"]["abs_path"])
        fig, ax = plt.subplots(figsize=(6, 5))
        im = ax.imshow(arr, cmap="viridis", vmin=0, vmax=float(np.nanpercentile(arr, 98)))
        ax.set_title("AlphaEarth Angular Change 2019–2024 (radians)")
        ax.axis("off")
        fig.colorbar(im, ax=ax, shrink=0.75, label="radians")
        col1.pyplot(fig)
        plt.close(fig)
        if "phase5_builtup_lst_overlay" in data.figures:
            col2.image(str(data.figures["phase5_builtup_lst_overlay"]), use_container_width=True)
        st.subheader("16-Class Transition Areas")
        st.dataframe(data.tables["transitions"], use_container_width=True)

    elif view == "Thermal analysis":
        c1, c2 = st.columns(2)
        if "phase5_lst_2019_2024" in data.figures:
            c1.image(str(data.figures["phase5_lst_2019_2024"]), use_container_width=True)
        if "phase5_lst_differences" in data.figures:
            c2.image(str(data.figures["phase5_lst_differences"]), use_container_width=True)

        st.subheader("500 m Eligible-Cell Associations (2 km Block Bootstrap & Residual Moran's I)")
        st.dataframe(data.tables["associations"], use_container_width=True)
        sar_path = data.settings.local("outputs/provenance/spatial_regression_v2_sar_sem.csv")
        if sar_path.is_file():
            import pandas as pd

            st.subheader("Spatial Autoregressive Models (ML SAR & SEM vs. OLS)")
            st.dataframe(pd.read_csv(sar_path), use_container_width=True)
        x_choice = st.selectbox(
            "Scatterplot Predictor",
            [
                ("mean_embedding_angle", "Mean AlphaEarth Angle (rad)"),
                ("ae_built_delta", "AlphaEarth ΔBuilt-up Fraction"),
                ("s2_built_delta", "Sentinel-2 ΔBuilt-up Fraction"),
            ],
            format_func=lambda x: x[1],
        )
        fig = plot_scatter(
            data.tables["grid_500m_thermal_csv"],
            x_col=x_choice[0],
            y_col="anomaly_diff_c",
            x_label=x_choice[1],
            y_label="ΔAnomaly LST (°C)",
        )
        st.pyplot(fig)
        plt.close(fig)

        st.subheader("Global Moran's I & Local Getis-Ord Gi* (BY FDR q=0.05)")
        st.dataframe(data.tables["global_morans_i"], use_container_width=True)
        if "phase5_gi_star_hotspots" in data.figures:
            st.image(str(data.figures["phase5_gi_star_hotspots"]), use_container_width=True)
        hgdf = gpd.read_file(
            data.vectors["hotspots_gi_star_500m"]["abs_path"],
            layer="hotspots_gi_star_500m",
        )
        st.write(
            "Eligible Gi* hotspot summary (mean_embedding_angle):",
            hgdf["mean_embedding_angle_dir"].value_counts().to_dict(),
        )

        st.subheader("2024 Landsat 9 Sensitivity (Own vs. Matched Support)")
        st.dataframe(data.tables["l9_sensitivity"], use_container_width=True)
        st.dataframe(data.tables["l9_associations"], use_container_width=True)

    else:
        st.subheader("Manifests & Provenance")
        st.json(bundle["manifests"])
        st.subheader("Registered QGIS Layers (EPSG:32643)")
        st.dataframe(
            [
                {"id": r["id"], "path": r["path"], "units": r["units"], "sha256": r["sha256"][:16]}
                for r in bundle["rasters"]
            ],
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
