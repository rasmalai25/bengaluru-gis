# Phase status

**Phase 2 infrastructure verified. Phase 2 completion and Phase 3 evaluation are blocked.** The frozen four-class experiment still has zero eligible bare/open training labels in both years. The independent reference frame is frozen and awaiting actual human interpretation. No research model was fit and no city classification or learning-curve evaluation was run.

## Phase 2 execution and readiness

The Phase 2 run `92cb8c621d93167e3e34` rehashed the verified Phase 1 manifest and its 90 rasters. It froze a SHA-256 ranked split on the fixed 2 km grid for both years. Of 214 blocks, 128 are training, 43 calibration and 43 final. After the 250 m rule, 3,325,655 training, 928,527 calibration and 938,159 final BBMP pixel centers remained before predictor and label eligibility. The nearest retained pixel to another split's block was 251.098 m. The closest selected point distances were 510.0 m (train–calibration), 541.3 m (train–final), and 611.3 m (calibration–final). The independently audited minimum within a class/seed draw was 50.0 m. No independent reference pixel appears in training or in the proxy development frame.

| Class | 2019 eligible buffered training pixels | 2024 eligible buffered training pixels | Budgets supported in all seeds, both years |
|---|---:|---:|---|
| Built-up | 1,331,588 | 1,829,018 | 50, 100, 200, 300, 500 |
| Vegetation | 175,025 | 202,945 | 50, 100, 200, 300, 500 |
| Water | 8,226 | 10,706 | 50, 100, 200, 300 |
| Bare/open | 0 | 0 | None |

At the water budget of 500 the 10 deterministic draws attained 302–316 (2019) and 392–408 (2024). Counts reflect the fixed caps and minimum spacing, and partial draws are unavailable as 500-label experiments. The [feasibility matrix](../data/interim/phase2/92cb8c621d93167e3e34/feasibility.csv) records all 400 year/class/seed/budget combinations. The nested training table contains 27,114 rank memberships and 24,877 distinct year/coordinate pairs. Authenticated Earth Engine matched all 26,123 requested rows (24,877 training and 1,246 calibration proxy diagnostic rows) in 112 batches. Every row has 64 AlphaEarth and 13 Sentinel features, the matched grid center, class code and split. The development diagnostics reached 250 each for built-up and vegetation, 122 water in 2019 and 124 in 2024. No accuracy results were computed.

The bare/open diagnostic reproduced 12,180 annual winners (2019) and 8,843 (2024). The highest annual probabilities were 0.6390 and 0.6200. The review queue retains 316 and 253 geographically separated locations across 32 and 33 training blocks, respectively. A targeted real daily check sampled 12 sites per year in the four quadrants. None reached 0.70 on any observed day, and more than one daily class won at 10 of 12 and 7 of 12 sites. Equal-quarter reconstruction matched all 24 annual scores and valid-date counts. This supports ambiguity as well as the effect of aggregation and the threshold. The true surface subtype is unverified. One initial Earth Engine temporal query hit the concurrent aggregation limit. Stacking dates into a single sampling aggregation per year resolved it. The [amendment proposal](BARE_OPEN_AMENDMENT.md) requires approval and actual dated training reviews before label promotion. Even universal confirmation of the current queue could not supply 300 common class-4 labels.

The independent frame contains 40 paired calibration and 120 paired final primary sites across 25 and 40 blocks. It also contains 320 ranked same-block/stratum reserves. R2 is assigned all calibration and 30 seeded final sites. The resulting primary assignments total 460 reviewer/year tasks before ambiguities. Coordinator, blinded reviewer, replacement and adjudication templates are available. Reference approval and adjudication are pending. The training review queue is separate and includes review-only RGB contextual aids. No reviewer entries have been filled on behalf of a human.

| Status | Evidence |
|---|---|
| **IMPLEMENTED** | `sampling/` block allocation, nested budgets, cached pairing and workflow. `evaluation/reference.py` and `labels/review*.py` for review, isolation and approved supplements. `classification/` model fitting, persistence and tiled inference. `phase2` CLI, separate review proposal and QA scripts. |
| **VERIFIED real data** | [Preparation and split manifest](../outputs/provenance/phase2_prepare_92cb8c621d93167e3e34.json), [matched features](../outputs/provenance/phase2_matched_92cb8c621d93167e3e34_full.json), [bare/open context and daily scores](../outputs/provenance/phase2_bare_context_92cb8c621d93167e3e34.json), [independent real artifact audit](../outputs/provenance/phase2_real_qa_92cb8c621d93167e3e34.json). |
| **VERIFIED engineering only** | [Synthetic model and GeoTIFF smoke manifest](../outputs/provenance/phase2_model_synthetic_qa.json) covers RF, logistic regression and k-NN for both feature families, masks, code preservation, save/load and resume. `pytest` passed 54 tests, including the original 41. Ruff lint and format passed. |
| **PENDING HUMAN REVIEW** | Approve or revise the supplemental strategy before promoting any new class-4 labels. Obtain two independent readings of each reviewed training site with suitable dated imagery. Separately complete blinded paired reference reviews and resolve uncertainty, disagreement and nonresponse. |
| **BLOCKED** | No feasible four-class budget, no genuine model artifacts, no city inference coverage and no Phase 3 evaluation. The real `phase2 fit` refused the unsupported baseline with the expected exit code 1. |

Exact commands and generated artifacts are in [the Phase 2 runbook](SAMPLING_AND_CLASSIFICATION.md). The public match command reused all 112 verified batches without rewriting any batch journals. The proposed amendment was rejected by the production approval gate as expected. The original experiment protocol, defaults, BBMP vector, PDF sources, and Phase 1 outputs were preserved.

**Phase 1 acquisition and preprocessing complete.** All 90 full-area GeoTIFFs and four primary smoke GeoTIFFs were downloaded and verified. The frozen four-class Phase 2 experiment is blocked because the bare/open class has zero eligible proxy candidates in both years. Independent scientific validation is `PENDING_REVIEW`.

## Phase 1 results and readiness

Real Earth Engine operations on 21 November 2026 included catalog inventory, annual AlphaEarth vector mosaics, seasonal Sentinel median composites, equal-quarter Dynamic World aggregation, bounded local `computePixels` raster requests and a same-coordinate server/local band audit. Existing credentials and the verified project were used. No batch task, Drive destination, bucket, model fitting or Landsat LST computation was required.

| Verified input | 2019 | 2024 |
|---|---:|---:|
| AlphaEarth assets, all 64 bands, EPSG:32643 | 1 | 1 |
| Sentinel-2 scenes with exact Cloud Score+ matches | 48 of 48, 24 dates | 48 of 48, 24 dates |
| Dynamic World annual scenes and dates | 59 scenes, 34 dates | 54 scenes, 30 dates |

The primary smoke extent was `e782000_n1436000_m1000`, selected by centroid distance from geometry-ranked interior squares. All four primary rasters share an EPSG:32643, 100×100 grid and the same pixel centers. The reopened GeoTIFFs have the required 64 AlphaEarth and 13 Sentinel bands, exact spatial masks, expected numerical ranges, observation and eligibility checks, and stable year tags. Both years had 10,000 paired valid features on the tile. The proxy rules accepted 6,831 in 2019 and 7,058 in 2024. Built-up and vegetation were eligible in the smoke extent. At UTM (782995, 1436635), a QA-only Earth Engine extraction matched all 96 exported values exactly in both years. This point was used only for verification.

The controlled SCL-only check kept a clear date that Cloud Score+ rejected at 713 centers in 2019 and 158 in 2024. The separate 20 m Sentinel smoke products had 2,500 valid 13-feature pixels each. These sensitivity results leave the primary 10 m outputs unchanged.

| Full BBMP measure | 2019 | 2024 |
|---|---:|---:|
| Verified 5 km tiles | 45 | 45 |
| AOI pixel centers | 7,115,983 | 7,115,983 |
| Valid AlphaEarth | 7,115,983 (100%) | 7,115,983 (100%) |
| Valid Sentinel and both-family common coverage | 7,115,063 (99.9871%) | 7,113,879 (99.9704%) |
| Eligible proxy pixels with both features | 3,202,909 (45.0101%) | 4,317,084 (60.6674%) |
| Built-up eligibility | 2,751,531 (275.1531 km²) | 3,839,731 (383.9731 km²) |
| Vegetation eligibility | 424,077 (42.4077 km²) | 444,856 (44.4856 km²) |
| Water eligibility | 27,301 (2.7301 km²) | 32,497 (3.2497 km²) |
| Bare/open eligibility | 0 | 0 |

The same independent full-grid rasterization yields 7,115,983 BBMP centers (711.5983 km² of 100 m² cells) in both years. The exact polygon area remains 711.5943 km². All tile affines, schemas, two-year AOI masks and checksums passed reinspection. No AlphaEarth tile overlaps or coverage gaps were found within BBMP. Each year used one native AlphaEarth source tile, so no internal source mosaic seam was present. The 90 verified local outputs occupy 803,396,750 bytes. The uncompressed resource estimate before processing was 2,880,000,000 bytes. The journal has no remaining failed, running or pending jobs. Earth Engine transient HTTP 500 responses were retried by its SDK during the run. Rasterio reopened each final file and validated its band schema and values after the raw GeoTIFF responses emitted photometric metadata warnings.

The independent audit found 12,180 annual bare/open winners in 2019 and 8,843 in 2024 before the quality gates. Of those, 693 and 300 respectively failed the minimum of three quarters first, and the other 11,487 and 8,543 failed probability. The highest scores among bare/open winners were 0.638959 and 0.620005, both below 0.70. These counts describe proxy support and do not measure the true extent of bare/open land. The annual aggregation, thresholds, class definitions and matched coordinate policy remain frozen.

**Phase 2 readiness.** The full-area grid, proxy rasters and Sentinel features are ready for sampling infrastructure and feasibility checks. Pinned AlphaEarth vectors can be sampled at the same grid centers through the authenticated graph. The prespecified four-class sampling budgets cannot be populated in either year until an approved class-4 training-label strategy provides eligible examples. No alternate thresholds, classes or proxy labels were substituted. Independent reference labels remain pending and must stay separate.

### Phase 1 artifacts and execution evidence

| Artifact | Location |
|---|---|
| Validated scene inventory | [sources.json](../data/interim/phase1/sources.json) |
| Smoke rasters, array checks, source and per-output hashes | [Smoke export manifest](../outputs/provenance/phase1_smoke_c51479276746d3396470.json) and [smoke QA manifest](../outputs/provenance/phase1_qa_c51479276746d3396470.json) |
| Full plan, per-file paths and hashes, and annual QA | [Full export manifest](../outputs/provenance/phase1_full_8d5f4ff129b5394f04a7.json), [full audit](../outputs/provenance/phase1_qa_8d5f4ff129b5394f04a7.json), [coverage CSV](../outputs/tables/phase1_coverage_8d5f4ff129b5394f04a7.csv), [tile index](../outputs/maps/phase1_tiles_8d5f4ff129b5394f04a7.geojson) |
| Resumable request journal | `data/interim/phase1/jobs/8d5f4ff129b5394f04a7/tiles/` |
| Data-based visual check | [Smoke eligibility and clear dates](../outputs/figures/phase1_smoke_c51479276746d3396470.png) |

Using the project venv, `python -m bengaluru_gis acquire inspect`, `acquire plan --tile-m 5000`, `acquire run --scope smoke --workers 1` and `acquire run --scope full --tile-m 5000 --workers 6 --timeout-s 240` exited 0. The status command inspected the live local journal during processing. `python scripts/phase1_qa.py <smoke-manifest> --sample-probe --sentinel-sensitivities` and `python scripts/phase1_qa.py <full-manifest>` exited 0. The first successful smoke run is also preserved under plan ID `68ca022d8bbddf3093c6`. The final smoke run used the release-on-exit tile lease implementation.

`python -m pytest -q` passed **41 tests**, including the original 35 checks and six new synthetic acquisition tests. `ruff check src tests scripts` and `ruff format --check src tests scripts` passed. The array tests use synthetic input fixtures in temporary directories. The smoke rasters, sensitivities, full-area tiles and matching probe used genuine catalog data. Original PDF, frozen boundary, defaults, experiment protocol, and Phase 0 diagnostic SHA-256 values match the pre-work audit. Reproduction commands and exact semantics are in the [acquisition runbook](ACQUISITION.md).

## Phase 0 handoff

On 21 November 2026 at 18:05 IST, the authenticated Earth Engine diagnostic passed over the frozen BBMP polygon. All 11 applicable collection-year checks passed. The result remains the Phase 0 access record.

## Implementation and evidence

The original [proposal](../GIS_ps_bengaluru_thermal.pdf) and [faculty slides](../5_GIS_Project_Ideas_12Nov2026.pdf) remain in place with their initial SHA-256 hashes. The [source inventory](SOURCE_INVENTORY.md) logs review scope and the [bibliography](REFERENCES.md) records source verification and access limits. This workspace started with only the two PDFs.

- **Implemented:** installable Python package, effective typed/validated defaults with strict TOML overrides, path setup, CLI, catalog registry and authentication diagnostics, versioned provenance with artifact hashes, and reproducible boundary derivation. Research protocol, architecture, acceptance criteria and dashboard data contract are saved alongside the code.
- **Tested:** local install, imports, CLI, config, six registry records, deterministic seed inputs, path initialization, manifest integrity, Earth Engine error handling with mocks, and rebuild of the real vector footprint.
- **Verified with real data:** DataMeet's 198 historical wards dissolved into one valid, fixed WGS84 BBMP polygon measuring 711.5943 km² in EPSG:32643. The authenticated Earth Engine run verified dataset intersection, the configured date windows, representative asset bands and sparse AlphaEarth pixel presence over this polygon. [Boundary manifest](../outputs/provenance/phase0_boundary.json) · [Latest dataset check](../outputs/provenance/phase0_earth_engine_latest.json)
- **Pending:** Phase 1 asset lists, coverage audit and real raster smoke tests. Model training, maps, numerical results and dashboard implementation belong to the later phases. Independent labels require reviewers and suitable dated historical imagery.

| Created files | Purpose |
|---|---|
| `pyproject.toml`, `requirements-windows-py312.lock`, `.env.example`, `.gitignore`, `configs/example.toml`, `README.md` | Installation, local configuration and resume commands |
| `src/bengaluru_gis/{__init__,__main__,config,datasets,gee,cli,provenance}.py`, `defaults.toml` in the same package | Runtime foundation |
| `scripts/build_boundary.py`, `data/boundaries/{README.md,bbmp_2012.geojson,source/BBMP_oldWards.geojson}` | Auditable vector source and reproducible dissolved footprint |
| `tests/{conftest,test_boundary,test_cli_and_provenance,test_config,test_gee}.py` | Offline and real-vector tests |
| `docs/{SOURCE_INVENTORY,REFERENCES,PROJECT_SPEC,METHODOLOGY,EXPERIMENT_PROTOCOL,DATA_DICTIONARY,ARCHITECTURE,IMPLEMENTATION_PLAN,DECISIONS,PHASE_STATUS}.md` | Research and engineering handoff |
| `outputs/README.md`, `outputs/provenance/phase0_{boundary,earth_engine_latest}.json`, `data/reference_labels/README.md` | Provenance, current diagnostic and independent validation state. Additional diagnostic history stays local. |

## Initial Phase 0 checks

Commands used PowerShell, Windows 11 x64, CPython 3.12.5, and project-local `.venv`. The initial workspace D: free space was ~196.3 GB. The verified doctor run reported ~195.3 GB free after dependency installation. Below, `python` means `.\.venv\Scripts\python.exe` unless specified otherwise.

| Command or inspection | Exit | Observed output |
|---|---:|---|
| `python -m venv .venv` (system interpreter) | 0 | Isolated environment created |
| `pip download --only-binary=:all: --dest tmp/wheelhouse …` (authorized network access) | 0 | Published Windows wheels downloaded |
| `python -m pip install --no-index --find-links tmp/wheelhouse -e '.[dev,gis]'` with workspace TMP/TEMP | 0 | Built editable project and installed EE 1.7.53, GIS/ML, pytest and Ruff |
| Clean Windows venv: `pip install --no-index --find-links tmp/wheelhouse -r requirements-windows-py312.lock`, `pip install --no-index --no-deps --no-build-isolation .`, `pip check`, `python -m bengaluru_gis config validate` | 0 | Pinned dependency reinstall, wheel installation and packaged settings validation succeeded |
| `python -m pip check` | 0 | No broken requirements |
| `python -c "import ee, geopandas, numpy, pandas, pyarrow, pyproj, rasterio, scipy, shapely, sklearn"` | 0 | All imports succeeded |
| `python scripts/build_boundary.py` | 0 | Dissolved and audited 198 wards, wrote GeoJSON and manifest. Included real-data rebuild in pytest |
| `python -m bengaluru_gis --help` | 0 | Help shows doctor, config and datasets |
| `python -m bengaluru_gis config validate` | 0 | PASSED, study years 2019 and 2024 |
| `python -m bengaluru_gis doctor --init-paths` | 0 | Packages, folders and boundary checksum recorded, independent review pending |
| `python -m bengaluru_gis datasets list` | 0 | Six catalog datasets, including optical cloud QA |
| `python -m bengaluru_gis datasets check` | 2 | BLOCKED, missing configured project. No authenticated request |
| Direct `ee.data.get_persistent_credentials()` probe with guarded error message | 2 | Installed client found no usable credentials. No credential values printed |
| `earthengine authenticate --help` | 0 | Installed CLI confirms localhost mode |
| `python -m pytest -q` | 0 | 28 passed, 0 failed |
| `python -m ruff check src tests scripts` and `python -m ruff format --check src tests scripts` | 0, 0 | All checks passed, 13 files formatted |
| `Get-FileHash -Algorithm SHA256 *.pdf` and manifest checksum audit | 0 | Both original hashes match. Three artifact references matched their manifest hashes |

The first package-index query failed DNS in the default shell sandbox. Approved package downloads followed by a local wheel install resolved it. The first build hit Windows path-length error 206 under the default sandbox temp directory. A short project-local TMP/TEMP path resolved it. The first projected dissolve exposed WGS84 round-trip validity defects. Source-coordinate dissolution produces a valid result in both CRS checks.

## Authenticated diagnostic repair

The default shell sandbox blocked OAuth's network access. With network access, the original CLI reproduced `FAILED / api_error / AssertionError` before any Earth Engine dataset request. With Earth Engine Python API 1.7.53, `ee.data.setDeadline(30000)` rebuilds the Cloud API resource immediately. The CLI called it before `ee.Initialize()` had created the SDK's `requests_session`. Isolating that call in a fresh process exposed the full internal traceback:

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File ".venv/Lib/site-packages/ee/data.py", line 426, in setDeadline
    _install_cloud_api_resource()
  File ".venv/Lib/site-packages/ee/data.py", line 262, in _install_cloud_api_resource
    assert state.requests_session is not None
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```

The diagnostic now loads existing credentials, initializes the configured project, sets the deadline, and verifies server computation before querying collections. Failures retain the stage and exception type, the upstream HTTP status when present, and stack locations for unexpected errors. Reports exclude raw provider messages and credentials. The boundary, reference protocol, defaults, existing boundary provenance and both original PDFs retained their SHA-256 hashes.

| Command (using the project venv) | Exit | Observed result |
|---|---:|---|
| `python -m bengaluru_gis datasets check` before the fix, with network access | 1 | Reproduced `AssertionError`, `remote_attempted=false` |
| `python -c "import ee; print(ee.__version__, flush=True); ee.data.setDeadline(30000)"` in a fresh process | 1 | Version 1.7.53 and the traceback above |
| `python -m bengaluru_gis datasets check` after the fix, with network access | 0 | `PASSED`, `remote_attempted=true`, `server_verified=true`, `aoi_scope=study_boundary` |
| `python -m pytest -q` | 0 | 35 passed. The regression requires initialization before setting the deadline |
| `python -m ruff check src tests scripts` and `python -m ruff format --check src tests scripts` | 0, 0 | Lint passed and all 13 files already formatted |

The [run manifest](../outputs/provenance/phase0_earth_engine_latest.json) has run ID `69a98887b0654b128e3408bcd8d17ae1`. Counts are metadata for assets whose footprints intersect the frozen polygon within each window. The band count is from one inspected asset per applicable year. Both Landsat collections were filtered to Level-2 surface temperature products (`L2SP`).

| Collection | 2019 | 2024 | Window and representative band check |
|---|---|---|---|
| AlphaEarth | Pass · 1 tile · 12/12 valid probes | Pass · 1 tile · 12/12 valid probes | Calendar year · all 64 bands A00–A63 |
| Sentinel-2 SR Harmonized | Pass · 48 assets | Pass · 48 assets | Jan–Apr · 26 bands observed, all 11 required present |
| Cloud Score+ | Pass · 48 assets | Pass · 48 assets | Jan–Apr · both required bands present |
| Dynamic World | Pass · 59 assets | Pass · 54 assets | Calendar year · all 10 required bands present |
| Landsat 8 | Pass · 5 assets | Pass · 6 assets | Mar–May · 19 bands observed, all five required present |
| Landsat 9 | Outside catalog dates | Pass · 6 assets | Mar–May · 19 bands observed, all five required present in 2024 |

The diagnostic verifies collection access and presence. Full valid pixel coverage and preprocessing QA remain Phase 1 work.

## Acceptance checklist

| Requirement | State |
|---|---|
| 1. Proposal and slides located and inspected | VERIFIED, all 20 pages including rendered image-only slides |
| 2. Original files preserved | VERIFIED, unchanged SHA-256 |
| 3. Specification faithful to proposal | IMPLEMENTED and reconciled against proposal text |
| 4. Project directories exist | VERIFIED, `doctor --init-paths` |
| 5. Installable environment | VERIFIED, isolated Windows install and pins |
| 6. Package imports | VERIFIED |
| 7. Validated configuration | VERIFIED |
| 8. CLI help | VERIFIED |
| 9. Dataset registry and tests | VERIFIED |
| 10. Automated tests | VERIFIED, 35 passing |
| 11. Methodology and experiment protocol | IMPLEMENTED with defined samples, masks, estimands, uncertainty and limits |
| 12. Earth Engine diagnostic | VERIFIED, authenticated computation and all 11 applicable collection-year checks passed over frozen BBMP |
| 13. Credentials stay out of source | VERIFIED, templates contain only empty project configuration and diagnostics expose boolean hints |
| 14. Research integrity | VERIFIED locally. Outputs are boundary provenance and Earth Engine diagnostic. No satellite-derived findings exist |
| 15. Complete implementation roadmap | IMPLEMENTED, Phases 0–7 |
| 16. Prerequisites and acceptance criteria per phase | IMPLEMENTED |
| 17. Saved workspace handoff | IMPLEMENTED, this file plus README, lock, tests, actual reports and stage contracts |

## Phase 1 entry point from Phase 0

1. Use the [passing Earth Engine report](../outputs/provenance/phase0_earth_engine_latest.json) as the access gate. If the credentials, project, or study scope change, rerun `python -m bengaluru_gis datasets check` and require exit 0, `server_verified=true`, and study boundary scope.
2. Build the Phase 1 acquisition and preprocessing commands listed in the [roadmap](IMPLEMENTATION_PLAN.md). Use the frozen boundary checksum `424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349` and process one declared smoke tile for each year. Audit count, projection, band schema, nodata and valid coverage before any full city batch.
3. Keep human validation pending until the independent reference protocol is executed in later phases. This does not prevent Phase 1 imagery QA.

## 2026-11-21 · Phase 2A label-recovery infrastructure

| State | Verified outcome |
|---|---|
| IMPLEMENTED | Dated multi-source discovery, Windows training and reference workspaces, revisioned review exports, conflict handling, v2 approval validation, and amended preparation and match integration. |
| VERIFIED WITH REAL DATA | Replayed the frozen water draws, checked 90 authenticated exploratory probability/WorldCover tiles, and audited 5,000 distinct review site-years. All queue groups preserve at least 50 m spacing, the fixed 250 m exclusion, and both predictor families. Real baseline cache totals remain 26,123 paired rows and 112 verified batches. |
| VERIFIED WITH REAL DATA | Both target classes and dates reached budgets 50/100/200/300/500 across all ten seeds under hypothetical full acceptance. No recovered candidates are human-confirmed. The minimum-degree water comparison reached 500 in 2024 and 435–438 in 2019 with original caps. |
| PENDING HUMAN REVIEW | Zero training or independent reference submissions. Four blinded packets passed Windows imagery/navigation smoke tests. The original 40 calibration sites, 120 final sites and 320 reserves remain intact, with R1 assigned 320 and R2 140 site-year records. |
| PENDING HUMAN APPROVAL | Strategy v2 has a proposed-only record. A named human decision is required for class 4 and separately for any reviewed water or sampler change. |
| BLOCKED | Legitimate four-class fitted models and city-wide inference require dated consensus, approval and a common feasible budget. Phase 3 also requires independently adjudicated and frozen reference labels. |

The evidence audit excluded 474 affected centers per year from recovery consideration at an eastern score-comparison seam. The raw provider values and the original Phase 1 rasters are preserved. The study boundary, protocol, baseline configuration, source PDFs, reference frame and original Phase 1/2 artifact checksums verified unchanged.

The test suite passed 68 tests. Ruff lint and format checks passed. The approval gate rejected the proposed-only record, the comparison gate rejected empty training submissions, the reference handoff remained pending, and Phase 2 fit refused the unsupported baseline without training.

[Runbook](PHASE2A_LABEL_RECOVERY.md) · [Forensic audit](../data/interim/phase2a/forensic_92a861a4ef22f9d6/manifest.json) · [Authenticated evidence](../data/interim/phase2a/evidence_80a21564befe6b3d/manifest.json) · [Discovery](../data/interim/phase2a/discovery_3e35e0124bf09201/manifest.json) · [Blinded packets](../data/interim/phase2a/assignments_152b2e263cda4030/manifest.json) · [Real-data QA](../outputs/provenance/phase2a_real_qa_004a098e7db5.json) · [Proposed approval](../configs/phase2a_ae858f7144ac.proposed.json).

## 2026-11-21 · Phase 2B review and validation

| State | Outcome |
|---|---|
| IMPLEMENTED | Blinded priority batches, locally versioned drafts and submissions, independent adjudication, scoped approval, amended budget audit, conditional RF/inference and the Phase 3 checklist. |
| VERIFIED WITH REAL DATA | Authenticated scene-level and exact-center checks isolate fractional mask weighting in the original band sum at easting 800,175 m. The unweighted diagnostic reproduces native values within 0.00000006. The 474 affected centers per year remain quarantined. None appear in the frozen training draws, matched cache, development proxy set, independent reference or recovery queue. |
| VERIFIED WITH REAL DATA | Rehashed 90 Phase 1 full tiles, four smoke tiles, the fixed configuration, boundary and source documents, 26,123 paired feature rows plus 112 matched batches, and all referenced Phase 2A outputs. Audited 5,000 site-years, all 108 role packets and four workbench smoke cases. Audited all 400 frozen budget rows. |
| PENDING HUMAN REVIEW | Zero training or reference submissions. The five first waves each contain 100 unreviewed site-years. The first two waves would supply at least 50 bare/open sites per year across all seeds under universal confirmation. The 40 calibration sites, 120 final sites and 320 ranked reserves stay in their separate pending workflow. |
| PENDING HUMAN APPROVAL | Separate class-4 and water decision templates. Actual approved class-4 support is zero in both years and the first common budget succeeds on 0/10 seeds in each year. The frozen water-500 draw stays unavailable. |
| BLOCKED | No genuine RF fit, bounded inference, citywide map or Phase 3 evaluation. Tested refusals for unsigned approval and promotion, an incomplete reference freeze, and fitting the frozen baseline. |

The final software verification passed 77 tests. Ruff lint passed and 71 Python files passed the format check.

[Runbook](PHASE2B_REVIEW_AND_VALIDATION.md) · [Scene-edge verification](../data/interim/phase2a/phase2b_seam_180826038a57a5c2/manifest.json) · [Integrity and impact](../data/interim/phase2b/integrity_bd7956eb7c0744/manifest.json) · [Review plan](../data/interim/phase2b/review_8767070ed09e4f/manifest.json) · [Workstation QA](../data/interim/phase2b/review_qa_201a1f2fcc5a65/manifest.json) · [Training review progress](../data/interim/phase2b/reconcile_0e44fce6b433f7/manifest.json) · [Reference workflow](../data/interim/phase2b/reference_36804e4a0f7422/manifest.json) · [Budget audit](../data/interim/phase2b/budgets_1c59d343ff1f08/manifest.json) · [Test transcript](../data/interim/phase2b/software_8b711a1c72061f/verification.txt) · [Readiness decision](../data/interim/phase2b/readiness_eff87723fb0814/manifest.json).

## 2026-11-24 · Phase 3 automated proxy experiment

Under the user-directed `bbmp_auto_proxy_v1` protocol, independent ground truth remains unavailable. The frozen human-reference archive remains separate. The previous-phase audit reverified 90 full rasters, 26,123 paired Phase 2 rows, 112 batches and 5,000 Phase 2A assignments. Authenticated controls reproduced the eastern weighted-score effect and retained all 948 site-years in quarantine.

The primary automated class-4 recipe supports 50 and 100 labels per class in both years across every fixed seed. All 1,080 feasible RF, logistic and k-NN fits completed with 2,520 unsupported combinations explicitly recorded. The sealed final proxy frame has 1,029 site-years. Four RF map products completed all 180 expected product-tiles with valid masks, and 10 QGIS GeoTIFF mosaics passed packaging checks.

**Performance measured against automated proxy labels; not independently validated land-cover accuracy.** Pytest passed all 88 tests, and Ruff lint and formatting passed. Readiness is `CONDITIONAL_GO_PHASE_4` for qualified proxy-map analysis. No change or thermal analysis was performed.

[Previous-phase audit](PHASE3_PREVIOUS_PHASE_AUDIT.md) · [Automated protocol](PHASE3_AUTOMATED_LABEL_PROTOCOL.md) · [Results](PHASE3_RESULTS.md) · [Verification handoff](PHASE3_VERIFICATION_HANDOFF.md) · [Readiness manifest](../data/interim/phase3/report_0afe86ebd8dde38e/manifest.json)

<!-- phase4:status -->
## 2026-11-25 · Phase 4 proxy-predicted land-cover change

**PHASE4_PROVISIONAL_COMPLETE** · Phase 3.5 PENDING. Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

28 scientific checks and 106 tests passed. 11 figures and the Phase 4 QGIS layer index are available. The scientific results use provisional proxy-supervised endpoint predictions.

[Technical handoff](PHASE4_VERIFICATION_HANDOFF.md) · [Artifact index](PHASE4_ARTIFACT_INDEX.md) · [Dependency manifest](../data/interim/phase4/dependency_52483a4aae81d52e/manifest.json) · [Upload package](../Phase4_Complete_Verification.md)
<!-- /phase4:status -->

<!-- phase4:phase35 -->
## Phase 3.5 · Independent technical audit

**CONDITIONAL_GO_PHASE_5**

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Replayed all 1,080 models, 555,660 held-out rows, and the paired-block intervals. The four endpoint maps and the original Phase 4 change statistics reconciled without numerical changes. The historical upload remains a preserved pending-status snapshot. The only numerical interpretation correction is the comparable-only 2019 WorldCover denominator. Phase 5 has not been run.

[Audit](PHASE3_5_INDEPENDENT_AUDIT.md) · [Phase 4 reconciliation](PHASE3_5_PHASE4_RECONCILIATION.md) · [Readiness](../data/interim/phase3_5/readiness_c2f9693a32af72cc/manifest.json) · [Upload package](../Phase3_5_Complete_Verification.md)
<!-- /phase4:phase35 -->

