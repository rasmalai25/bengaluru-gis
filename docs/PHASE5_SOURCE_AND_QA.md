# Phase 5 — Source Selection and Thermal QA

## Mandatory Landsat Level-2 QA Rules

Implemented in `bengaluru_gis.thermal.landsat.qa_mask_components` and `build_landsat_ee_collection`:

1. **Processing level:** `PROCESSING_LEVEL == "L2SP"` only (`L2SR` excluded).
2. **`QA_PIXEL` bits 0–5:** Reject Fill (bit 0), Dilated Cloud (bit 1), Cirrus (bit 2), Cloud (bit 3), Cloud Shadow (bit 4), and Snow (bit 5) via bitmask `63` (`0b111111`). **Water pixels (bit 7) are preserved** when all other criteria hold.
3. **`QA_RADSAT`:** Require `QA_RADSAT == 0`.
4. **`ST_QA`:** Require `0 <= ST_QA * 0.01 <= 3.0` K.
5. **`ST_CDIST`:** Require `ST_CDIST * 0.01 >= 1.0` km.
6. **`ST_B10`:** Require positive finite DN and decoded temperature within `[-50.0, 90.0]` °C.

## Executed Real-Data Results

- **Stage 5.0 (`gate_f5ebbf33e596bc0e`):** `PASSED` — validated 21 protected Phase 0–4 files, 13 aligned rasters (`EPSG:32643`, `(3500, 4000)`), and 3,021 Phase 4 500 m cells.
- **Stage 5.1 Smoke (`landsat_smoke_acd7f247be584451`):** `PASSED` — `LC08_144051_20190313` (1,089/1,089 valid, mean `39.09 °C`) and `LC08_144051_20240326` (553/1,089 valid after `ST_QA`/`ST_CDIST` QA, mean `37.72 °C`).
- **Stage 5.1–5.2 Full Acquisition (`thermal_acquire_01d308affb555b33`):** `PASSED` — 17 Landsat scenes total (`5` L8 2019, `6` L8 2024, `6` L9 2024) + full-city AlphaEarth 2019–2024 angular change (`7,113,671` valid 10 m pixels on Mask C).
  - **2019 L8 valid 30 m pixels:** `758,735 / 790,673` (95.96%)
  - **2024 L8 valid 30 m pixels:** `570,513 / 790,673` (72.16%)
  - **Two-year common L8 support:** `561,404 / 790,673` (71.00%), `μ_2019 = 39.9704 °C`, `μ_2024 = 42.4383 °C`, anomaly identity max abs error `5.84e-07 °C`.
