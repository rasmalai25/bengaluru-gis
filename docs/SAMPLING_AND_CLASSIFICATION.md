# Phase 2 sampling, independent review and classification

The frozen baseline follows the [experiment protocol](EXPERIMENT_PROTOCOL.md). The 10 m grid origin is (0,0) in EPSG:32643. Pixel IDs store integer easting/northing grid indices. The block rank is SHA-256 of UTF-8 `seed:block-id`. Each quadrant is determined from the midpoint of projected BBMP bounds and the center of the 2 km block. Its first rounded 20% of ranks are calibration, next 20% final, and the remainder training. At pixel centers, compute exact Euclidean distance to adjacent differently assigned block rectangles. Require strictly more than 250 m, then audit Euclidean distances between selected partitions. Assignments are frozen and shared across years.

Training eligible coordinates come only from Phase 1's common and proxy eligibility masks. Within each class and seed, shuffle stable sorted coordinates per block, permute the block order, then take accepted coordinates in round-robin order. A spatial bin index rejects points closer than 50 m within the draw. Block cap increases from 10 at budget 50 to 100 at budget 500. Store ranks once, so lower budgets are prefixes. Record partial draws explicitly if the target exhausts the pool. Partial draws are excluded from fits at that budget. Calibration proxy diagnostics use the same spacing and a 250-point ceiling per class, independent of reviewed primary/reserve sites. No evaluation was run.

The independent frame uses both years' common feature masks within holdout interiors. Stratify by the proxy class if at least one year provides eligibility and both eligible classes agree, or by unclassified/mixed where neither year provides a class or the eligible labels disagree. Allocate approximately equally across nonempty strata. Within each stratum, sort pixels by block and coordinate and use a seeded equal-probability systematic draw. Each primary inclusion probability is n/N in its stratum. Draw two ranked reserves per primary in the same block and stratum where available. Reserves lack primary design weights. Track every substitution and report its effect before design-weighted evaluation. The absent bare proxy stratum does not exclude real bare pixels from the mixed stratum, and validated class support remains unknown until interpretation.

Keep `reference_frame_PRIVATE.csv` with the coordinator. Give R1 and R2 their separate blinded assignment files without proxy, model or stratum values. They record 2019 and 2024 independently. R2 is assigned all calibration sites, a fixed seeded 25% of final sites and any newly ambiguous sites. Add an R2 record with the same site ID and year when R1 flags ambiguity and there is no R2 assignment. Use the adjudication CSV for disagreements or uncertainty. The next ranked reserve may replace a failed site only within its original block, stratum and partition. Activation creates new blinded assignments, maintains both dates and copies the original second-review obligation. Retain the failed records and the reason. The finalized reference manifest hashes all review files and the frozen output. It never feeds model fitting. Reference collection currently has no human labels.

Matched feature extraction uses the pinned annual Earth Engine graph, bounded request batches by Phase 1 tile, and canonical feature names. Preserve coordinate, year, class, split and block. Validate returned IDs, the same grid center within roundtrip numerical tolerance, expected class and eligibility, finite values and all 13 local Sentinel bands. Keep 64 original embedding components. Each Parquet batch has its verified hash and retries or restart journal. Reusing an identical plan avoids fetching verified batches again. On an approved reviewed training-only run, require the common feature mask and separately verified class-4 evidence. The Phase 1 proxy raster never changes.

The classifier factory provides RF (500 trees, sqrt features, min leaf 2 and one worker), scaled L2 logistic regression (C=1, lbfgs, 2,000 iterations), and Euclidean distance-weighted 5-neighbor k-NN (scaled Sentinel, raw unit embeddings). Fit requires four balanced classes, one year, legitimate training label sources, canonical band order, and unique training coordinates. Mapping uses the first seed and largest budget feasible for all seeds and dates. Fit and inference do not load reference evaluation labels. Prediction uses local Sentinel windows or 2.5 km AlphaEarth requests within the 5 km Phase 1 tiles. GeoTIFF outputs store class codes and a separate uncalibrated max class score. Validate masks, CRS, tile layout, class/score ranges and hashes. Resume verified tiles. Whole-area verification requires all 45 tiles and the expected feature-family valid pixel total. Synthetic QA files are explicitly marked and live under `tmp`.

## Reproduction and operational commands

```powershell
$py = ".\.venv\Scripts\python.exe"
$prep = "outputs/provenance/phase2_prepare_92cb8c621d93167e3e34.json"
$features = "outputs/provenance/phase2_matched_92cb8c621d93167e3e34_full.json"
& $py -m bengaluru_gis phase2 prepare
& $py -m bengaluru_gis phase2 status --prepare $prep
& $py -m bengaluru_gis phase2 context --prepare $prep --temporal
& $py -m bengaluru_gis phase2 match --prepare $prep --workers 6
& $py scripts\phase2_qa.py --prepare $prep --matched $features
& $py scripts\phase2_model_qa.py
& $py -m pytest -q
& $py -m ruff check src tests scripts
& $py -m ruff format --check src tests scripts
```

`phase2 fit --prepare $prep --matched $features --year 2019 --family alphaearth --model rf` intentionally refuses the frozen baseline because no common four-class budget exists. After human approval and review, use `phase2 supplement --prepare $prep --approval <approved-local-json> --reviewed <completed-training-review-csv>`. It prints the separate preparation manifest. Then run `phase2 match` on that manifest and apply `phase2 fit` only if it has a verified common budget. If a verified model exists, `phase2 infer --model-dir <workspace-relative-model-directory>` runs the full tile set. Add `--tile <phase1-tile-id>` for a bounded real-model check. A partial inference manifest remains inside its distinct model directory.

Reviewer CSVs remain inside the workspace and out of research model inputs. To activate reserves, use `phase2 replacements --prepare $prep --replacements <coordinator-log.csv>`. When review is done, use `phase2 adjudicate --prepare $prep --review1 <completed-r1.csv> --review2 <completed-r2.csv> --decisions <adjudications.csv>` and add `--replacements <coordinator-log.csv>` if used. Include the original and replacement rows in the same file for each role. Empty adjudication and replacement templates already have the expected headers.

See [Phase status](PHASE_STATUS.md) for verified outcomes and the [proposed amendment](BARE_OPEN_AMENDMENT.md) for the scientific decision required before training.

## Phase 2A handoff · 2026-11-21

Use `scripts/phase2a.py prepare-approved` for v2 consensus and approval artifacts. It preserves the original nested policy and selects the same reviewed pairs for both feature families. `phase2 match` can reuse verified baseline rows from the original Parquet and extract remaining rows with pinned Earth Engine graphs. Baseline fitting and all amended research fitting remain blocked until an approved preparation supplies a common four-class budget. See the [recovery runbook](PHASE2A_LABEL_RECOVERY.md).

## Phase 2B first-budget validation · 2026-11-21

Use a Phase 2B amended preparation and its full matched artifact to audit all 400 class/year/seed/budget rows. The first RF experiment is explicitly scoped to budget 50 under the frozen hyperparameters. The bounded two-run mask and checksum test precedes any citywide run. The [Phase 2B runbook](PHASE2B_REVIEW_AND_VALIDATION.md) documents the gated commands and supported larger-budget repetitions.
