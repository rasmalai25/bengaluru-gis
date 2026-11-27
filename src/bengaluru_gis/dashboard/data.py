"""Validated startup data loader and metric helpers for the Phase 6 Streamlit dashboard."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..config import Settings, load_settings
from ..reporting.gis_bundle import validate_bundle_index

BUNDLE_REL = "outputs/maps/phase6_v2/phase6_bundle_index.json"


@dataclass(frozen=True)
class DashboardData:
    settings: Settings
    bundle_dir: Path
    bundle: dict
    manifests: dict[str, dict]
    rasters: dict[str, dict]
    vectors: dict[str, dict]
    tables: dict[str, pd.DataFrame]
    figures: dict[str, Path]


def filter_built_up_common(df: pd.DataFrame) -> pd.DataFrame:
    """Restrict Phase 4 built-up change table strictly to the common-support population."""
    if "population" not in df.columns:
        raise ValueError("built_up table missing required 'population' column")
    return df[df["population"] == "common"].copy().reset_index(drop=True)


def compute_overview_metrics(data: DashboardData) -> dict:
    """Compute distinct 30 m common-support pixel means and 500 m eligible-cell means."""
    grid_df = data.tables["grid_500m_thermal_csv"]
    elig = grid_df[grid_df["eligible"].astype(bool)]
    t_details = data.manifests["thermal"]["details"]
    return {
        "eligible_cells": int(len(elig)),
        "total_cells": int(len(grid_df)),
        "common_pixels_30m": int(t_details["l8_common_valid_pixels"]),
        "pixel_mu_2019_c": float(t_details["l8_mu_2019_c"]),
        "pixel_mu_2024_c": float(t_details["l8_mu_2024_c"]),
        "pixel_delta_mu_c": float(t_details["l8_mu_2024_c"] - t_details["l8_mu_2019_c"]),
        "cell_mean_lst_2019_c": float(elig["lst_2019_c"].mean()),
        "cell_mean_lst_2024_c": float(elig["lst_2024_c"].mean()),
        "built_up_common": filter_built_up_common(data.tables["built_up"]),
    }


def load_dashboard_data(root: Path | None = None, bundle_rel: str = BUNDLE_REL) -> DashboardData:
    """Load and checksum-verify all portable Phase 6 dashboard artifacts at startup."""
    settings = load_settings(root or Path.cwd())
    bundle_path = settings.local(bundle_rel)
    bundle = validate_bundle_index(settings, bundle_path)
    bundle_dir = bundle_path.parent

    manifests = {
        k: json.loads((bundle_dir / v["path"]).read_text("utf-8"))
        for k, v in bundle["manifests"].items()
    }
    rasters = {
        item["id"]: {**item, "abs_path": bundle_dir / item["path"]} for item in bundle["rasters"]
    }
    vectors = {
        item["id"]: {**item, "abs_path": bundle_dir / item["path"]} for item in bundle["vectors"]
    }
    tables = {item["id"]: pd.read_csv(bundle_dir / item["path"]) for item in bundle["tables"]}
    figures = {item["id"]: bundle_dir / item["path"] for item in bundle["figures"]}
    return DashboardData(
        settings=settings,
        bundle_dir=bundle_dir,
        bundle=bundle,
        manifests=manifests,
        rasters=rasters,
        vectors=vectors,
        tables=tables,
        figures=figures,
    )
