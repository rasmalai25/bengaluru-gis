# Scientific and engineering decisions

These Phase 0 defaults were selected before experimental results.

| Decision | Alternatives | Rationale and tradeoff | Implication |
|---|---|---|---|
| Freeze DataMeet 2012 historic BBMP union | Current GBA, historical OSM, GADM district, metro region | City-level historical scope aligned to objective. Community geometry trades survey precision for open reproducibility. Post-2024 geography and broader boundaries change the target population. | Hash audited polygon across both years. Document a separate boundary sensitivity if needed. |
| Use EPSG:32643, aligned 10 m and 500 m | WGS84 degree grid, Web Mercator, national/equal-area projection | Local UTM in metres makes alignment and small-area measurements practical. Local projected area differs slightly from geodesic area. | Preserve CRS/affine at every handoff. Keep thermal at native product support before aggregation. |
| Seasonal Sentinel-2, annual AlphaEarth | Annual optical only; a no-indices baseline | Same-season improves cross-date optical comparison. Annual embedding is supplied at a different time and sensor support. | Interpret the result as a representation comparison and report annual optical/20 m only if implemented as sensitivity. |
| Cloud Score+ joined with SCL | QA60 alone, SCL alone, cloud probability | Stable cross-year method and explicit shadows. Join gaps are possible. | Report match counts and an SCL-only sensitivity. |
| Dynamic World grouped probabilities and stability as proxy labels | Majority vote, ESA WorldCover, use product as truth | Date and seasonal consensus improve repeatability. Stricter rules omit difficult areas. | Separate independent review and report class and spatial coverage. |
| 2 km blocks, 250 m exclusion, ten matched repetitions | Random pixel split, independent family sampling, leave-one-region-out | Reduced nearby leakage and paired variance. Rare class budgets may be unavailable. | Freeze block IDs and budgets, report infeasibility and spatial support. |
| RF primary; fixed linear and k-NN probes | Tuned model search, one family-specific classifier | Fixed model isolates part of the representation difference and avoids choosing after test results. | Report predictor order, explicit hyperparameters and time. |
| Threshold on separate paired reference calibration | Arbitrary global cutoff, tune on final sample | Threshold should correspond to reviewed cover change. Calibration sample may be sparse. | Continuous angles always available after Phase 4. Binary metrics stay pending when evidence is insufficient. |
| Landsat 8 primary both years | 8+9 pooled in 2024, mixed seasons | Better sensor comparability, potentially fewer valid dates. | Report sensor/time coverage and 2024 sensor sensitivity. |
| Batch EE + local scientific Python | All local, all GEE, giant notebook | Server sampling and imagery handling reduce data movement. Local setup supports matched scikit-learn inference and inspection. | 512² raster windows, task metadata and checksummed exports. |
| Stage manifests and independent dashboard | Always recompute, store opaque results | Reproducibility, usable cache and auditable scope at low complexity. | Reuse validated manifests only. Phase 6 dashboard consumes closed contracts. |
| Windows CPython venv with tested pins | Conda, system packages, GPU | Binary wheels installed with pip on this host. venv isolates native libraries. | Preserve Windows lock, defer Streamlit, geemap, PySAL, plotting and other dependencies until their stages. |

Phase 1 followed these scientific defaults. Authenticated synchronous tiles to local disk replaced the optional batch destination for the primary acquisition, which avoids provisioning a bucket or relying on Drive access. This is a change to transport only. The full empirical proxy audit found no eligible bare/open pixels in either year. That result is recorded in [Phase status](PHASE_STATUS.md) as a Phase 2 feasibility blocker. No change to the frozen protocol has been adopted.

Phase 2 measured support using the fixed spatial split and produced the [proposed reviewed class-4 amendment](BARE_OPEN_AMENDMENT.md). Daily scores on the selected review subset were also weak. The proposal requires high-resolution, dated human evidence and a separate run ID and preserves the original baseline. It remains unapproved. The independent reference frame and all final sites remain unavailable to training.

## 2026-11-21 · Exploratory training recovery

Retain the original sampler and class-eligibility thresholds. Treat the water minimum-degree packing as a diagnostic. Treat 2020/2021 WorldCover as contextual retrieval evidence. Reserve approval, the optional reviewed-water scope, and any effective change to the sampler for explicit human decisions. Keep the independent reference frame with its original weights and review obligations. See the [decision requirements](BARE_OPEN_AMENDMENT.md).

## 2026-11-21 · Eastern scene-edge weighting and operational review

Earth Engine's weighted band sum scales probabilities at the first native T43PHQ column. A diagnostic unweighted variant reproduces the native values. Record the discrepancy as a source-graph semantics difference, preserve the frozen weighted baseline, and retain the recovery quarantine. Operations now prioritize class-4 confirmation at 50 labels and keep any water strategy in a separate human decision. [Phase 2B runbook](PHASE2B_REVIEW_AND_VALIDATION.md)

## 2026-11-24 · User-directed automated proxy experiment

Manual annotation is removed from the operational workflow. The original human-reference study and approval workflow remain archived. Use repeated same-year Dynamic World evidence for the primary class-4 proxy and keep ancillary WorldCover comparisons contextual. Freeze geography, recipes and fitted models before final access. Retain independent accuracy as unavailable. [Versioned protocol](PHASE3_AUTOMATED_LABEL_PROTOCOL.md)
