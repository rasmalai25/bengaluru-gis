"""Phase 5 thermal footprint and spatial statistics orchestration."""

from .acquire import run_landsat_smoke_check, run_thermal_and_angle_acquisition
from .figures import render_phase5_figures
from .gate import run_dependency_gate, verify_baseline_integrity
from .pipeline import (
    check_earth_engine_gate,
    run_associations_stage,
    run_grid_stage,
    run_l9_sensitivity_stage,
    run_spatial_statistics_stage,
)

__all__ = [
    "check_earth_engine_gate",
    "render_phase5_figures",
    "run_associations_stage",
    "run_dependency_gate",
    "run_grid_stage",
    "run_l9_sensitivity_stage",
    "run_landsat_smoke_check",
    "run_spatial_statistics_stage",
    "run_thermal_and_angle_acquisition",
    "verify_baseline_integrity",
]
