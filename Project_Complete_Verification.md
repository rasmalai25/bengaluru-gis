# Bengaluru GIS Project — Complete End-to-End Verification (Phases 0–7)

**Project Title:** Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features  
**Course:** GIS (DAS 703) · **Authors:** Utkarsh Rastogi (BT2024119), Harshil Srivastav (BT2024187), Abhyudaya Singh (BT2024180)  
**Final Project Status:** `PHASE7_COMPLETE_PROVISIONAL_REFERENCE`  
**Independent Reference Status:** `REFERENCE_GROUND_TRUTH_UNAVAILABLE`

> **Scientific Interpretation Notice:** Land-cover classifications and 2019–2024 transitions are derived from automated Dynamic World proxy-supervised models (`bbmp_auto_proxy_v1`); independent physical ground-truth validation is unavailable. Thermal associations and spatial hotspots are observational and descriptive, not causal proof of urban heating.

---

## 1. Phase-by-Phase Execution & Verification Status

| Phase | Scope | Status | Key Verification Evidence |
|---|---|---|---|
| **0 · Foundation** | Fixed 2012 BBMP boundary (`711.5943 km²`, `EPSG:32643`), config, CLI, provenance | `PASSED` | Boundary SHA-256 `424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349` |
| **1 · Acquisition & QA** | AlphaEarth V1 (64-D), Sentinel-2 L2A + Cloud Score+, Dynamic World (2019 & 2024) | `PASSED` | `90` full-area 5 km GeoTIFFs (`7,115,983` BBMP centers/year), [sources.json](data/interim/phase1/sources.json) |
| **2 / 2A / 2B · Sampling** | 214 2 km UTM blocks (128 train / 43 cal / 43 final), 250 m exclusion buffers, 50 m spacing | `PASSED` | Frozen split & seam quarantine (`948` site-years excluded) |
| **3 · Proxy Modeling** | Matched RF, Logistic Regression, k-NN across 50 & 100 labels/class, 10 seeds (`1,080` fits) | `PASSED` (`PROXY`) | [evaluate_final_81ce502b28159edf/manifest.json](data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json) |
| **3.5 · Independent Audit** | Replayed 1,080 models, 555,660 prediction rows, 4 endpoint mosaics & Phase 4 totals | `CONDITIONAL_GO_PHASE_5` | [Phase3_5_Complete_Verification.md](Phase3_5_Complete_Verification.md) |
| **4 · Land-Cover Change** | 2019–2024 transition matrices, built-up gain/loss, Mask C (`7,113,671` px), 500 m hotspots | `PHASE4_PROVISIONAL_COMPLETE` | [Phase4_Complete_Verification.md](Phase4_Complete_Verification.md) |
| **5 · Thermal & Spatial Stats** | Landsat 8/9 `L2SP` LST, anomalies, AlphaEarth angle, 500 m grid, bootstrap, Moran's I, Gi* | `PHASE5_PROVISIONAL_COMPLETE` | [Phase5_Complete_Verification.md](Phase5_Complete_Verification.md) |
| **6 · Dashboard & GIS** | 6-view Streamlit dashboard + validated QGIS bundle (`19` GeoTIFFs, `2` GeoPackages, QML styles) | `PHASE6_COMPLETE` | [phase6_bundle_index.json](outputs/maps/phase6/phase6_bundle_index.json) |
| **7 · Final Audit & Report** | Cross-check recomputation, license/citation audit, final manuscript & 12-slide deck | `PHASE7_COMPLETE_PROVISIONAL_REFERENCE` | [phase7_archival_manifest.json](outputs/provenance/phase7_archival_manifest.json) |

---

## 2. Verified Numerical Results Summary

### RQ1 — Representation Comparison (Automated Proxy Labels, RF)
- **2019 Macro F1:** AlphaEarth `0.9343` (50) / `0.9353` (100) vs Sentinel-2 `0.8893` (50) / `0.8974` (100)
- **2024 Macro F1:** AlphaEarth `0.9198` (50) / `0.9188` (100) vs Sentinel-2 `0.8850` (50) / `0.8687` (100)
- Budgets `200`, `300`, and `500` were infeasible due to sparse `bare_open` proxy candidates.

### RQ2 — 2019–2024 Land-Cover Change (Mask C, `7,113,671` 10 m pixels)
- **AlphaEarth Net Built-up Gain:** `+12.2741 km²` (`+38.0685` gain, `-25.7944` loss)
- **Sentinel-2 Net Built-up Gain:** `+27.6524 km²` (`+83.2951` gain, `-55.6427` loss)
- **Built-up Gain Spatial Overlap:** `IoU = 0.122451`, `Dice = 0.218186`
- **AlphaEarth Angular Change:** `7,113,671` valid 10 m pixels (`outputs/maps/phase5/thermal_primary/alphaearth_angle_2019_2024_rad.tif`)

### RQ3 — Thermal Footprint & Spatial Statistics
- **Landsat 8 Common Support (30 m, `561,404` px):** `μ_2019 = 39.9704 °C`, `μ_2024 = 42.4383 °C` (`+2.4679 °C`; anomaly identity max abs error `5.84e-07 °C`)
- **500 m Eligible Grid (`1,929` eligible / `3,026` total cells; `>=50%` cell area & `>=70%` joint support):**
  - `ae_built_delta` vs `anomaly_diff_c`: `r = -0.0197` (2 km block CI `-0.1001` to `+0.0581`)
  - `s2_built_delta` vs `anomaly_diff_c`: `r = -0.0132` (2 km block CI `-0.1173` to `+0.0806`)
  - `mean_embedding_angle` vs `anomaly_diff_c`: `r = +0.1276` (2 km block CI `+0.0061` to `+0.2475`, `p = 1.86e-8`)
  - Secondary `Built-up Gain` vs `2024 LST`: `r = +0.3683` (AE), `r = +0.4848` (S2)
- **Global Moran's I (Queen, 9,999 perms, `p = 0.0001`):** `ae_built_delta = 0.4062`, `s2_built_delta = 0.4492`, `mean_embedding_angle = 0.5481`, `anomaly_diff_c = 0.5625`
- **Local Getis-Ord Gi* (BY FDR `q = 0.05`):** `27` hotspots and `11` coldspots for `mean_embedding_angle`
- **2024 Landsat 9 Sensitivity:** `landsat8_2024` (`42.4476 °C`) vs `landsat9_2024` (`40.1003 °C`) vs `pooled_l8_l9_2024` (`41.0202 °C`, `702.25 km²`)

---

## 3. Baseline Integrity & Software Verification

- **Protected Baseline Hashes:** `21 / 21` core Phase 0–4 artifacts re-verified unchanged (`missing: []`, `mismatches: []`, `passed: true`).
- **Software Checks:**
  - `.\.venv\Scripts\python.exe -m ruff check src tests scripts` → **All checks passed!**
  - `.\.venv\Scripts\python.exe -m ruff format --check src tests scripts` → **138 files already formatted**
  - `.\.venv\Scripts\python.exe -m pytest -q` → **140 passed in 17.55s**
  - `.\.venv\Scripts\python.exe scripts\phase6.py validate` → **`PASSED`**
  - `.\.venv\Scripts\python.exe scripts\phase7.py` → **`outputs/provenance/phase7_archival_manifest.json` (`PASSED`)**

---

## 4. Key Deliverables Index

- **Final Report & Slides:** [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) · [docs/FINAL_PRESENTATION_SLIDES.md](docs/FINAL_PRESENTATION_SLIDES.md)
- **Dashboard:** `.\.venv\Scripts\streamlit.exe run src\bengaluru_gis\dashboard\app.py`
- **QGIS Bundle:** [outputs/maps/phase6/qgis_phase6_layer_index.json](outputs/maps/phase6/qgis_phase6_layer_index.json)
- **Archival Manifest:** [outputs/provenance/phase7_archival_manifest.json](outputs/provenance/phase7_archival_manifest.json)
