# Bengaluru GIS Project — Complete End-to-End Verification (`v2` Corrected & Re-Verified, Phases 0–7)

**Project Title:** Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features  
**Course:** GIS (DAS 703) · **Authors:** Utkarsh Rastogi (BT2024119), Harshil Srivastav (BT2024187), Abhyudaya Singh (BT2024180)  
**Final Project Status:** `PHASE7_VERIFIED_WITH_PROXY_CAVEATS`  
**Independent Reference Status:** `REFERENCE_GROUND_TRUTH_UNAVAILABLE`  
**Audit & Remediation Report:** [docs/PHASE5_6_7_CORRECTION_AND_REVERIFICATION.md](docs/PHASE5_6_7_CORRECTION_AND_REVERIFICATION.md)

> **Scientific Interpretation Notice:** Land-cover classifications and 2019–2024 transitions are derived from automated Dynamic World proxy-supervised models (`bbmp_auto_proxy_v1`); independent physical ground-truth validation is unavailable (`SOURCE_REPORTED` from frozen Phase 3/4 manifests). Thermal associations, spatial autoregressive models, and hotspots are observational and descriptive, not causal proof of urban heating.

---

## 1. Phase-by-Phase Execution & Verification Status

| Phase | Scope | Status | Key Verification Evidence |
|---|---|---|---|
| **0 · Foundation** | Fixed 2012 BBMP boundary (`711.5943 km²`, `EPSG:32643`), config, CLI, provenance | `FROZEN_INTACT` | Boundary SHA-256 `424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349` |
| **1 · Acquisition & QA** | AlphaEarth V1 (64-D), Sentinel-2 L2A + Cloud Score+, Dynamic World (2019 & 2024) | `FROZEN_INTACT` | `90` full-area 5 km GeoTIFFs (`7,115,983` BBMP centers/year), [sources.json](data/interim/phase1/sources.json) |
| **2 / 2A / 2B · Sampling** | 214 2 km UTM blocks (128 train / 43 cal / 43 final), 250 m exclusion buffers, 50 m spacing | `FROZEN_INTACT` | Frozen split & seam quarantine (`948` site-years excluded) |
| **3 · Proxy Modeling** | Matched RF, Linear, k-NN across 50 & 100 labels/class, 10 seeds (`1,080` fits) | `SOURCE_REPORTED` (`PROXY`) | [evaluate_final_81ce502b28159edf/manifest.json](data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json) |
| **3.5 · Independent Audit** | Replayed 1,080 models, 555,660 prediction rows, 4 endpoint mosaics & Phase 4 totals | `FROZEN_INTACT` | [Phase3_5_Complete_Verification.md](Phase3_5_Complete_Verification.md) |
| **4 · Land-Cover Change** | 2019–2024 transition matrices, built-up gain/loss, Mask C (`7,113,671` px), 500 m hotspots | `SOURCE_REPORTED` (`FROZEN_INTACT`) | [Phase4_Complete_Verification.md](Phase4_Complete_Verification.md) |
| **5 · Thermal, Spatial Stats & SAR/SEM (`v2`)** | Evidence-checked Landsat 8/9 `L2SP`, pinned AlphaEarth angle, exact common-support 500 m grid, bootstrap, Moran's I, Gi*, ML SAR/SEM | `PHASE5_V2_VERIFIED_WITH_CAVEATS` | [thermal_acquire_v2_50e79b12cd5991c1](data/interim/phase5/thermal_acquire_v2_50e79b12cd5991c1/manifest.json) · [grid_v2_2b8fe9f28b7e8191](data/interim/phase5/grid_v2_2b8fe9f28b7e8191/manifest.json) · [spatial_regression_v2_sar_sem.csv](outputs/provenance/spatial_regression_v2_sar_sem.csv) |
| **6 · Portable QGIS Bundle & Dashboard (`v2`)** | Portable `schema_version=2` bundle (`19` GeoTIFFs, `2` GeoPackages, `11` CSVs, `2` QMLs, `4` PNGs) + 6-view Streamlit dashboard | `PHASE6_V2_VERIFIED_PORTABLE` | [phase6_bundle_index.json](outputs/maps/phase6_v2/phase6_bundle_index.json) |
| **7 · Final Independent Audit (`v2`)** | Independent recomputation of 30 m thermal, L9 matched support, 500 m associations, Queen Moran's I, Gi*/BY FDR + license check | `PHASE7_VERIFIED_WITH_PROXY_CAVEATS` | [phase7_v2_archival_manifest.json](outputs/provenance/phase7_v2_archival_manifest.json) |

---

## 2. Verified Numerical Results Summary (`v2`)

### RQ1 — Representation Comparison (`SOURCE_REPORTED`, Automated Proxy Labels, RF)
- **2019 Macro F1:** AlphaEarth `0.9343` (50) / `0.9353` (100) vs Sentinel-2 `0.8893` (50) / `0.8974` (100)
- **2024 Macro F1:** AlphaEarth `0.9198` (50) / `0.9188` (100) vs Sentinel-2 `0.8850` (50) / `0.8687` (100)
- Budgets `200`, `300`, and `500` were infeasible due to sparse `bare_open` proxy candidates.

### RQ2 — 2019–2024 Land-Cover Change (`SOURCE_REPORTED`, Mask C, `7,113,671` 10 m pixels)
- **AlphaEarth Net Built-up Gain:** `+12.2741 km²` (`+38.0685` gain, `-25.7944` loss)
- **Sentinel-2 Net Built-up Gain:** `+27.6524 km²` (`+83.2951` gain, `-55.6427` loss)
- **Built-up Gain Spatial Overlap:** `IoU = 0.122451`, `Dice = 0.218186`
- **AlphaEarth Angular Change (`v2` pinned Phase 1 assets):** `7,113,671` valid 10 m pixels; 3-pixel EE spot-check `max abs_diff = 3.02e-9 rad` ([alphaearth_angle_rad.tif](outputs/maps/phase6_v2/rasters/alphaearth_angle_rad.tif))

### RQ3 — Thermal Footprint, Spatial Statistics & Spatial Regression (`INDEPENDENTLY_VERIFIED`)
- **Landsat 8 Common Support (30 m, `561,404` px):** $\mu_{2019} = 39.9704\text{ °C}$, $\mu_{2024} = 42.4383\text{ °C}$ (`+2.4679 °C`; anomaly identity max abs error `5.84e-07 °C`)
- **500 m Eligible Grid (`1,929` eligible / `3,026` total cells; $\ge 50\%$ cell area & $\ge 70\%$ exact joint support):**
  - `ae_built_delta` vs `anomaly_diff_c`: `r = -0.0150` (2 km block CI `[-0.0957, +0.0634]`, `spatial_bootstrap_pearson_p = 0.725`, OLS residual Moran's $I = 0.5631$)
  - `s2_built_delta` vs `anomaly_diff_c`: `r = -0.0083` (2 km block CI `[-0.1138, +0.0870]`, `spatial_bootstrap_pearson_p = 0.921`, OLS residual Moran's $I = 0.5618$)
  - `mean_embedding_angle` vs `anomaly_diff_c`: `r = +0.1253` (2 km block CI `[+0.0055, +0.2412]`, `spatial_bootstrap_pearson_p = 0.041`, naive uncorrected $p = 3.33 \times 10^{-8}$, OLS residual Moran's $I = 0.5478$)
  - Secondary `Built-up Gain` vs `2024 LST`: `r = +0.3673` (AE), `r = +0.4857` (S2)
- **ML Spatial Autoregressive Models (`SAR` & `SEM` vs. OLS, `n = 1,929`):**
  - Residual Moran's $I$ drops from `+0.548–0.563` ($p = 0.001$) to **`-0.041`** (5-year $\Delta\text{Anomaly LST}$) and **`-0.018 / -0.015`** ($p = 0.167 / 0.275$, 2024 `lst_2024_c` SEM), improving AIC by `-1,189` to `-1,486`.
  - Once spatial dependence is modeled, `primary_angle_vs_anom_diff` is no longer significant (`SAR` $\hat{\beta} = +0.4948, p = 0.108$; `SEM` $\hat{\beta} = +0.0213, p = 0.961$), whereas 2024 cross-sectional `lst_2024_c` vs. built-up gain remains strongly positive under `SEM` (`ae_built_gain`: $+2.23\text{ °C}, p = 4.39 \times 10^{-5}$; `s2_built_gain`: $+6.07\text{ °C}, p < 10^{-16}$).
- **Global Moran's $I$ (Queen, 9,999 perms, $p = 0.0001$):** `ae_built_delta = 0.4009`, `s2_built_delta = 0.4457`, `mean_embedding_angle = 0.5448`, `anomaly_diff_c = 0.5625`
- **Local Getis-Ord Gi* (BY FDR $q \le 0.05$):** `29` hotspots and `12` coldspots for `mean_embedding_angle`; `0` for `anomaly_diff_c`
- **2024 Landsat 9 Sensitivity (`matched_all_variants`: `512,306` 30 m px, `1,735` 500 m cells):** `landsat8_2024` (`42.3545 °C`) vs `landsat9_2024` (`40.0947 °C`, `-2.2598 °C` offset) vs `pooled_l8_l9_2024` (`40.7250 °C`); 500 m `angle_vs_anom_diff` `r = +0.1462` (L8), `-0.0609` (L9), `-0.0071` (Pooled)

---

## 3. Baseline Integrity & Software Verification

- **Protected Baseline Hashes (`scripts/phase5.py verify-baseline`):** `21 / 21` core Phase 0–4 artifacts intact (`missing: []`, `mismatches: []`, `passed: true`).
- **Software Checks:**
  - `.\.venv\Scripts\ruff.exe check src tests scripts` → **All checks passed!**
  - `.\.venv\Scripts\ruff.exe format --check src tests scripts` → **139 files formatted**
  - `.\.venv\Scripts\pytest.exe -q` → **147 passed in 37.16s** (`0` failures, `0` skipped)
  - `.\.venv\Scripts\python.exe scripts\phase6.py validate` → **`PASSED`**
  - `.\.venv\Scripts\python.exe scripts\phase7.py` → **`outputs/provenance/phase7_v2_archival_manifest.json` (`PASSED`)**

---

## 4. Key Deliverables Index (`v2`)

- **Correction & Re-Verification Report:** [docs/PHASE5_6_7_CORRECTION_AND_REVERIFICATION.md](docs/PHASE5_6_7_CORRECTION_AND_REVERIFICATION.md)
- **Final Report & Slides:** [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) · [docs/FINAL_PRESENTATION_SLIDES.md](docs/FINAL_PRESENTATION_SLIDES.md)
- **Dashboard:** `.\.venv\Scripts\streamlit.exe run src\bengaluru_gis\dashboard\app.py`
- **Portable QGIS Bundle:** [outputs/maps/phase6_v2/qgis_phase6_layer_index.json](outputs/maps/phase6_v2/qgis_phase6_layer_index.json)
- **SAR/SEM Diagnostics:** [outputs/provenance/spatial_regression_v2_sar_sem.csv](outputs/provenance/spatial_regression_v2_sar_sem.csv)
- **Phase 7 `v2` Archival Manifest:** [outputs/provenance/phase7_v2_archival_manifest.json](outputs/provenance/phase7_v2_archival_manifest.json)
