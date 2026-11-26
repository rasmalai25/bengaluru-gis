# Phase 5 Complete Verification

**Readiness Decision:** `PHASE5_PROVISIONAL_COMPLETE`

Thermal associations and hotspots are descriptive and conditional on proxy-supervised land-cover predictions and Landsat observation support; independent physical validation and causal attribution are unavailable.

## 1. Real-Data Execution Summary

| Stage | Manifest | Outcome | Key Observed Metrics |
|---|---|---|---|
| 5.0 Gate | `data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json` | `PASSED` | 21 protected Phase 0–4 files, 13 rasters (`3500x4000`, `EPSG:32643`) |
| 5.1 Smoke | `data/interim/phase5/landsat_smoke_acd7f247be584451/manifest.json` | `PASSED` | 2019 (`39.09 °C`), 2024 (`37.72 °C`, 553/1089 QA-valid) |
| 5.1–5.2 Thermal & Angle | `data/interim/phase5/thermal_acquire_01d308affb555b33/manifest.json` | `PASSED` | `561,404` common 30 m px, `μ_2019=39.97 °C`, `μ_2024=42.44 °C`, `7,113,671` angle px |
| 5.3 Grid (500 m) | `data/interim/phase5/grid_7a76ad91ed1f56a9/manifest.json` | `PASSED` | `3,026` total cells, `1,929` eligible (`910` <70% joint, `187` <50% sliver) |
| 5.4 Associations | `data/interim/phase5/associations_1d97e14965745b42/manifest.json` | `PASSED` | Angle vs ΔAnom `r=+0.1276`; AE/S2 ΔBuilt vs ΔAnom `r=-0.0197/-0.0132` |
| 5.5 Spatial Stats | `data/interim/phase5/spatial_stats_b5a7cb1f64f35002/manifest.json` | `PASSED` | Queen Moran's I `0.406–0.562` (`p=0.0001`); 27/11 Angle Gi* BY spots |
| 5.6 L9 Sensitivity | `data/interim/phase5/l9_sensitivity_67887af2df13671c/manifest.json` | `PASSED` | L8 `42.45 °C` vs L9 `40.10 °C` vs Pooled `41.02 °C`; L9/pooled 500 m associations computed |
| 5.7 Figures | `data/interim/phase5/figures_cb48e91abe97af6d/manifest.json` | `PASSED` | 7 publication PNGs in `outputs/figures/phase5/` |

## 2. Independent & Software Verification (Actual Run)

```text
.\.venv\Scripts\python.exe scripts\phase5.py verify-baseline --gate data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json
{"checked": 21, "missing": [], "mismatches": [], "passed": true}

INDEPENDENT_ANOMALY_IDENTITY_MAX_ERR: 5.843328452215246e-07
GPKG_REOPEN_OK: 3026 1929 32643 32643

.\.venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!

.\.venv\Scripts\python.exe -m ruff format --check src tests scripts
125 files already formatted

.\.venv\Scripts\python.exe -m pytest -q
137 passed in 18.87s
```
