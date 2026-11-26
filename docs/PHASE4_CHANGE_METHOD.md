# Phase 4 — Change method and common-mask audit

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Phase 4 compares model-predicted 2019 and 2024 land-cover states within the historical 2012 BBMP boundary. Class definitions are 1 built-up, 2 vegetation, 3 water and 4 bare/open. Analyses use the original raster grid and centers, with zero class/transition nodata and 255 binary nodata. Mask A intersects the two AlphaEarth epochs. Mask B intersects the two Sentinel epochs. Mask C intersects all four and is the sole denominator for primary family comparisons. The own-family transition GeoTIFFs preserve A or B. To derive the matched view in QGIS, intersect them with the C mask.

| mask | valid_pixels | valid_km2 | excluded_inside_bb_municipal_pixels |
| --- | --- | --- | --- |
| A | 7115983 | 711.5983 | 0 |
| B | 7113671 | 711.3671 | 2312 |
| C | 7113671 | 711.3671 | 2312 |

The raster-center area is 711.5983 km², and the projected vector area is 711.594262867 km². Each eligible center contributes 100 m² (0.0001 km²) using the native grid area. B and C have the same membership because AlphaEarth covers all supported BBMP centers. Missing contributors use a bit code with weights 1, 2, 4 and 8 for AlphaEarth 2019, AlphaEarth 2024, Sentinel 2019 and Sentinel 2024. Boundary-partial cells carry both within-boundary missingness and out-of-boundary counts.

| missing_map_bits | pixels |
| --- | --- |
| 0 | 7113671 |
| 4 | 208 |
| 8 | 1392 |
| 12 | 712 |

Stable encoding is 10 × old code + new code. Row and column sums match independently counted year-specific classes. For each class, gain = column total minus persistence and loss = row total minus persistence. All class net counts sum to zero on each fixed footprint. For the five-year interval the annual area summary is net area ÷ 5. The separate compounded summary is (2024 built-up ÷ 2019 built-up)^(1/5) − 1 where defined. These summaries describe endpoint differences over a five-year interval.
