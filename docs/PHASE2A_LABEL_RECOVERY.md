# Phase 2A training label recovery

Phase 2A investigates the bare/open and water training shortages and prepares geographically verified, unreviewed leads. The frozen 2012 BBMP boundary, 10 m UTM Zone 43N grid, Phase 1 rasters, Phase 2 split, configurations, sampling matrix and four class definitions are the baseline. Training is still blocked on dated human labels and explicit approval. Independent reference review remains pending.

## Why the original four-class experiment is blocked

| Evidence | 2019 | 2024 |
|---|---:|---:|
| BBMP grid centers | 7,115,983 | 7,115,983 |
| Both predictor families valid | 7,115,063 | 7,113,879 |
| Annual bare/open winners | 12,180 | 8,843 |
| Highest annual probability among bare/open winners | 0.6390 | 0.6200 |
| Eligible bare/open proxy training labels | 0 | 0 |
| Original eligible water pixels in buffered training blocks | 8,226 in 17 blocks | 10,706 in 18 blocks |
| Frozen water selected at the 500 target across ten seeds | 302–316 | 392–408 |
| Water with minimum-degree packing and original caps | 435–438 | 500 |
| Water with minimum-degree packing and caps removed for diagnosis | 435–438 | 552–555 |

The frozen bare threshold is 0.70. Annual averaging reduces short-lived bare signals, and annual winners often have low separation from built and vegetation groups. The original targeted daily probe in the [bare/open amendment](BARE_OPEN_AMENDMENT.md) also showed weak daily separation. These are support characteristics of the proxy, and the audits do not estimate the city's exposed-soil area.

The water audit replays the frozen draw exactly. A no-spacing comparison reaches 500 in every year and seed under the existing caps. The cap-only upper bounds are 1,238 and 1,460 across populated blocks when distances are ignored. A separate minimum-degree packing heuristic first keeps a spatially compatible subset, then uses the original round-robin policy with its nested caps. Its 2024 result demonstrates the effect of ordering. Its 2019 result and uncapped comparison indicate stronger concentration and spacing constraints. These are observed heuristic results, and a theoretical maximum is unknown. All diagnostic options use identical input support. The no-spacing and uncapped versions quantify constraints only. A change of sampler or cap requires its own scientific decision.

## Source lineage and retrieval

- **Dynamic World `GOOGLE/DYNAMICWORLD/V1`.** Reuse the Phase 1 pinned scene IDs and same-day mosaic order, equal-quarter annual aggregation and original nine probabilities. Record annual wins and runner-up scores, daily peaks, quarter-specific bare/water means, date counts, alternation between vegetation and bare plus built/bare ambiguity. Probability histograms include every annual winner class, so bare signals contribute when another class wins. Source attribution is Google in partnership with National Geographic Society and the World Resources Institute under CC BY 4.0. [Earth Engine catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1)
- **Copernicus Sentinel-2 `COPERNICUS/S2_SR_HARMONIZED`.** Reuse the frozen clear-pixel inputs and seasonal 13-band product. Compute BSI as (SWIR1 + red − NIR − blue) / (SWIR1 + red + NIR + blue), visible brightness as the mean of blue/green/red reflectance, and NDRE from B8A and B5. Normalized differences require a positive denominator and retrieval requires paired features. Assess low NDVI, BSI, MNDWI, visible/SWIR brightness and red-edge separation together. Risk flags identify roofs, roads, concrete and other bright impervious look-alikes, dry/fallow vegetation, water margins, shadows and weak clear-image support. The local display contains modified Copernicus Sentinel data (2019, 2024). [Copernicus documentation](https://documentation.dataspace.copernicus.eu/Data/Sentinel2.html)
- **ESA WorldCover 2020 v100 and 2021 v200.** Use the nearest-neighbor 10 m map cell for bare/sparse cover (60) or permanent water (80), under CC BY 4.0. Water retrieval also requires a study-year signal. Pin the actual WorldCover tile IDs. These maps are out of year and share related satellite observations with the other sources. They supply spatial context and leads. [2020 catalog](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v100) · [2021 catalog](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200)
- **Independent human imagery.** Use Google Earth Pro or documented historical viewing manually where permitted, or properly licensed georeferenced aerial or satellite imagery with suitable same-year dates and resolution. No licensed municipal orthophoto pair was verified for both years. OpenStreetMap can orient a reviewer, but its edit timestamp gives no capture-date evidence. Keep restricted imagery in its viewer. [Google historical imagery](https://support.google.com/earth/answer/148094?hl=en-uk) · [Capture dates and mosaics](https://support.google.com/earth/answer/6327779?hl=en-CV) · [OpenStreetMap licensing](https://www.openstreetmap.org/copyright)

Searches use diagnostic thresholds only. Bare rules include an annual bare winner, bare runner-up ≥0.14, daily peak ≥0.52, a quarter ≥0.40 plus two ≥0.22, multiple days of both bare and vegetation with annual bare ≥0.12, or a built/bare top pair with margin ≤0.18. Sentinel soil leads require NDVI <0.28, MNDWI <−0.045, BSI >0.05, visible brightness ≥0.075, SWIR1 ≥0.12 and NDRE <0.30. Water uses annual water in the top two with probability ≥0.20, daily peak ≥0.55, or a Sentinel wetness signature (MNDWI >0.12, NDVI <0.35, SWIR1 <0.10). A WorldCover water lead requires annual water ≥0.15 or daily peak ≥0.40. All terms stay in the exploratory code and never change the frozen eligibility.

The population diagnostics retain about 7.1 million valid centers per year with no sampling. Raw annual probabilities retain provider values. Their unit-sum tolerance is 0.0001. Winners, differences in top-two margins and observation support are checked against the frozen rasters. Four eastern tile-years showed an isolated score discrepancy on one grid column with the same winning class. Affected centers stay in the full-population distributions and are excluded from recovery leads. The exact checks and counts reside in the evidence manifest.

| Full shared-valid population statistic | 2019 | 2024 |
|---|---:|---:|
| Maximum annual bare probability where another class wins | 0.42395 | 0.41467 |
| Maximum daily bare probability where another class wins annually | 0.69696 | 0.68082 |
| Non-bare annual winners with daily bare peak ≥0.52 | 8,349 | 4,874 |
| Maximum daily bare probability across all winners | 0.70270 | 0.68807 |

The audit found 474 discrepancies in each year on the easting 800,175 m comparison seam. The grouped winner agrees at those centers, and the native and frozen scores differ by up to 0.038. The cause of the score scaling at that seam remains unverified. Discovery quarantines those centers, preserves the verified Phase 1 values, and retains the nine native probabilities in the exploratory histograms. All 90 evidence tiles passed the bounded validation.

Discovery excludes already eligible proxy centers and all primary/reserve reference coordinates. It requires both predictor families, the frozen training split and more than 250 m to a differently assigned block. Leads have stable year/pixel IDs and overlapping family flags. The priority queue interleaves source combinations within each block, orders within tier by documented annual and daily strength, agreement, clear-day support and coordinates, and applies 50 m within-class spacing. A pixel selected for the bare queue is excluded from the water queue for that year. The first 1,000 per year and target are primary and later choices are alternates where available. Capacity at all five budgets and ten seeds is conditional on hypothetical confirmation and frozen caps. The acceptance scenarios require ceil(budget / rate) review sites and omit spatial correlation in actual rejection.

| Year and target | Dynamic World leads | Sentinel-2 leads | WorldCover leads | Unique pooled leads | Queue / blocks |
|---|---:|---:|---:|---:|---:|
| 2019 bare/open | 49,333 | 1,008,401 | 151,849 | 1,049,329 | 1,250 / 124 |
| 2024 bare/open | 33,920 | 614,311 | 113,727 | 651,730 | 1,250 / 123 |
| 2019 water | 49,221 | 11,810 | 26,745 | 52,089 | 1,250 / 80 |
| 2024 water | 54,057 | 14,644 | 26,384 | 55,987 | 1,250 / 86 |

Source families overlap and may flag the same site. Sentinel-2's large bare lead count reflects a broad retrieval screen. Within the shortlisted bare queues, 305 sites in 2019 and 349 in 2024 carry a bright-impervious risk flag. All 400 year/class/budget/seed/scenario capacity checks reach their requested counts under universal hypothetical confirmation. At 25%, 50%, 75% and 100% acceptance, planning a budget of 500 would require reviews of at least 2,000, 1,000, 667 and 500 sites per year and target respectively. The 1,250-site queues cannot supply 2,000 reviews. Real approvals may cluster spatially, reducing the attained budget further.

## Local review on Windows

Reproduce the stage manifests and create the four role packets from the repository root.

```powershell
$py = ".\.venv\Scripts\python.exe"
$audit = (& $py scripts\phase2a.py audit | ConvertFrom-Json).manifest | Resolve-Path -Relative
$evidence = (& $py scripts\phase2a.py evidence --workers 6 | ConvertFrom-Json).manifest | Resolve-Path -Relative
$discovery = (& $py scripts\phase2a.py discover --audit $audit --evidence $evidence | ConvertFrom-Json).manifest | Resolve-Path -Relative
$assignments = (& $py scripts\phase2a.py assign --discovery $discovery | ConvertFrom-Json).manifest | Resolve-Path -Relative
& $py scripts\phase2a_qa.py --discovery $discovery --assignments $assignments --workbench-smoke
& $py scripts\phase2a.py approval-template --discovery $discovery
```

For the verified run, the [evidence](../data/interim/phase2a/evidence_80a21564befe6b3d/manifest.json), [discovery](../data/interim/phase2a/discovery_3e35e0124bf09201/manifest.json), [role packets](../data/interim/phase2a/assignments_152b2e263cda4030/manifest.json) and [real-data QA](../outputs/provenance/phase2a_real_qa_004a098e7db5.json) are already available. The evidence run reused 86 revalidated tiles through `--resume-from data/interim/phase2a/evidence_2c3fad509b952952/partial_manifest.json` and authenticated the four missing reads. The [full-population plot](../outputs/figures/phase2a_ae858f7144ac/phase2a_probability_and_geography.png) and [water comparison plot](../outputs/figures/phase2a_ae858f7144ac/phase2a_water_sensitivity.png) were rendered with the workspace's existing system Matplotlib.

Pass the project-relative role packet and unique workspace from the assignments manifest. This example opens the training R1 queue, with `$reviewerId` set to the identifier assigned by the coordinator.

```powershell
$packet = "data/interim/phase2a/assignments_152b2e263cda4030/training/R1/assignment.json"
& $py scripts\phase2a.py review --assignment $packet --workspace data/reference_labels/phase2a/training_r1 --reviewer "$reviewerId"
& $py scripts\phase2a.py export --assignment $packet --workspace data/reference_labels/phase2a/training_r1 --reviewer "$reviewerId"
```

Each Windows workspace binds to one packet, slot and assigned reviewer identity. Give each person only their packet, independent working directory and the shared read-only imagery prerequisites. Use separate OS access to keep reviewer directories private. The application scopes access to its own history. Training packets carry coordinates, year and footprint only, with the site order shuffled deterministically inside priority groups. The application loads no model, candidate scores, or private reference frame. It displays the exact native grid footprint in a 510 × 510 m context, using natural color, NIR and SWIR color views. Source red-edge/SWIR bands may originate at coarser sensor resolution. Display enlargement preserves source detail.

Navigate to the site and select imagery captured in the assigned year. Check the marked 10 m footprint with context and look for seasonal changes, construction or obscuration. Use both date bounds when an image mosaic has a documented range. Enter the actual capture date bounds, provider, traceable reference, terms, resolution if known, confidence, uncertainty and interpretation. If imagery is missing or the footprint is ambiguous, record an uncertain/unusable decision and explain. Inspect 2019 and 2024 separately. If same-year conditions disagree seasonally, document those observations and defer unresolved assignments. No landmark is published without a reliable source.

Reviewer exports include latest rows and append-only history hashes. The coordinator runs `compare --discovery $discovery --assignments $assignments --review1 $training1 --review2 $training2` after both reviewers submit. An independent third reviewer logs evidence and either exclusion, unresolved or a request for new independent reviews. Two independent suitable same-year interpretations must agree on the target before promotion. Keep coordinator tables private.

## Independent reference workflow

The role packets mirror the frozen 40 calibration and 120 final paired sites. R2 has all calibration and the prespecified re-review subset of final sites. Use the Phase 2 template workflow for additional ambiguous R2 assignments and for controlled reserve activation. The coordinator may run `phase2 replacements` and rerun `assign --discovery $discovery --replacements $replacementsManifest` to create separate reserve packets. After the independent reviews, `reference-handoff --assignments $assignments --review1 $reference1 --review2 $reference2` verifies the two local submissions and returns the Phase 2 CSV paths. With reserves, append the validated reserve rows to each role's original CSV and pass the coordinator replacement record to `phase2 adjudicate`. Frozen inclusion probabilities, site IDs, review obligations and weights are preserved. The independent reference remains `PENDING_REVIEW` until the coordinator validates and freezes it.

## Approval and fitting

The proposed v2 strategy requires a human-approved decision scoped to the discovery, baseline SHA-256 and baseline configuration SHA-256. Record the approver, date, decision reference and explicit classes. Class 4 is the default scope. Add class 3 only if the researcher authorizes reviewed water. Keep approval outside the proposal file. Hold mixed-source sensitivity comparisons at matched budgets with the fixed seeds and candidates, report source proportions and support by stratum, and examine results with and without reviewed water where both budgets are feasible. Lead retrieval and imagery interpretability can favor accessible, clear and temporally stable sites. There is no valid all-proxy four-class comparator under the frozen protocol.

The coordinator uses `prepare-approved --discovery $discovery --consensus $consensus --approval $approval` only after human decisions. It reapplies the frozen sampler at all budgets and seeds, keeps one coordinate/label for both feature families, reuses matching baseline feature rows and leaves any missing budget explicit. Run `phase2 match` with the **amended** preparation manifest and `--probe` before the full match. With a verified common four-class budget, use the existing RF, logistic regression and k-NN factory on the matched data, verify a bounded real fit plus one infer tile before full inference, and retain both feature signatures and per-tile manifest checksums. Phase 3 additionally requires the independently adjudicated, frozen reference labels. See the [Phase 2 runbook](SAMPLING_AND_CLASSIFICATION.md).

## Phase 2B follow-up · 2026-11-21

The [controlled scene-edge investigation](PHASE2B_REVIEW_AND_VALIDATION.md#eastern-score-discrepancy) confirms why the 474 differences arose in each year. Phase 2B retains the quarantine, adds small blinded batches and draft histories, and validates independent class-4 and water decisions.
