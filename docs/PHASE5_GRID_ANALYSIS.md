# Phase 5 — 500 m Spatial Grid Integration

Implemented in [grid.py](../src/bengaluru_gis/thermal/grid.py).

## Grid Construction and Eligibility

- **Lattice:** `EPSG:32643`, `500 m` cells anchored at origin `(0, 0)`, clipped to the frozen 2012 BBMP polygon (`bbmp_2012.geojson`, `711.5943 km²`).
- **Sliver rule:** Cells with `clipped_fraction < 0.50` (`clipped_area_m2 < 125,000 m²`) are excluded from primary inferential analysis (`exclusion_reason = "sliver_below_50pct"`).
- **Joint support rule:** Eligible cells must also have `joint_coverage >= 0.70` of their clipped area covered simultaneously by valid two-year thermal support, both Phase 4 land-cover families (`Mask C`), and valid AlphaEarth angular change (`exclusion_reason = "joint_coverage_below_70pct"` otherwise).
- **Retention:** Excluded cells remain in the exported GeoPackage, CSV, and Parquet tables with `NaN` primary metrics and explicit coverage fractions and exclusion reasons.

## Area-Weighted Aggregation

- 30 m thermal rasters and 10 m land-cover/embedding rasters are aggregated using exact pixel-to-clipped-cell area overlap weights (`_pixel_overlap_weights`), never treating 10 m pixels as independent thermal observations.
