# Phase 5 — Thermal Method and Anomaly Formulation

Thermal associations and hotspots are descriptive and conditional on proxy-supervised land-cover predictions and Landsat observation support; independent physical validation and causal attribution are unavailable.

## Scope and Frozen Parameters

- **Study years:** 2019 and 2024
- **Season:** March 1 through May 31 (`[year-03-01, year-06-01)` half-open interval)
- **Primary sensor:** Landsat 8 Collection 2 Tier 1 Level 2 (`LANDSAT/LC08/C02/T1_L2`, `PROCESSING_LEVEL = L2SP`) in both years
- **Secondary sensitivity:** Landsat 9 (`LANDSAT/LC09/C02/T1_L2`, `L2SP`) in 2024 only
- **Configuration:** [phase5_thermal_v1.json](../configs/phase5_thermal_v1.json)

## Temperature Conversion and Compositing

Implemented in [landsat.py](../src/bengaluru_gis/thermal/landsat.py) and [composite.py](../src/bengaluru_gis/thermal/composite.py):

- `LST_K = ST_B10 * 0.00341802 + 149.0`
- `LST_C = LST_K - 273.15`
- Same-day overlapping scenes are deduplicated deterministically (`deduplicate_by_date`) before computing per-pixel medians (`temporal_median_lst`), requiring at least **3 unique valid dates** per pixel.
- Effective thermal footprint is ~100 m on a nominal 30 m Level-2 grid; 10 m land-cover pixels are never treated as 10 m observed thermal detail.

## Common Two-Year Support and City-Demeaned Anomalies

On the paired two-year common thermal mask (`valid_2019 & valid_2024`):

- `mu_2019` = area-weighted mean `LST_2019`
- `mu_2024` = area-weighted mean `LST_2024`
- `Anomaly_2019 = LST_2019 - mu_2019`
- `Anomaly_2024 = LST_2024 - mu_2024`
- `RawDifference = LST_2024 - LST_2019`
- `AnomalyDifference = Anomaly_2024 - Anomaly_2019 = RawDifference - (mu_2024 - mu_2019)`

The constant-offset identity is verified numerically in `compute_common_support_and_anomalies`.
