"""Validated startup data loader for the Phase 6 Streamlit dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..config import Settings, load_settings
from ..reporting.gis_bundle import validate_bundle_index

BUNDLE_REL = "outputs/maps/phase6/phase6_bundle_index.json"


@dataclass(frozen=True)
class DashboardData:
    settings: Settings
    bundle: dict
    rasters: dict[str, dict]
    vectors: dict[str, dict]
    tables: dict[str, pd.DataFrame]
    figures: dict[str, Path]


def load_dashboard_data(root: Path | None = None, bundle_rel: str = BUNDLE_REL) -> DashboardData:
    """Load and checksum-verify all Phase 6 dashboard artifacts at startup."""
    settings = load_settings(root or Path.cwd())
    bundle_path = settings.local(bundle_rel)
    bundle = validate_bundle_index(settings, bundle_path)

    rasters = {item["id"]: item for item in bundle["rasters"]}
    vectors = {item["id"]: item for item in bundle["vectors"]}
    tables = {item["id"]: pd.read_csv(settings.local(item["path"])) for item in bundle["tables"]}
    figures = {item["id"]: settings.local(item["path"]) for item in bundle["figures"]}
    return DashboardData(
        settings=settings,
        bundle=bundle,
        rasters=rasters,
        vectors=vectors,
        tables=tables,
        figures=figures,
    )
