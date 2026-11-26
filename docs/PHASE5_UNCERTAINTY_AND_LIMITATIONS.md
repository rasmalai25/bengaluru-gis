# Phase 5 — Uncertainty, Sensitivities, and Scientific Limitations

1. **Proxy-supervised land cover (`P3-REF01`):** Independent ground-truth labels remain unavailable; all land-cover and transition covariates reflect model predictions trained on automated Dynamic World proxies.
2. **External data blocker:** Live Earth Engine credentials (`BENGALURU_EE_PROJECT` and OAuth/ADC) are not configured on this workstation, blocking real Landsat 8/9 and AlphaEarth angular-change acquisition.
3. **Thermal resolution:** Landsat Collection 2 `ST_B10` is distributed at 30 m from ~100 m native TIRS observations; 500 m aggregation respects this support, and 10 m detail is never inferred.
4. **Two-date & overpass limits:** March–May medians in 2019 and 2024 capture daytime satellite overpass skin temperature, not near-surface air temperature or long-term climate trends.
5. **Observational inference:** Spatial correlations, Moran's I, and Gi* hotspots are descriptive and cannot establish causal urban-heating effects.
6. **Landsat 9 sensitivity:** Landsat 9 is available only in 2024 and must remain a separate sensitivity check rather than replacing Landsat 8 in the primary 2019–2024 comparison.
