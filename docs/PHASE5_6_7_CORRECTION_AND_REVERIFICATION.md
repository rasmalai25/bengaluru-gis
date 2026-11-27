# Phase 5–7 Scientific Correction and Re-Verification Report

**Date:** 2026-11-27  
**Baseline Commit Reviewed:** `ee903c69d29ee0d6bbd37174ecf49aaab76b4594`  
**Scope:** Remediation of 9 confirmed scientific, provenance, GIS validation, dependency, and reporting defects in Phases 5–7 while preserving all frozen Phase 0–4 baseline artifacts (`21/21` SHA-256 verified) and keeping historical Phase 5–7 outputs intact.

---

## 1. Executive Summary & Readiness Decisions

All 9 confirmed defects were reproduced, remediated in source code, covered by regression and negative tests, and independently re-executed end-to-end on real project data (`v2` runs).

| Phase | Historical Status | New Re-Verified Status | Justification |
| :--- | :--- | :--- | :--- |
| **Phases 0–4 (Frozen Baseline)** | `FROZEN` | **`FROZEN_INTACT` (`21/21` SHA-256 verified)** | `scripts/phase5.py verify-baseline` verified all 21 protected artifacts with zero missing or mismatched hashes. |
| **Phase 5 (Thermal & Spatial Statistics)** | `PHASE5_PROVISIONAL_COMPLETE` | **`PHASE5_V2_VERIFIED_WITH_CAVEATS`** | Exact within-cell common support enforced across all primary 500 m metrics; fail-closed manifest/artifact registration; evidence-based Landsat cache & pinned Phase 1 AlphaEarth assets (`x4r41dmistpvsky6y`, `x6hyk8bithpckuqxx`); missingness accounted before `dropna()`; residual Moran's I & L9 matched-support sensitivity added. Caveats remain: proxy-supervised LC (`REFERENCE_GROUND_TRUTH_UNAVAILABLE`), strong spatial autocorrelation in OLS residuals (`I ≈ 0.55–0.56`), and sensor/overpass-date sensitivity between Landsat 8 and Landsat 9. |
| **Phase 6 (QGIS Bundle & Dashboard)** | `PHASE6_COMPLETE` | **`PHASE6_V2_VERIFIED_PORTABLE`** | Self-contained portable bundle created at `outputs/maps/phase6_v2/` with relative paths, QML XML validation, real `rasterio`/`pyogrio`/`pandas` inspection, `v2` lineage checks, `"linear"` classifier fix, `population == "common"` filter, and explicit 30 m vs. 500 m denominator separation. |
| **Phase 7 (Final Audit & Archival)** | `PHASE7_COMPLETE_PROVISIONAL_REFERENCE` | **`PHASE7_VERIFIED_WITH_PROXY_CAVEATS`** | `outputs/provenance/phase7_v2_archival_manifest.json` independently recomputes 30 m thermal/anomaly identity (`max_err = 5.84e-7`), L9 matched-support 30 m (`max_diff = 8.00e-6`), 500 m associations (`max_diff = 3.44e-5`), Queen Global Moran's I (`max_diff = 0.0`), and Gi*/BY FDR (`max_diff ≤ 2.66e-15`), while marking echoed Phase 3/4 summaries explicitly as `SOURCE_REPORTED`. |

---

## 2. Verification Inputs & Baseline Integrity

- **Protected Phase 0–4 Baseline (`21/21` intact):** Verified via `scripts/phase5.py verify-baseline --gate data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json` (`checked: 21`, `missing: []`, `mismatches: []`, `passed: true`).
- **Historical Phase 5–7 Artifacts Preserved (not overwritten):**
  - `data/raw/phase5/landsat_scenes/` (17 cached Landsat 8/9 L2SP GeoTIFFs)
  - `outputs/maps/phase5/`, `outputs/figures/phase5/`, `outputs/maps/phase6/`, `outputs/provenance/phase7_archival_manifest.json`
- **New Versioned `v2` Outputs:**
  - Thermal & Angle (`phase5.thermal_acquire_v2`): `data/interim/phase5/thermal_acquire_v2_50e79b12cd5991c1/manifest.json`, `outputs/maps/phase5_v2/`
  - 500 m Grid (`phase5.grid_v2`): `data/interim/phase5/grid_v2_2b8fe9f28b7e8191/manifest.json`
  - Associations (`phase5.associations_v2`): `data/interim/phase5/associations_v2_76a5f5da69caf641/manifest.json`
  - Spatial Stats (`phase5.spatial_stats_v2`): `data/interim/phase5/spatial_stats_v2_4b63fb2fcc61b461/manifest.json`
  - L9 Sensitivity (`phase5.l9_sensitivity_v2`): `data/interim/phase5/l9_sensitivity_v2_afc6b2d1e684513a/manifest.json`
  - Figures (`phase5.figures_v2`): `data/interim/phase5/figures_v2_dc1faf9ae997a3c3/manifest.json`, `outputs/figures/phase5_v2/`
  - Portable Phase 6 Bundle: `outputs/maps/phase6_v2/phase6_bundle_index.json`
  - Phase 7 `v2` Audit Manifest: `outputs/provenance/phase7_v2_archival_manifest.json`

---

## 3. Remediated Defects Summary

1. **Defect 1 (Within-Cell Spatial Support — `src/bengaluru_gis/thermal/grid.py`):**  
   - *Reproduced:* On a synthetic 72% thermal coverage fixture where all built-up change (`0.28`) and nonzero embedding angle (`0.28 rad`) lay outside valid thermal coverage, the old `aggregate_to_500m` reported `ae_built_delta = 0.28` and `mean_embedding_angle = 0.28`.
   - *Fix:* Rewrote `aggregate_to_500m` using `_aligned_multiple` and `_thermal_on_lc_window` to compute exact sub-pixel overlap weights `joint_weights = w_lc * t_frac_10m` over the exact intersection of 2019/2024 thermal, 2019/2024 AlphaEarth & Sentinel-2 LC, embedding angle, and clipped BBMP geometry; added `thermal_area_m2`, `lc_area_m2`, `embedding_area_m2`, and `joint_support_area_m2`.
2. **Defect 2 (Invalid Manifest Rejection — `src/bengaluru_gis/phase5/common.py`, `pipeline.py`):**  
   - *Fix:* Replaced permissive checks with fail-closed `verify_stage` and `verify_registered_artifact` validating JSON structure, schema version, 32-hex `run_id`, 64-hex `config_sha256`, directory-name consistency, `status == "PASSED"`, full input/output SHA-256 + byte counts, and blocking `synthetic_test` elevation to `real`.
3. **Defect 3 (Landsat Cache & Pinned AlphaEarth — `src/bengaluru_gis/phase5/acquire.py`):**  
   - *Fix:* Added `validate_cached_landsat_scene` (CRS, shape, affine, 5 bands, readability, `scene_cache_ledger.json` SHA-256 & metadata checks) and pinned AlphaEarth 64-D vector calculation to `data/interim/phase1/sources.json` (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL/x4r41dmistpvsky6y` and `x6hyk8bithpckuqxx`) with a 3-pixel Earth Engine spot-check (`max abs_diff = 3.02e-9 rad`).
4. **Defect 4 (Phase 6 Bundle Validation & Portability — `src/bengaluru_gis/reporting/gis_bundle.py`, `scripts/phase6.py`):**  
   - *Fix:* Upgraded bundle to `schema_version = 2`, `portable = true` under `outputs/maps/phase6_v2/` using strictly relative internal paths, no hardcoded Phase 5 run IDs, and strict `validate_bundle_index` opening every GeoTIFF (`rasterio`), GeoPackage (`pyogrio`/`geopandas`), CSV (`pandas`), PNG, and `.qml` XML (`ElementTree`).
5. **Defect 5 (Dependencies & Lazy Imports — `pyproject.toml`, `requirements-windows-py312.lock`, `visualization/__init__.py`):**  
   - *Fix:* Pinned `matplotlib==3.11.2` and `streamlit==1.67.0` in `pyproject.toml` and `requirements-windows-py312.lock`; made `visualization/__init__.py` lazy-import `charts.py`; removed all `pytest.skip` calls from `tests/test_phase6.py` and `tests/test_phase7.py`.
6. **Defect 6 (Dashboard Scientific Fidelity — `src/bengaluru_gis/dashboard/data.py`, `app.py`):**  
   - *Fix:* Changed `"logistic"` to `"linear"` (matching `learning_curves.csv`), filtered Overview `built_up` summary strictly to `population == "common"`, and displayed both the 30 m citywide mean (`μ_2019`, `μ_2024`) and unweighted 500 m eligible-cell mean with explicit denominators.
7. **Defect 7 (Association Missingness, P-Values & Residual Diagnostics — `src/bengaluru_gis/spatial_statistics/association.py`):**  
   - *Fix:* Computed `initial_rows`, `nonfinite_x`, `nonfinite_y`, `missing`, and `n` prior to `dropna()`; renamed naive p-values to `naive_pearson_p_uncorrected` / `naive_spearman_p_uncorrected`; added `spatial_bootstrap_pearson_p` and OLS `residual_morans_i` / `residual_morans_p`.
8. **Defect 8 (Landsat 9 Matched Support — `src/bengaluru_gis/phase5/pipeline.py`):**  
   - *Fix:* Added `matched_all_variants` 30 m (`512,306 px`) and 500 m (`1,735 cells`) comparisons alongside `own_support`, plus scene acquisition-date distributions.
9. **Defect 9 (Phase 7 Independent Recomputation — `src/bengaluru_gis/reporting/final.py`, `scripts/phase7.py`):**  
   - *Fix:* Marked Phase 3/4 echoed summaries as `SOURCE_REPORTED` and independently recomputed Phase 5–7 thermal, L9 matched-support, Pearson/Spearman/bootstrap, Queen Moran's I, and Gi*/BY FDR metrics as `INDEPENDENTLY_VERIFIED`.

---

## 4. Quantitative Comparison: Historical vs. Corrected `v2`

### 4.1 30 m Common-Support Thermal & 500 m Eligibility
- **30 m L8 Common Valid Pixels:** `561,404` (`μ_2019 = 39.9704 °C`, `μ_2024 = 42.4383 °C`, `Δμ = +2.4679 °C`; unchanged, anomaly identity max error `5.84e-7`).
- **500 m Grid Cells:** `1,929` eligible / `3,026` total (`1,097` excluded).

### 4.2 Primary 500 m Associations (`n = 1,929`, `190` 2-km blocks, `2,000` bootstrap reps)

| Relationship | Historical `r` | Corrected `v2` `r` | 95% Block Bootstrap CI | Spatial Boot `p` | Naive Uncorrected `p` | OLS Residual Moran's `I` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `primary_ae_built_vs_anom_diff` | `-0.0197` | **`-0.0150`** | `[-0.0957, +0.0634]` | `0.725` | `0.5110` | `0.5631` (`p=0.001`) |
| `primary_s2_built_vs_anom_diff` | `-0.0132` | **`-0.0083`** | `[-0.1138, +0.0870]` | `0.921` | `0.7172` | `0.5618` (`p=0.001`) |
| `primary_angle_vs_anom_diff` | `+0.1276` | **`+0.1253`** | `[+0.0055, +0.2412]` | `0.041` | `3.33e-8` | `0.5478` (`p=0.001`) |

*Note:* High OLS residual Moran's `I` (`0.548–0.563`, `p = 0.001`) confirms strong unmodeled spatial autocorrelation in thermal anomaly differences, so naive analytical p-values severely overstate significance compared with the 2 km spatial-block bootstrap.

### 4.3 Spatial Autocorrelation & Local Gi* Hotspots (Queen, 9,999 permutations, BY FDR `q ≤ 0.05`)

| Metric | Historical | Corrected `v2` |
| :--- | :---: | :---: |
| Global Moran's `I` — `ae_built_delta` | `0.4062` | **`0.4009`** (`p=0.0001`) |
| Global Moran's `I` — `s2_built_delta` | `0.4492` | **`0.4457`** (`p=0.0001`) |
| Global Moran's `I` — `mean_embedding_angle` | `0.5481` | **`0.5448`** (`p=0.0001`) |
| Global Moran's `I` — `anomaly_diff_c` | `0.5625` | **`0.5625`** (`p=0.0001`) |
| Gi* Hotspots / Coldspots (`mean_embedding_angle`) | `27` / `11` | **`29` / `12`** |
| Gi* Hotspots / Coldspots (`anomaly_diff_c`) | `0` / `0` | **`0` / `0`** |

### 4.4 2024 Landsat 9 Sensitivity (`matched_all_variants`: `512,306` 30 m px, `1,735` 500 m cells)
- **30 m Matched-Support Mean LST:** Landsat 8 `42.3545 °C`, Landsat 9 `40.0947 °C` (`-2.2598 °C` offset on identical pixels), Pooled `40.7250 °C`.
- **500 m Matched-Support `angle_vs_anom_diff` `r`:** Landsat 8 `+0.1462` (`p_boot=0.013`), Landsat 9 `-0.0609` (`p_boot=0.292`), Pooled `-0.0071` (`p_boot=0.890`).  
  *Limitation:* Correlation sign and significance depend on Landsat-8 vs. Landsat-9 acquisition-date sampling, reinforcing that thermal results are descriptive and observational rather than causal.

### 4.5 Spatial Autoregressive Models (ML SAR & SEM vs. OLS, `n = 1,929`)
Executed via `scripts/phase5.py spatial-regression` (`outputs/provenance/spatial_regression_v2_sar_sem.csv`):

| Relationship | Model | Spatial Param | Slope ($\hat{\beta}$) | Slope $p$ | $\Delta\text{AIC}$ vs. OLS | OLS Resid $I$ | Model Resid $I$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `primary_ae_built_vs_anom_diff` | SAR | $\hat{\rho} = 0.7932$ | `-0.4417` | `0.0994` | `-1,221.6` | `0.5631` | **`-0.0406`** |
| `primary_ae_built_vs_anom_diff` | SEM | $\hat{\lambda} = 0.7938$ | `-0.8265` | `0.0133` | `-1,225.0` | `0.5631` | **`-0.0414`** |
| `primary_s2_built_vs_anom_diff` | SAR | $\hat{\rho} = 0.7940$ | `+0.4608` | `0.0997` | `-1,221.9` | `0.5618` | **`-0.0409`** |
| `primary_s2_built_vs_anom_diff` | SEM | $\hat{\lambda} = 0.7945$ | `+1.0155` | `0.0051` | `-1,227.0` | `0.5618` | **`-0.0417`** |
| `primary_angle_vs_anom_diff` | SAR | $\hat{\rho} = 0.7895$ | `+0.4948` | `0.1084` | `-1,191.3` | `0.5478` | **`-0.0414`** |
| `primary_angle_vs_anom_diff` | SEM | $\hat{\lambda} = 0.7926$ | `+0.0213` | `0.9612` | `-1,188.8` | `0.5478` | **`-0.0415`** |
| `secondary_ae_gain_vs_lst2024` | SEM | $\hat{\lambda} = 0.8525$ | `+2.2276` | `4.39e-5` | `-1,485.5` | `0.5547` | **`-0.0178`** (`p=0.167`) |
| `secondary_s2_gain_vs_lst2024` | SEM | $\hat{\lambda} = 0.8406$ | `+6.0733` | `<1e-16` | `-1,328.4` | `0.5219` | **`-0.0147`** (`p=0.275`) |

*Takeaway:* Both SAR and SEM absorb residual spatial autocorrelation (reducing Moran's $I$ from `~0.55` to `~-0.04` / `-0.02`) and dramatically improve AIC (`-1,189` to `-1,486`). Once spatial dependence is modeled, `primary_angle_vs_anom_diff` is no longer significant (SAR $p=0.108$, SEM $p=0.961$), whereas the cross-sectional 2024 LST association with built-up gain remains strongly positive under SEM ($p \le 4.39\times 10^{-5}$).

---

## 5. Verification Commands Executed

- `ruff format src tests scripts` and `ruff check src tests scripts` — passed (`0` errors).
- `scripts/phase5.py verify-baseline --gate data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json` — `21/21` protected baseline files intact.
- `scripts/phase5.py acquire / grid / associations / spatial-stats / sensitivity / figures` — all `v2` stages `PASSED`.
- `scripts/phase6.py bundle` & `scripts/phase6.py validate` — portable `outputs/maps/phase6_v2/phase6_bundle_index.json` `PASSED`.
- `scripts/phase7.py` — `outputs/provenance/phase7_v2_archival_manifest.json` `PASSED`.
- `pytest -q` — full test suite including regression, negative manifest, negative bundle, portability, lazy-matplotlib import, and Phase 7 independent verification tests.
