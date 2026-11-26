# Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features

**Course:** GIS (DAS 703) · **Authors:** Utkarsh Rastogi (BT2024119), Harshil Srivastav (BT2024187), Abhyudaya Singh (BT2024180)  
**Study Area:** Historical BBMP 2012 Footprint (`711.5943 km²`, `EPSG:32643`) · **Study Years:** 2019 & 2024  
**Validation State:** `REFERENCE_GROUND_TRUTH_UNAVAILABLE` (Proxy-Supervised Classification; Observational Thermal Analysis)

---

## 1. Executive Summary

This project evaluates whether pretrained, annual 10 m, 64-dimensional **Google AlphaEarth Foundations** satellite embeddings can map urban land-cover change in Bengaluru more label-efficiently than **conventional Sentinel-2 spectral features** (10 reflectance bands + NDVI, NDBI, MNDWI), and whether modeled 2019–2024 land-cover and embedding changes coincide with higher or rising **Landsat 8 Land Surface Temperature (LST)** on a 500 m grid.

- **RQ1 (Representation Comparison):** On spatially held-out Dynamic World automated proxy targets, AlphaEarth Random Forest (RF) outperformed Sentinel-2 RF at both feasible budgets (**50 labels/class:** `0.9343` vs `0.8893` in 2019; `0.9198` vs `0.8850` in 2024; **100 labels/class:** `0.9353` vs `0.8974` in 2019; `0.9188` vs `0.8687` in 2024), with all four 2 km spatial-block bootstrap 95% confidence intervals strictly above zero.
- **RQ2 (Urban Land-Cover Change):** On the common 4-map 10 m intersection (`7,113,671` pixels), both models predict **net built-up expansion** driven primarily by vegetation conversion (`+12.2741 km²` net in AlphaEarth vs `+27.6524 km²` net in Sentinel-2), concentrated in the **East sector** and **10–15 km peri-urban ring**. However, spatial agreement on exact gain pixels is low (`IoU = 0.1225`, `Dice = 0.2182`).
- **RQ3 (Thermal Footprint):** Across `1,929` eligible 500 m cells (`561,404` common 30 m Landsat 8 pixels), mean pre-monsoon LST rose from `39.9704 °C` (2019) to `42.4383 °C` (2024). Binary `ΔBuilt-up` showed near-zero correlation with `ΔAnomaly LST` (`r = -0.0197` AE, `-0.0132` S2), whereas **AlphaEarth angular change** correlated positively (`r = +0.1276`, 95% 2 km block CI `+0.0061` to `+0.2475`, `p = 1.86e-8`), and **built-up gain** correlated strongly with **absolute 2024 LST** (`r = +0.3683` AE, `+0.4848` S2). Global Moran's I (`0.4062–0.5625`, `p = 0.0001`) confirmed strong spatial clustering, and Getis-Ord Gi* identified 27 hotspots and 11 coldspots of embedding angular change surviving Benjamini–Yekutieli FDR (`q = 0.05`).

---

## 2. Study Area, Spatial Framework, and Data Sources

| Dataset / Input | Role & Temporal Support | Resolution | License / Terms |
|---|---|---|---|
| DataMeet 2012 BBMP Wards | Fixed historical municipal boundary (`711.5943 km²`) | Vector (`EPSG:32643`) | CC BY-SA 2.5 India |
| Google Satellite Embedding V1 | 64-D annual embeddings (`A00`–`A63`), 2019 & 2024 | 10 m | CC BY 4.0 |
| Copernicus Sentinel-2 SR Harmonized + Cloud Score+ | Jan 1–Apr 30 median composites + NDVI, NDBI, MNDWI | 10 m / 20 m | Copernicus Sentinel Data Terms |
| Google Dynamic World V1 | Automated 4-class proxy labels (`bbmp_auto_proxy_v1`) | 10 m | CC BY 4.0 |
| USGS Landsat 8 C2 T1 L2 (`L2SP`) | Mar 1–May 31 primary LST (`ST_B10`), 2019 & 2024 | 30 m (~100 m TIRS) | US Public Domain |
| USGS Landsat 9 C2 T1 L2 (`L2SP`) | Mar 1–May 31 2024 sensor sensitivity | 30 m (~100 m TIRS) | US Public Domain |

Spatial separation used **214** 2 km UTM blocks (128 train / 43 calibration / 43 final) with 250 m exclusion buffers and 50 m minimum within-class sample spacing.

---

## 3. Results

### 3.1 RQ1: Representation Comparison (Proxy Evaluation)

Budgets `200`, `300`, and `500` were infeasible due to sparse `bare_open` proxy candidates; `50` and `100` labels/class were evaluated across 10 seeds (`1,080` total fits across RF, Logistic Regression, and k-NN).

| Year | Budget | AlphaEarth RF Macro F1 | Sentinel-2 RF Macro F1 | Paired Diff (95% 2 km Block CI) |
|---|---:|---:|---:|---|
| 2019 | 50 | `0.9343` | `0.8893` | `+0.0450` (`0.0160` to `0.0814`) |
| 2019 | 100 | `0.9353` | `0.8974` | `+0.0380` (`0.0096` to `0.0758`) |
| 2024 | 50 | `0.9198` | `0.8850` | `+0.0348` (`0.0072` to `0.0647`) |
| 2024 | 100 | `0.9188` | `0.8687` | `+0.0502` (`0.0217` to `0.0827`) |

AlphaEarth at 50 labels/class exceeded Sentinel-2 at 100 labels/class in both years.

### 3.2 RQ2: Land-Cover Change (2019–2024, Mask C)

- **AlphaEarth:** Built-up `489.41 → 501.68 km²` (`+38.07` gain, `-25.79` loss, **`+12.2741 km²` net**); Vegetation `181.05 → 161.86 km²` (`-19.1839 km²` net).
- **Sentinel-2:** Built-up `392.16 → 419.81 km²` (`+83.30` gain, `-55.64` loss, **`+27.6524 km²` net**); Vegetation `248.31 → 215.31 km²` (`-33.0027 km²` net).
- **Model Disagreement:** Gain `IoU = 0.1225`, loss `IoU = 0.0785`; within-year class disagreement `23.85%` (2019) and `23.08%` (2024).

### 3.3 RQ3: Thermal Footprint, Associations, and Spatial Statistics

- **Landsat 8 LST (common 30 m support, `561,404` px):** `μ_2019 = 39.9704 °C`, `μ_2024 = 42.4383 °C` (`+2.4679 °C`).
- **500 m Grid (`1,929` eligible / `3,026` total cells):**
  - `ΔBuilt-up` vs `ΔAnomaly LST`: `r = -0.0197` (AE, `p = 0.387`), `r = -0.0132` (S2, `p = 0.562`).
  - `Mean Embedding Angle` vs `ΔAnomaly LST`: **`r = +0.1276`** (2 km CI `+0.0061` to `+0.2475`, `p = 1.86e-8`).
  - `Built-up Gain` vs `2024 LST`: **`r = +0.3683`** (AE), **`r = +0.4848`** (S2).
- **Spatial Clustering & Hotspots (9,999 permutations):**
  - Queen Global Moran's I (`p = 0.0001`): `ae_built_delta = 0.4062`, `s2_built_delta = 0.4492`, `mean_embedding_angle = 0.5481`, `anomaly_diff_c = 0.5625`.
  - Getis-Ord Gi* (BY FDR `q = 0.05`): `mean_embedding_angle` yielded **27 hotspots** and **11 coldspots**.
- **2024 Landsat 9 Sensitivity:** `landsat8_2024` (`42.45 °C`) vs `landsat9_2024` (`40.10 °C`) vs `pooled_l8_l9_2024` (`41.02 °C`, `702.25 km²`). Under `landsat9_2024`, `ΔBuilt-up` correlations shifted negative (`r = -0.105` AE, `-0.157` S2), underscoring sensitivity to acquisition timing.

---

## 4. Scientific Limitations & Interpretation

1. **No Independent Ground Truth (`REFERENCE_GROUND_TRUTH_UNAVAILABLE`):** Manual reference labeling was removed from the operational workflow; all accuracy and change figures reflect agreement with automated Dynamic World proxy models.
2. **Observational Thermal Findings:** Spatial associations do not establish causal urban heating; converting already-hot bare peri-urban land can yield high absolute 2024 LST with weak 5-year relative anomaly change (consistent with Mandal & Gnanasambandam, 2025).
3. **Thermal & Sensor Limits:** Landsat `ST_B10` reflects daytime overpass skin temperature (~100 m TIRS footprint on a 30 m grid), not near-surface air temperature or long-term climate trends.

---

## 5. Reproducibility & References

- **Software & Verification:** `pytest -q` (**139 passed**), `ruff check` (passed), 21/21 Phase 0–4 protected baseline hashes verified unchanged, Phase 6 QGIS/Streamlit bundle (`outputs/maps/phase6/phase6_bundle_index.json`), and Phase 7 archival manifest (`outputs/provenance/phase7_archival_manifest.json`).
- **References:** Brown et al. (2025) *AlphaEarth Foundations* (`arXiv:2507.22291v2`); Kanga et al. (2022) *Remote Sensing* 14(17); Keerthi Naidu & Chundeli (2023) *GeoJournal* 88; Mandal & Gnanasambandam (2025) *Environment and Planning B* 52(2); Olofsson et al. (2014) *RSE* 148; Roberts et al. (2017) *Ecography* 40(8).
