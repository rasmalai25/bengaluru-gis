# Phase 5 — Thermal Association Analysis

Implemented in [association.py](../src/bengaluru_gis/spatial_statistics/association.py) and `run_associations_stage` in [pipeline.py](../src/bengaluru_gis/phase5/pipeline.py).

## Observed Results (`associations_1d97e14965745b42`, n = 1,929 eligible 500 m cells, 190 2 km blocks, 2,000 reps, seed 3703)

| Relationship | Pearson r (95% 2 km Block CI) | Spearman ρ (95% 2 km Block CI) |
|---|---|---|
| **Primary:** AlphaEarth `ΔBuilt-up` vs `ΔAnomaly LST` | `-0.0197` (`-0.1001` to `+0.0581`, `p = 0.387`) | `-0.0267` (`-0.1019` to `+0.0462`, `p = 0.241`) |
| **Primary:** Sentinel-2 `ΔBuilt-up` vs `ΔAnomaly LST` | `-0.0132` (`-0.1173` to `+0.0806`, `p = 0.562`) | `-0.0323` (`-0.1161` to `+0.0461`, `p = 0.157`) |
| **Primary:** Mean AlphaEarth Angle vs `ΔAnomaly LST` | **`+0.1276`** (`+0.0061` to `+0.2475`, `p = 1.86e-8`) | `+0.0849` (`-0.0087` to `+0.1739`, `p = 0.00019`) |
| **Secondary:** AlphaEarth `Built-up Gain` vs `2024 LST` | **`+0.3683`** (`+0.3057` to `+0.4254`, `p = 5.0e-63`) | `+0.3761` (`+0.2959` to `+0.4489`) |
| **Secondary:** Sentinel-2 `Built-up Gain` vs `2024 LST` | **`+0.4848`** (`+0.4246` to `+0.5377`, `p = 3.0e-114`) | `+0.5605` (`+0.4980` to `+0.6145`) |

- **Raw vs. Anomaly Identity:** `ΔAnomaly LST` and `ΔRaw LST` correlations match to `< 1e-7` on identical support.
- **1 km / 3 km Block Sensitivity:** Mean AlphaEarth Angle vs `ΔAnomaly LST` remains positive across 1 km (`+0.0254` to `+0.2293`) and 3 km (`+0.0093` to `+0.2365`) Pearson block CIs.
