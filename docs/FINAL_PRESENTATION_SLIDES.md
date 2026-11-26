# Final Presentation Slide Deck (DAS 703)

## Slide 1 — Title
- **Title:** Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features
- **Authors:** Utkarsh Rastogi (BT2024119), Harshil Srivastav (BT2024187), Abhyudaya Singh (BT2024180) · GIS (DAS 703)

## Slide 2 — Problem & Research Questions
- Repeated supervised urban mapping is label-intensive.
- **RQ1:** How do AlphaEarth 64-D embeddings compare with Sentinel-2 spectral features across label budgets?
- **RQ2:** Where did Bengaluru change (2019–2024), and which transitions dominate?
- **RQ3:** Do areas of greater change coincide with higher or increasing Landsat LST at 500 m?

## Slide 3 — Study Area & Spatial Design
- Fixed DataMeet 2012 BBMP boundary (`711.5943 km²`, `EPSG:32643`).
- `10 m` classification grid, `500 m` thermal/association grid (`3,026` clipped cells), `2 km` spatial holdout/bootstrap blocks (`250 m` exclusion buffers).

## Slide 4 — Data & Methods Pipeline
- **Predictors:** AlphaEarth V1 annual embeddings (`A00`–`A63`) vs. Sentinel-2 L2A Jan–Apr median + NDVI/NDBI/MNDWI (Cloud Score+ & SCL masked).
- **Labels:** Automated Dynamic World proxy protocol (`bbmp_auto_proxy_v1`; independent human reference unavailable).
- **Thermal:** Landsat 8 Mar–May `L2SP` (`QA_PIXEL` 0–5, `QA_RADSAT=0`, `ST_QA<=3K`, `ST_CDIST>=1km`, `>=3` dates) + Landsat 9 2024 sensitivity.

## Slide 5 — RQ1 Results: Proxy Accuracy & Label Efficiency
- **2019 RF Macro F1:** AlphaEarth `0.9343` (50) / `0.9353` (100) vs Sentinel-2 `0.8893` (50) / `0.8974` (100).
- **2024 RF Macro F1:** AlphaEarth `0.9198` (50) / `0.9188` (100) vs Sentinel-2 `0.8850` (50) / `0.8687` (100).
- AlphaEarth at 50 labels/class beats Sentinel-2 at 100 labels/class in both years.
- *Figure:* `outputs/figures/phase3_bbmp_auto_proxy_v1/phase3_proxy_learning_curves.png`

## Slide 6 — RQ2 Results: 2019–2024 Land-Cover Transitions
- Net built-up gain on Mask C (`7,113,671` px): **`+12.27 km²`** (AlphaEarth) vs **`+27.65 km²`** (Sentinel-2), mostly from vegetation.
- Concentrated in **East sector** and **10–15 km peri-urban ring**.
- Spatial agreement on exact gain pixels is low (`IoU = 0.1225`).
- *Figures:* `outputs/figures/phase4/figures_d949463f0bd8c9b7/built_up_gains_losses.png`, `transition_matrices.png`

## Slide 7 — RQ3 Results: 2019 & 2024 Landsat 8 LST
- Common 30 m support (`561,404` px, 71% of BBMP): `μ_2019 = 39.97 °C` → `μ_2024 = 42.44 °C` (`+2.47 °C`).
- City-demeaned anomalies isolate local thermal shifts from citywide seasonal offsets.
- *Figures:* `outputs/figures/phase5/phase5_lst_2019_2024.png`, `phase5_lst_differences.png`

## Slide 8 — RQ3 Results: 500 m Thermal Associations
- `1,929` eligible 500 m cells (`190` 2 km blocks, `2,000` paired bootstrap reps):
  - `ΔBuilt-up` vs `ΔAnomaly LST`: `r = -0.0197` (AE), `r = -0.0132` (S2).
  - `Mean Embedding Angle` vs `ΔAnomaly LST`: **`r = +0.1276`** (`p = 1.86e-8`).
  - `Built-up Gain` vs `2024 LST`: **`r = +0.3683`** (AE), **`r = +0.4848`** (S2).
- *Figures:* `outputs/figures/phase5/phase5_primary_scatterplots.png`, `phase5_builtup_lst_overlay.png`

## Slide 9 — RQ3 Results: Spatial Autocorrelation & Hotspots
- **Global Moran's I (Queen, 9,999 perms, `p = 0.0001`):** `0.406` (`ae_built_delta`), `0.449` (`s2_built_delta`), `0.548` (`mean_embedding_angle`), `0.562` (`anomaly_diff_c`).
- **Local Getis-Ord Gi* (BY FDR `q = 0.05`):** `27` hotspots & `11` coldspots for `mean_embedding_angle`.
- *Figure:* `outputs/figures/phase5/phase5_gi_star_hotspots.png`

## Slide 10 — Sensor & Coverage Sensitivity (Landsat 9)
- 2024 L8 (`42.45 °C`) vs L9 (`40.10 °C`) vs Pooled (`41.02 °C`, `702.25 km²`).
- Acquisition-date differences shift `ΔBuilt-up` correlations, highlighting overpass-timing sensitivity.
- *Figures:* `outputs/figures/phase5/phase5_landsat9_sensitivity.png`, `phase5_thermal_qa_coverage.png`

## Slide 11 — Interactive Dashboard & QGIS Deliverables
- 6-view Streamlit dashboard (`src/bengaluru_gis/dashboard/app.py`) + validated QGIS GeoTIFF/GeoPackage bundle (`outputs/maps/phase6/qgis_phase6_layer_index.json`).

## Slide 12 — Limitations & Scientific Rigor
- No independent manual ground truth (`REFERENCE_GROUND_TRUTH_UNAVAILABLE`).
- Observational associations ≠ causal urban-heating proof.
- Landsat 30 m / ~100 m TIRS skin temperature ≠ air temperature.
- **Reproducibility:** 139 automated tests passing, SHA-256 manifests across Phases 0–7.
