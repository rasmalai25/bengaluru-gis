# Phase 3 technical handoff

This report covers the 2019 and 2024 historical BBMP experiment as executed on 2026-11-24. The operative protocol is the explicitly user-directed automated v1. **Performance measured against automated proxy labels; not independently validated land-cover accuracy.**

## A — Previous-phase verification

| Phase | Status | Expected and observed evidence |
|---|---|---|
| 0 | Pass | Fixed 2012 BBMP footprint, valid EPSG:32643 geometry and authenticated catalog. Exact boundary digest matches. Recomputed area 711.594262867 km². Eleven applicable collection-year checks passed. The expected Landsat 9 date exception is recorded. |
| 1 | Pass | All 90 rasters decoded with the expected grid and QA. There are 7,115,983 BBMP centers each year. AlphaEarth coverage is 100% per year. Common valid support is 7,115,063 and 7,113,879, equivalent to 99.9871% and 99.9704%. Independent authenticated checks matched 96 archived feature/QA bands per year at the same grid center. |
| 2 | Pass | Expected 214 frozen blocks (128/43/43), 400 budget rows and 112 batches. The batch union reconstructs all 26,123 paired rows. Both feature orders, label coordinates, permitted geography, training spacing and local Sentinel values were audited. |
| 2A | Pass for candidate discovery | Expected 5,000 unreviewed unique site-years. All 5,000 and the 400 forecast rows were present, and all retrieval shard counts reproduced. No archived independent reference or seam crossing. |
| 2B | Pass with quarantine | Reproduced 474 weighted-score centers per year. Full native vector scan plus 23,592 authenticated transect comparisons and 224 reconstructed date-mosaic controls. The original mask, affine, and controlled correction agree to the documented tolerances. |

[Previous-phase audit and red-flag details](PHASE3_PREVIOUS_PHASE_AUDIT.md) · [Machine audit manifest](../data/interim/phase3/audit_6c29b45401ed92e9/manifest.json)

## B — Suspicious findings

- **Bare/open.** Annual maxima 0.63896 and 0.62001 rule out all frozen 0.70 labels. Nine-vector normalization residual is at most 5.72 × 10⁻⁵. The native date/quarter checks show equal-quarter aggregation reproduces the archive. It can shift scores versus an all-dates mean, and does not certify historical cover.
- **Eastern seam.** Expected provider mask semantics were applied where grouping required unweighted sums. All 948 affected site-years are excluded. The controlled unweighted comparison corrects the derived diagnostic without altering any baseline data.
- **Water.** Frozen cap/spacing/sampler draws at 500 are 302–316 and 392–408. Extra order and packing yield 435–438 and 500. This is a same-label design sensitivity with no proof of optimality.
- **Built-up.** Candidate eligibility increased by 1,088,200 center-years from 2019 to 2024. Annual winning sites and the conditional selection rate both changed. Built-winner mean date counts declined (22.81 to 16.06), while mean quarter coverage rose (2.77 to 3.46). This comparison measures proxy eligibility only.
- **Circularity and leakage.** Train/calibration/final locations are spatially separate, the primary target is frozen before final access, and both predictor families use identical site/year/class rows. The common Dynamic World product creates source dependence. WorldCover dates are out-of-year and cannot authorize a class or change model selection.
- **Coverage versus tests.** Tests verify software contracts. The genuine integrations separately verify asset access, coordinates, data, metrics and maps. Neither constitutes independent validation.

## C — Exact corrections

1. `src/bengaluru_gis/classification/models.py::save_model` loses one digest when multiple source files have the same basename. The focused fixture failed before the change and passed after using relative keys for collisions. No previous research numbers were changed.
2. The frozen `labels/dynamic_world.py::_scores` weighted sum attenuates T43PHQ probabilities at the first native column. `phase3/remote.py` isolates a correction by unweighted band grouping and independent equal-quarter reconstruction. The old/natural results reproduce, and the corrected maximum deviation is 5.96 × 10⁻⁸. Frozen raster files are preserved. The design keeps the verified quarantine.
3. `classification/models.py::fit_model` now admits the explicit real `AUTO_PROXY_TRAIN` path only with a valid protocol digest and training split. Tests verify rejection of test roles, matching exact coordinates, and deterministic RF/logistic/k-NN predictions. Existing review and synthetic modes retain their eligibility.
4. `classification/inference.py::infer_city` keeps the previous serial default and adds bounded tile concurrency. The automatic path tags GeoTIFFs with the protocol and caveat. The mask test fails on any unexpected valid footprint. These changes allow automated runs with explicit provenance and avoid modifying historical map outputs.

## D — Automated protocol

The v1 temporal recipe supplements only class 4. Classes 1–3 inherit eligible frozen targets. Class 4 must be a homogeneous same-year annual winner with at least six dates, three observed quarters, a margin ≥0.06, at least 50% date wins, a daily peak ≥0.44, annual probability ≥0.34 and two quarterly scores ≥0.31. The separately tagged sensitivities use a conservative or exploratory temporal rule, spectral corroboration, or alternative water packing. Test and calibration labels use the fixed primary rule in their own frozen blocks. This is spatial independence within products that remain statistically dependent. [Configuration](../configs/phase3_auto_proxy_v1.json) · [Method and source dependencies](PHASE3_AUTOMATED_LABEL_PROTOCOL.md)

## E — Feasibility

| Class | 2019 primary pool | 2024 primary pool |
|---|---:|---:|
| Built-up | 1,331,559 | 1,828,983 |
| Vegetation | 175,025 | 202,945 |
| Water | 8,226 | 10,706 |
| Bare/open | 3,439 / 17 blocks | 2,886 / 20 blocks |

Across the ten frozen seeds both years support 50 and 100 under the primary recipe and the spectral, exploratory and water-order alternatives. Conservative supports 50 only. The frozen DW four-class baseline is unavailable. Exact higher budget draws remain visible in the feasibility records. The minimum across selected geographic pairings is 510 m between train and final, 510.10 m train/calibration and 520.86 m calibration/final. All three have 50 m minimum same-class draw spacing. [Candidate and feasibility manifest](../data/interim/phase3/design_train_55478de97fe9a3b0/manifest.json) · [All nested prefixes](../data/interim/phase3/spatial_744b6baf499b3875/manifest.json)

## F — Actual model experiments

1,080 eligible fits verified, 360 each for RF, logistic regression and k-NN. There are zero failed fits and 2,520 explicitly unsupported grid combinations. Every run uses measured satellite predictors and automated labels. Model parameters, training identity, fit times, inference times, file size, support, prediction distribution and confusion cells are linked in the manifests. The mapping selection is RF, budget 100, seed 11, set before reading final labels. [Model manifest](../data/interim/phase3/models_7bdfe76d409880ba/manifest.json) · [Signed-by-hash final unlock](../data/interim/phase3/unlock_27141cb95fe0185f/manifest.json) · [Final evaluation](../data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json)

## G — Statistical results

In 2019, RF proxy macro F1 AlphaEarth/Sentinel is 0.9343/0.8893 at 50 labels and 0.9353/0.8974 at 100. In 2024 it is 0.9198/0.8850 and 0.9188/0.8687. At 100 labels the AlphaEarth minus Sentinel paired 95% block intervals are +0.0096 to +0.0758 in 2019 and +0.0217 to +0.0827 in 2024. Class-4 F1 at that budget is 0.816/0.791 in 2019 and 0.752/0.685 in 2024. Both families pass the planned 0.70 and 0.80 proxy targets at the smallest observed budget. No difference in required labels is resolved by that threshold comparison. The WorldCover context check finds 20/33 bare matches in 2019 and 1/28 in 2024. Bounded season splitting changes 10.46%–14.11% of Sentinel predictions on the tested 1 km extent. [Full observed results and limitations](PHASE3_RESULTS.md) · [Seed variability curves](../outputs/figures/phase3_bbmp_auto_proxy_v1/phase3_proxy_learning_curves.png)

## H — Inference

The prespecified family/year map models passed all four bounded products on one 5 km tile and all 180 citywide product-tiles. Each AlphaEarth model predicts 7,115,983 valid centers. Sentinel predicts 7,115,063 and 7,113,879 in 2019 and 2024. The exact CRS, transform, valid feature mask, source, model and nodata all verified. The model families disagree on 23.85% and 23.08% of shared valid pixels. These rates compare models within each year. Ten QGIS mosaics preserve class, score and disagreement layers. Each class map uses 0 for nodata. Each companion layer carries the maximum uncalibrated class score and nodata −9999. [Bounded inference](../data/interim/phase3/map_smoke_29f36226108a80b5/manifest.json) · [Full tile manifest](../data/interim/phase3/maps_7b9e16d6c2916129/manifest.json) · [Model IDs and layer links](PHASE3_RESULTS.md#verified-inference-and-technical-readiness)

## I — Tests and integrity

The environment was checked with `pip check`. Reproduce test execution with the existing Windows interpreter.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q
& $py -m ruff check src tests scripts
& $py -m ruff format --check src tests scripts
```

The final run passed 88 tests, with zero failures or skips. Ruff lint passed and 87 Python files passed the format check. Changed code covers the `phase3` package, `scripts/phase3.py`, the plotting script, model and inference modules, and `tests/test_phase3.py`. The approved configuration has a separate JSON path. Original PDFs, boundary, configuration and experiment protocol retain their SHA-256 digests in the audit manifest. [Verification transcript](../outputs/reports/phase3_verification_2026-11-24.txt) · [Exact reproduction sequence](PHASE3_EXPERIMENTS.md)

## J — Scientific limitations

The independent human reference remains archived and empty under this workflow. Final metrics report agreement with a selected automated proxy frame. They cannot establish independently observed land-cover accuracy, calibrated uncertainty, validated area or change, or urban thermal effects. The proxy nature of all models carries into any later interpretation. [Full limitations](PHASE3_LIMITATIONS.md)

## K — Technical readiness

**`CONDITIONAL_GO_PHASE_4`.** The verified map products can support proxy-supervised comparison. Report any apparent changes as predictions subject to source, season and model disagreement. Independent change validation remains unavailable. No Phase 4 change detection or thermal analysis has been executed. [Machine-readable readiness](../data/interim/phase3/report_0afe86ebd8dde38e/manifest.json)
