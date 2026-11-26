# Phase 3 observed results

**Performance measured against automated proxy labels; not independently validated land-cover accuracy.**

## Verified engineering

The frozen boundary, protocol, PDFs, Phase 1 exports, Phase 2 pairs and Phase 2A artifacts were rehashed. Independent checks confirmed 90 full rasters, 26,123 archived paired features, 112 archived batches and 948 quarantined seam site-years. The earlier exact uncertainty remains recorded for fractional weighting outside the checked graph. [Previous-phase audit](PHASE3_PREVIOUS_PHASE_AUDIT.md)

The automated training union contains 30,827 paired site-years. It reuses 23,311 verified AlphaEarth vectors and adds 7,516 authenticated vectors. Calibration matches 1,058 site-years, including 1,039 new vectors. Final matching adds 1,029 vectors after the unlock. The independent spatial audit found zero point overlap, 50 m minimum within-class spacing and minimum distances of 510.10 m (train/calibration), 510.00 m (train/final) and 520.86 m (calibration/final). [Spatial audit](../data/interim/phase3/spatial_744b6baf499b3875/manifest.json) · [Training match](../data/interim/phase3/matched_train_f64346a010c7174f/manifest.json) · [Model freeze and final unlock](../data/interim/phase3/unlock_27141cb95fe0185f/manifest.json)

## Support and actual fits

| Primary training candidates | 2019 | 2024 |
|---|---:|---:|
| Built-up | 1,331,559 | 1,828,983 |
| Vegetation | 175,025 | 202,945 |
| Water | 8,226 | 10,706 |
| Bare/open | 3,439 on 17 blocks | 2,886 on 20 blocks |

The frozen Dynamic World baseline has no legitimate four-class budget. The conservative automatic recipe reaches 50 labels per class across both years and all ten seeds. Temporal, spectral corroboration, exploratory, and the water-packing alternative reach 50 and 100. Classes 1–3 use the frozen proxies, and class 4 requires the versioned automatic evidence. Water's larger packed draws alone cannot rescue the class-4 200/300/500 support. [Class support and feasibility manifest](../data/interim/phase3/design_train_55478de97fe9a3b0/manifest.json)

All 1,080 feasible fits completed and were evaluated in calibration and final partitions. There are 360 fits per classifier, equally split by family and year. Exactly 2,520 combinations have unsupported budgets or label strategies, and there are zero failed supported fits. Fit wall time was 233.7 seconds including scheduling and model writes. [Execution plan and model manifest](../data/interim/phase3/models_7bdfe76d409880ba/manifest.json) · [Calibration report](../data/interim/phase3/evaluate_calibration_33b829e3df290ddc/manifest.json)

## Held-out proxy agreement

Final evaluation includes 515 site-years in 2019 and 514 in 2024. The year-specific counts are 200/200/82/33 and 200/200/86/28 for built-up, vegetation, water and bare/open. Bare/open occupies six tested blocks in 2019 and eight in 2024. Water occupies five in each. All model comparisons for a year use the same targets. [Verified final report, per-seed metrics, confusion matrices and predictions](../data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json)

| Primary RF, final proxy agreement | Labels per class | AlphaEarth macro F1 | Sentinel-2 macro F1 | Paired difference, mean (95% block interval) |
|---|---:|---:|---:|---|
| 2019 | 50 | 0.9343 | 0.8893 | +0.0450 (0.0160 to 0.0814) |
| 2019 | 100 | 0.9353 | 0.8974 | +0.0380 (0.0096 to 0.0758) |
| 2024 | 50 | 0.9198 | 0.8850 | +0.0348 (0.0072 to 0.0647) |
| 2024 | 100 | 0.9188 | 0.8687 | +0.0502 (0.0217 to 0.0827) |

The block intervals jointly resample the 39 and 42 available final blocks using bootstrap seed 3703. The same block draw applies to each family and seed. Of 999 requested replicates, 996 in 2019 and 993 in 2024 retained all four classes. The paired seed median and SD are in the detailed tables. They describe seed variation on the same target geography. [Paired block results](../data/interim/phase3/evaluate_final_81ce502b28159edf/paired_block_bootstrap.csv)

At 100 labels per class, the observed AlphaEarth and Sentinel RF balanced accuracies against proxies are 0.9725 versus 0.9381 for 2019, and 0.9700 versus 0.9339 for 2024. AlphaEarth mean macro F1 at 50 is higher than the Sentinel mean at 100 in both years. Both families already exceed the prespecified 0.70 and 0.80 proxy-F1 thresholds at 50, so the threshold comparison does not resolve a difference in labels required. Only two budgets were observed, and Sentinel RF macro F1 decreases with the larger budget in 2024. These data support no extrapolation to unseen budgets. [Learning curves](../outputs/figures/phase3_bbmp_auto_proxy_v1/phase3_proxy_learning_curves.png) · [Observed crossings](../data/interim/phase3/evaluate_final_81ce502b28159edf/observed_label_efficiency.csv)

At 100 labels per class, the mean final proxy macro F1 for logistic regression is 0.9591/0.8937 (AlphaEarth/Sentinel) in 2019 and 0.9503/0.8726 in 2024. For k-NN it is 0.9581/0.8806 and 0.9363/0.8597. These results do not change the prespecified RF map selection.

At the RF 100-label budget, bare/open F1 is 0.816/0.791 in 2019 and 0.752/0.685 in 2024 (AlphaEarth/Sentinel). Mean built-up-to-bare confusion across the ten seed predictions rises from 12.8/16.6 in 2019 to 16.6/25.4 in 2024 out of 200 tested built-up proxy targets each year. Water F1 ranges from 0.996 to 1.000 on only five test blocks per year. [Per-class figures](../outputs/figures/phase3_bbmp_auto_proxy_v1/phase3_proxy_per_class.png) · [Confusion table](../data/interim/phase3/evaluate_final_81ce502b28159edf/proxy_confusions.csv)

## Cross-source consistency and sensitivity

WorldCover 2020 matches 20 of the 33 final 2019 bare/open targets. WorldCover 2021 matches 1 of 28 final 2024 bare/open targets. Water matches are 44/82 and 78/86. These are date-mismatched comparisons between modeled products, with a large class-4 conflict in the 2024 interpretation. They cannot identify which product is correct. [WorldCover context table](../data/interim/phase3/evaluate_final_81ce502b28159edf/worldcover_context.csv)

For final 50-label RF runs, the mean across each alternative's ten seeds ranges from 0.933–0.937 on AlphaEarth and 0.889–0.892 on Sentinel in 2019, and 0.918–0.926 on AlphaEarth and 0.873–0.888 on Sentinel in 2024. This is an observed sensitivity range of means. It does not pool alternative labels into a new target or support independent calibration. The extra water order is separately tagged. [Full learning table](../data/interim/phase3/evaluate_final_81ce502b28159edf/learning_curves.csv)

The authenticated Jan–Feb/Mar–Apr test kept the Sentinel RF weights fixed on one 1 km tile in each year. Against the Jan–Apr inputs, the two halves changed predictions at 14.11%/13.55% of paired pixels in 2019 and 12.50%/10.46% in 2024. Each comparison has 10,000 paired pixels. This is a bounded sensitivity to season with fixed RF weights. [Seasonal sensitivity](../data/interim/phase3/seasonal_e72a4af017e30b4b/manifest.json)

## Independent accuracy and unavailable experiments

The original reference frame remains `REFERENCE_GROUND_TRUTH_UNAVAILABLE`. No independent accuracy, area correction, urban-expansion estimate, temperature analysis or change detection was performed. Budgets of 200, 300 and 500 remain recorded as infeasible where four classes cannot satisfy the frozen draws.

## Verified inference and technical readiness

**Proxy-supervised land-cover classification — independent ground-truth validation unavailable.**

All four model products passed bounded inference followed by 45/45 citywide tiles per product. The run checked the exact EPSG:32643 grid, predictor-specific validity mask, source and model identity, class range, separate score nodata, and file hashes. The four RFs use the frozen pre-evaluation mapping budget of 100 and seed 11.

| Year | Feature family | Model ID | Valid predictions |
|---|---|---|---:|
| 2019 | AlphaEarth | `ecf9c105f7b1f6c08f091964` | 7,115,983 |
| 2019 | Sentinel-2 | `01181eb1c449dcba1374c8cc` | 7,115,063 |
| 2024 | AlphaEarth | `2cea528b0316e87c36c84348` | 7,115,983 |
| 2024 | Sentinel-2 | `805ebc416a1a254bc555b571` | 7,113,879 |

The model families disagree on 1,696,979 of 7,115,063 shared valid pixels (23.85%) in 2019 and 1,641,917 of 7,113,879 (23.08%) in 2024. These are within-year model disagreements. The ten aligned QGIS GeoTIFFs include four class mosaics, four maximum uncalibrated score mosaics and two paired disagreement mosaics. [Full tile manifest](../data/interim/phase3/maps_7b9e16d6c2916129/manifest.json) · [QGIS layer index](../outputs/maps/phase3/maps_7b9e16d6c2916129/layer_index.json) · [Mosaic checksums](../data/interim/phase3/mosaics_c37b12102a17a696/manifest.json)

**`CONDITIONAL_GO_PHASE_4`.** The verified paired maps and metrics support technically reproducible analysis of proxy-model predictions. Any Phase 4 interpretation must carry forward the proxy, source-dependence, season and cross-source limitations. Independently validated change estimates remain unavailable. [Readiness and defect register](../data/interim/phase3/report_0afe86ebd8dde38e/manifest.json)
