# Phase 3 automated-label protocol

**Protocol:** `bbmp_auto_proxy_v1`  
**Authority:** user-directed methodological change, 2026-11-24  
**Status of independent reference evidence:** `REFERENCE_GROUND_TRUTH_UNAVAILABLE`  
**Configuration:** [versioned JSON](../configs/phase3_auto_proxy_v1.json)

The project owner removed manual annotation from the operational workflow. The original independent-reference design, files and workbench remain archived. The separate 40 paired calibration sites, 120 paired final sites and 320 reserves receive no automatic labels. Replacing their observations would change the meaning of that original frame.

## Label sources and rules

Classes 1–3 inherit explicitly eligible frozen Dynamic World proxies. Class 4 is attempted through same-year soft Dynamic World probabilities and repeated support within the year. All automatic variants require common predictor validity, allowed geographic interiors, no independent reference or quarantine coordinates, and one target per location. Bare/open requires an annual class-4 winner, at least six dates, at least three observed quarters, and the archived 3×3 winner homogeneity flag.

| Strategy | Minimum annual bare | Minimum top-two margin | Minimum share of dates won | Quarters required above threshold | Minimum daily peak |
|---|---:|---:|---:|---|---:|
| Primary temporal | 0.34 | 0.06 | 0.50 | 2 at 0.31 | 0.44 |
| Conservative | 0.41 | 0.10 | 0.63 | 2 at 0.36 | 0.50 |
| Exploratory | 0.29 | 0.035 | 0.38 | 2 at 0.27 | 0.40 |

The frozen Dynamic World threshold stays 0.70. The trailing alternatives vary the temporal and confidence rules jointly. The spectral corroboration sensitivity also requires same-year NDVI < 0.35, MNDWI < −0.04 and a bare-soil index > 0.02, conditional on the primary bare rule. Its use of a predictor family as evidence is a direct dependency and disqualifies it as an independent validation target. The separately identified water variant keeps the same target rules and changes only the class-3 sampling order. The 50 m spacing and per-budget block caps still apply. WorldCover affects none of these targets.

Source and date dependencies are explicit. Dynamic World is modeled from Sentinel-2 L1C. The comparison Sentinel predictor uses the same sensor family, L2A reflectance, Cloud Score+ and the frozen Jan–Apr median. AlphaEarth supplies whole-year representations and can share observations or source errors with the optical products. The exact encoders' per-pixel source mix is unavailable. Neither predictor has a uniform day-of-year interpretation. WorldCover maps 2020 and 2021 share satellite inputs and are temporally mismatched. Use them only for context about source agreement on sampled points. [Dynamic World catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) · [AlphaEarth catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL) · [WorldCover 2020](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v100) · [WorldCover 2021](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200)

## Evaluation tiers

1. **Engineering correctness.** Raster and source hashes, native and requested grids, coordinates, schema, distinct split permissions, identical predictors' training IDs, independent final unlock, and checksummed model files.
2. **Held-out proxy agreement.** Classes are defined by the same fixed primary recipe in frozen calibration and final blocks. Records are `AUTO_PROXY_VALIDATION` and `AUTO_PROXY_TEST`; training records use `AUTO_PROXY_TRAIN`. The final target is constructed after the model and calibration manifests are frozen. Maximum test size is 200 per class/year, and sparse classes can contribute fewer. Exact targets and class-specific support are reported. **Performance measured against automated proxy labels; not independently validated land-cover accuracy.**
3. **Context consistency.** WorldCover classes are mapped where their definitions are comparable. Unmapped classes remain explicit, and dates are reported separately. Disagreements may reflect time, resolution, or model definitions.
4. **Robustness.** Compare temporal rules, Sentinel corroboration, ordered water packing, budgets, models, fixed seeds, and paired geographic block resampling. A bounded same-year Sentinel test compares Jan–Feb and Mar–Apr inputs against Jan–Apr with fixed RF weights. Full alternate season fits are outside the completed matrix. The archive also contains bounded 20 m and SCL-only preprocessing sensitivities.
5. **Independent validation.** The original reference frame is retained separately as `REFERENCE_GROUND_TRUTH_UNAVAILABLE`. No calibrated probabilities, independent accuracy, or true area estimates follow from this protocol.

Seeds repeat alternative training draws against the same fixed geography. Paired differences compare the two families' predictions on the same observations. The paired block bootstrap draws 999 resamples with seed 3703 and jointly resamples final blocks across seeds. It treats seed variation as repeated training, with no claim of independent geographic replication. The observed budgets alone define any label-efficiency crossing.
