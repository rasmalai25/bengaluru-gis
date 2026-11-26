# Phase 2B review and validation

Phase 2B establishes the evidence and review controls for the first genuine four-class RF experiment. It preserves the 2012 BBMP boundary, 2019 and 2024 study years, proxy rasters, spatial blocks, class definitions, thresholds, budgets, seeds and independent reference frame. Approval, dated observations, and model execution have separate gates.

The [verified review plan](../data/interim/phase2b/review_8767070ed09e4f/manifest.json) and [Phase 3 readiness decision](../data/interim/phase2b/readiness_eff87723fb0814/manifest.json) are available. Current progress is recorded in the [training reconciliation](../data/interim/phase2b/reconcile_0e44fce6b433f7/manifest.json) and the [independent reference workflow](../data/interim/phase2b/reference_36804e4a0f7422/manifest.json).

## Eastern score discrepancy

The complete checksum-verified Phase 1 and Phase 2A population comparison identified 474 affected pixels in each year. All are at easting 800,175 m, northings 1,434,395–1,439,125 m, EPSG:32643. The fixed grid samples the center of raster column 17 of the two 5 km tiles that start at easting 800,000 m. This is the first native 10 m column of the adjacent T43PHQ scene. The native transform reports (x_0=800{,}170) m, while the aligned raster request has an outer pixel origin at 800,140 m and a 10 m step. Center sampling gives 800,175 m exactly. Both the tile-edge controls at easting 800,000 m and the interior controls used the same affine and nearest-neighbor reprojection.

| Check | 2019 | 2024 |
|---|---:|---:|
| Affected pixel centers | 474 | 474 |
| Native minus frozen winning probability | +0.018107 to +0.037422 | +0.019924 to +0.037657 |
| Native minus frozen top-two margin | +0.000241 to +0.033680 | +0.000158 to +0.033246 |
| Fractional-mask assets at the traced center | 23 | 18 |
| Largest reproduced original/frozen difference | 0 | 0 |
| Largest unweighted/native difference | 0.0000000596 | 0.0000000596 |

The original pre-mosaic band sum uses Earth Engine mask weighting. At the first T43PHQ column, certain scenes have a fractional mask of 0.9490196. The native value of 0.44765115 in one 2019 scene becomes 0.42482972 in the weighted sum. The unweighted sum retains 0.44765115 with the same mask and grid. Holding pinned assets, scene order, day mosaic and quarterly means fixed isolates the reducer. The focused audit compares five windows per year and 18 exact-center point samples against aligned GeoTIFF requests. Asset traces retain source IDs and native transforms. [Earth Engine reducer weighting](https://developers.google.com/earth-engine/guides/reducers_intro) · [Default reprojection sampling](https://developers.google.com/earth-engine/guides/resample) · [Pixel affine convention](https://developers.google.com/earth-engine/reference/rest/v1alpha/AffineTransform)

This is a **confirmed source-graph semantics difference**. The unweighted variant is versioned and diagnostic. The original Phase 1 graph and rasters are frozen. Phase 2A already exports the native nine probabilities. The quarantine stays in force for supplementary training. Winners do not change, and all affected winners are built-up or vegetation. In the frozen mask 197 of the 948 site-years were eligible. On a score-only comparison, 240 would cross the probability threshold and four would cross the margin threshold. These are individual threshold crossings under the diagnostic, not evidence of overall eligibility. No affected pixels enter the verified recovery queue, original nested training draws, verified matched cache, development proxy set or frozen independent reference.

## Start the review batches

Use a coordinator, two training reviewers and two distinct reference reviewers. The coordinator keeps the private queue, decision forms, adjudication records and final reference files. Each reviewer gets their own packet, access to the shared project imagery and a private workspace. Give reviewers neither another role's history nor model predictions. Assign reviewers before sharing work. The project uses local role binding and manifest checks. Use separate Windows access permissions for the private workspaces and the sealed reference store.

The plan's first five waves each contain 100 site-years. For each year this schedules 40 bare/open leads and 10 water leads, with 40 different bare/open blocks per wave in the verified plan. Within blocks the planner considers retrieval-source combinations, NDVI/BSI diversity, clear local context, ambiguity flags and prior rank. It walks blocks in deterministic rounds. It never infers human observations or subtypes from retrieval scores. The blinded files omit retrieval class, evidence scores, blocks and priorities. Historical imagery availability must be checked at each site independently of the Sentinel context. Later batches contain the remaining unique candidates. Water review preparation leaves the research water strategy undecided.

The first two waves together contain 80 bare/open leads per year. If universally confirmed, all ten frozen seeds can supply 50 bare/open training sites per year from those leads. The five waves allow more headroom for rejected sites. Actual reviewed and approved support depends on the nested recomputation, per-block caps and spacing. Keep water contingency leads available separately from the class-4 decision.

From the repository root:

```powershell
$py = ".\.venv\Scripts\python.exe"
$plan = (& $py scripts\phase2b.py plan | ConvertFrom-Json).manifest | Resolve-Path -Relative
$planFolder = Split-Path $plan
Get-Content "$planFolder/reviewer_roles_TEMPLATE.json"
```

The coordinator may copy the role template to a new private JSON file, enter the four distinct assigned identities and call `plan --registry <project-relative-private-json>` before assigning any work. The generated plan binds each packet to its one reviewer identity. An unbound packet still binds its local workspace to the declared reviewer on first use. Changing the plan gives a new packet hash. Preserve a packet with its original workspace and submissions.

For a reviewer assigned the first training batch as R1, set `$reviewerId` to the coordinator-assigned ID, then run:

```powershell
$packet = "$planFolder/training/R1/batch_01/assignment.json"
$workspace = "data/reference_labels/phase2b/training_R1_batch_01"
& $py scripts\phase2b.py review --assignment $packet --workspace $workspace --reviewer "$reviewerId"
& $py scripts\phase2b.py export --assignment $packet --workspace $workspace --reviewer "$reviewerId"
```

R2 uses the R2 packet and their own path. Independent reference reviewers use `reference/R1/batch_00/assignment.json` or `reference/R2/batch_00/assignment.json` and separate workspaces. The explicit reference packet versions preserve the original obligations.

### Reviewer checklist

1. Read the assigned site ID and year at the top. The outlined square corresponds to the 10 m analysis cell. The contextual view covers 510 × 510 m. Switch natural color, NIR or SWIR and either context year as needed. The enlarged view preserves display scale, and coarser native bands remain coarser.
2. Use **Open Google Earth** or copy the coordinates into a permitted historical imagery viewer. Select imagery that actually covers the target footprint in the assigned year. Check the actual capture date or the source-documented capture interval and the provider at that location. Examine nearby materials, shadows and water or vegetation edges. View restricted imagery in its original viewer and record its reference. Do not extract or redistribute the image. [Historical imagery](https://support.google.com/earth/answer/148094?hl=en-uk)
3. Bare/open may be exposed soil or rock, an unvegetated cleared plot, or uncovered ground in a construction area. Asphalt, roofs, paved parking, shadow, visibly vegetated dry land, and mixed cells require another class or an uncertainty decision. Water means open water supported by the imagery date. Dry lakebeds, dark roofs, water-like shadows, shoreline mixtures and conditions from a different year provide insufficient evidence. Use any of the four classes as justified.
4. Record the capture date in both boxes if precise, or the two documented bounds within the assigned year. Include provider, traceable evidence reference, applicable license or terms, resolution when known, confidence and a short interpretation. For unresolved mixed or ambiguous footprints, select uncertain or unusable, leave class blank and record the reason.
5. **Ctrl+S** saves a draft, **Ctrl+Enter** submits, and **Alt+Left/Right** navigates. Navigation and closing preserve edited drafts locally. Submitted versions stay in the ledger; a later draft leaves the previous submission intact. Submit a new revision explicitly to update it. The progress bar counts submitted assignments.
6. Export your submissions and send the resulting manifest with its CSV and immutable history to the coordinator, retaining the paths used by the manifest. Draft history stays in your workspace. Submit independently.

## Reconcile and approve

The coordinator supplies one latest submission manifest per packet. Compare actual class judgments and provenance. The comparison flags disjoint same-year imagery intervals for manual inspection, which can matter for seasonal surfaces. Any disagreement or unresolved ambiguity requires a separate human adjudication record. The adjudicator can exclude, leave unresolved, or ask for renewed independent interpretation. Only twice-confirmed target judgments can reach training promotion. Reviewers' other class observations remain recorded.

```powershell
& $py scripts\phase2b.py reconcile --plan $plan --submission $trainingR1 --submission $trainingR2
& $py scripts\phase2b.py reconcile --plan $plan --submission $trainingR1 --submission $trainingR2 --adjudication $trainingDecisions
```

Save the returned manifest path as `$consensus`, relative to the project root. The collaborator progress CSV records batch/class/year states, and the conflict template contains actual disputed IDs only. Where the current records are empty, these outputs show pending site-years.

### Human decision form

The class-4 proposal supplements the baseline with historical imagery labels for exposed soil, rock and unvegetated bare surfaces inside the frozen training geography. Retrieval sources are the pinned Dynamic World annual/daily/seasonal probabilities, Sentinel-2 reflectance and spectral indices, and out-of-year WorldCover context. The approval applies to twice-confirmed, same-year, training-only evidence under unchanged predictor pairing, blocks, 250 m buffer, 50 m spacing, caps, classes and nested seeds. Mixing proxy and reviewed labels and favoring interpretable sites can alter class and geographic distributions. An unsupported budget remains unavailable. The unaffected original experiment is retained as a baseline without a valid all-proxy four-class fit.

Use the generated `class4_decision.proposed.json` to prepare a separate decision file. The authorized researcher records their identity, actual decision date and a traceable decision reference. Populate `allowed_years` and `max_training_budget` with the intended scope. A both-year common comparison requires both years. Give a distinct decision record for water and choose its scope explicitly.

| Water decision | Option string | Reviewed scope |
|---|---|---|
| Keep frozen sampler and report 500 as infeasible | `retain_frozen_sampler` | Empty |
| Authorize a separately reported ordering sensitivity | `diagnostic_sensitivity_only` | Empty |
| Authorize dated reviewed water under frozen sampling | `reviewed_water_frozen_sampler` | Class 3 only |
| Authorize reviewed water plus a separate diagnostic sensitivity | `reviewed_water_plus_separate_sensitivity` | Class 3 only |

The alternative packing reached 435–438 in 2019 and 500 in 2024 with original caps. The uncapped 2019 variant still reached 435–438. Replacing the primary sampler's ordering or caps would need its own versioned method and approval. The executable reviewed-water branch retains the frozen sampling policy. The approval validator binds the exact baseline and config hashes, discovery digest, v2 strategy, class scope and date. Unknown conditional restrictions require an explicit implementation before acceptance.

```powershell
& $py scripts\phase2b.py validate-approval --approval $class4Decision
# For an independently completed water decision, also supply --water $waterDecision.
& $py scripts\phase2b.py prepare-approved --approval $class4Decision --consensus $consensus
```

## Conditional training and inference

Run these stages after actual training-label approval and consensus. Set `$prep` to the returned amended manifest and `$matched` to the full matched result, both project-relative.

```powershell
& $py -m bengaluru_gis phase2 match --prepare $prep --probe
& $py -m bengaluru_gis phase2 match --prepare $prep --workers 4
& $py scripts\phase2b.py budgets --prep $prep --matched $matched
& $py scripts\phase2b.py models --prep $prep --matched $matched --budgets $budgetAudit --budget 50 --seed 11
```

The budget audit enumerates every year/class/seed/budget combination, including unsupported rows. It checks coordinate centers, class source, training geography, the original holdout exclusion, exact paired feature identity, spacing, caps and containment of nested prefixes. It gives no fitting permission unless the same budget is available across both years and all seeds, within the signed scope, with verified paired features.

The first model command defaults to RF 500 trees, sqrt feature selection and minimum leaf size two, at budget 50 and the first frozen seed. It fits both 64-band AlphaEarth and 13-band Sentinel models in each year on identical coordinates and labels. The test runs one real tile per model twice in separate directories, checks the predictor support, nodata and model signatures, and compares output hashes. A later invocation with `--full` first verifies bounded outputs then runs the established citywide tile engine. Keep feature signatures and provenance separate by family, year, budget, seed and amendment. Supported higher budgets use the same validation and explicit budget argument. Model class scores remain uncalibrated and independent accuracy comes from Phase 3 only.

## Independent reference and Phase 3

The 40 paired calibration and 120 paired final sites provide 320 primary site-years. R1 has 320 primary assignments, and R2 has 140 fixed obligations. An uncertain or failed R1 review outside that subset triggers an additional blinded R2 packet. The 320 frozen ranked reserves can be activated by a coordinator replacement log under the original same-block/stratum rules. The app preserves recorded nonresponse and substitution. The original primary inclusion probabilities are retained. Reserve substitutions are recorded separately with no invented primary weight. Keep the final data in a coordinator-controlled directory.

```powershell
& $py scripts\phase2b.py reference --plan $plan --submission $refR1 --submission $refR2
# For an authorized reserve log, also pass --replacements $replacementCsv.
# Append each new obligation's verified report with --followup-manifest $followup.
& $py scripts\phase2b.py reference --plan $plan --submission $refR1 --submission $refR2 --adjudication $referenceDecisions --freeze
```

Freeze only when the remaining roles and adjudication have actually finished. Keep manifests and adjudicated records private. The program checks the same-year evidence fields and independent decision-maker before it freezes.

### Verified-run reproduction

Use the cached geospatial artifacts and reproduce the reports from the project root. The seam action reuses a verified manifest when it exists. A first run needs the existing authenticated Earth Engine credentials.

```powershell
$py = ".\.venv\Scripts\python.exe"
$seam = (& $py scripts\phase2b.py seam | ConvertFrom-Json).manifest | Resolve-Path -Relative
$plan = (& $py scripts\phase2b.py plan --seam $seam | ConvertFrom-Json).manifest | Resolve-Path -Relative
$qa = (& $py scripts\phase2b.py review-qa --plan $plan | ConvertFrom-Json).manifest | Resolve-Path -Relative
$integrity = (& $py scripts\phase2b.py integrity --seam $seam | ConvertFrom-Json).manifest | Resolve-Path -Relative
$consensus = (& $py scripts\phase2b.py reconcile --plan $plan | ConvertFrom-Json).manifest | Resolve-Path -Relative
$reference = (& $py scripts\phase2b.py reference --plan $plan | ConvertFrom-Json).manifest | Resolve-Path -Relative
$baselinePairs = "outputs/provenance/phase2_matched_92cb8c621d93167e3e34_full.json"
$budgetAudit = (& $py scripts\phase2b.py budgets --matched $baselinePairs | ConvertFrom-Json).manifest | Resolve-Path -Relative
$software = (& $py scripts\phase2b.py software | ConvertFrom-Json).manifest | Resolve-Path -Relative
& $py scripts\phase2b.py readiness --seam $seam --plan $plan --review-qa $qa --integrity $integrity --consensus $consensus --reference $reference --budgets $budgetAudit --software $software
```

In a completed run, pass the actual `--approval`, optional `--water`, the amended budget report and `--models` with verified citywide inference, plus the frozen reference report. The readiness audit reports software, training labels, RF/inference and independent assessment separately. Phase 3 is blocked whenever any prerequisite is missing.

If a workspace reports an identity mismatch, reopen it with the same packet and reviewer or choose a new workspace for the new assignment. If dated imagery is unavailable, record the limitation as uncertain or unusable. If an artifact checksum changes, restore the original or generate a new version with the authorized source input rather than reusing the old manifest. If a fitting gate reports a blocked budget, inspect the actual prefix and evidence counts before assigning more review sites.
