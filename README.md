# Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features

GIS (DAS 703) · Proposal dated 14 November 2026 · Bengaluru, Karnataka, India · 2019 and 2024

Utkarsh Rastogi (BT2024119), Harshil Srivastav (BT2024187), Abhyudaya Singh (BT2024180).

The study compares annual 10 m AlphaEarth embeddings with a Sentinel-2 surface reflectance baseline as training labels become scarce. It maps 2019–2024 transitions and evaluates whether stronger land-cover change coincides with higher or increasing Landsat land surface temperature at 500 m. The approved proposal defines these three questions. Results will distinguish independent historical imagery review from Dynamic World proxy evaluation and describe thermal associations without causal claims.

Phase 0 establishes the package, Earth Engine diagnostics, provenance and frozen BBMP boundary. Phase 1 verified the pinned feature and proxy rasters across BBMP. Phase 2 verified the spatial split and paired features and prepared review frames. The four-class experiment remains blocked by the absence of eligible bare/open training labels. See [phase status](docs/PHASE_STATUS.md).

| Input | Role |
|---|---|
| AlphaEarth Satellite Embedding V1 | 64-dimensional annual feature family |
| Harmonized Sentinel-2 SR and Cloud Score+ | Same-season reflectance, NDVI, NDBI, MNDWI and optical QA |
| Dynamic World | Stable high-confidence four-class proxy training labels |
| Landsat 8 and 9 Collection 2 Level-2 | Landsat 8 seasonal LST for both endpoints, Landsat 9 sensitivity for 2024 |
| Historical BBMP wards and reviewed reference points | Fixed municipal footprint and independent evaluation |

## Install on Windows

Use 64-bit CPython 3.12 and PowerShell from the project root. The pinned runtime uses Earth Engine, GeoPandas, Shapely, PyProj, Rasterio, NumPy, Pandas, PyArrow, SciPy and scikit-learn. pytest and Ruff are development tools. Streamlit, plotting and PySAL will be added with their consuming stages. QGIS can load the final GeoTIFF/COG and GeoPackage products.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements-windows-py312.lock
& $python -m pip install --no-deps --no-build-isolation -e .
& $python -m pip check
```

If Windows reports WinError 206 during wheel installation, create a short workspace temporary directory and set `$env:TMP` and `$env:TEMP` to its resolved path for that shell before retrying. With a populated local wheelhouse you can append `--no-index --find-links tmp/wheelhouse` to the dependency install. For another platform start with Python 3.12 and use `python -m pip install -e ".[dev,gis]"`, then verify and produce a platform-specific lock. Windows is the verified target.

```powershell
& $python -m bengaluru_gis --help
& $python -m bengaluru_gis config validate
& $python -m bengaluru_gis doctor --init-paths
& $python -m bengaluru_gis datasets list
& $python -m bengaluru_gis datasets check
& $python -m pytest -q
& $python -m ruff check src tests scripts
& $python -m ruff format --check src tests scripts
```

`doctor` reports package versions, disk space, local credential indicators, boundary checksum and review status. `datasets check` runs authenticated catalog probes. Its exit codes are 0 for passed, 1 for config or verification failure, and 2 for blocked access. The check saves a machine-readable latest report and a separate run record.

## Connect Google Earth Engine

1. Select or create a Google Cloud project you are authorized to use. [Register it for noncommercial Earth Engine access](https://earthengine.google.com/noncommercial/), complete eligibility verification as prompted and [enable the Earth Engine API](https://console.cloud.google.com/apis/library/earthengine.googleapis.com). Ensure your Google account has the necessary permissions on that project. [Project setup and permissions](https://developers.google.com/earth-engine/guides/access).
2. In a local PowerShell window run the following, then sign into the authorized account and complete Google's browser consent. Localhost mode is for a browser on this machine. Use Google's documented notebook or gcloud mode in environments where localhost is unsuitable. [Authentication guide](https://developers.google.com/earth-engine/guides/auth).

```powershell
.\.venv\Scripts\earthengine.exe authenticate --auth_mode=localhost
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env and set BENGALURU_EE_PROJECT to the actual Cloud project ID.
.\.venv\Scripts\python.exe -m bengaluru_gis datasets check
```

If `.env` already exists, edit it in place. An explicit environment variable takes precedence over the local file, then over the `[earth_engine].project` setting. Keep the OAuth credential file in the standard user configuration. For already provisioned Google Application Default Credentials, set the research project explicitly and run the check. A successful check requires a real server computation, expected collection metadata for both years where applicable, and sparse valid-pixel evidence for annual embeddings. Review [the JSON](outputs/provenance/phase0_earth_engine_latest.json) for access and AOI scope. Sparse probes give evidence of presence. Phase 1 measures valid coverage.

## Where to continue

| Location | Purpose |
|---|---|
| Root PDFs and [source inventory](docs/SOURCE_INVENTORY.md) | Original proposal, course guidance and preserved hashes |
| `src/bengaluru_gis/` and `configs/` | Python package, canonical `defaults.toml` and an override example. Copy the example to `configs/local.toml` or pass `--config` before the CLI command. |
| `data/boundaries/` and `scripts/build_boundary.py` | Frozen WGS84 historic BBMP vector, source metadata and reproducible derivation |
| `data/reference_labels/` | Review instructions and later adjudicated references |
| [Specification](docs/PROJECT_SPEC.md), [methodology](docs/METHODOLOGY.md), [experiment protocol](docs/EXPERIMENT_PROTOCOL.md), [references](docs/REFERENCES.md) | Scientific scope, choices and validation design |
| [Architecture](docs/ARCHITECTURE.md), [data dictionary](docs/DATA_DICTIONARY.md), [decisions](docs/DECISIONS.md), [roadmap](docs/IMPLEMENTATION_PLAN.md) | Stage boundaries, caching, export and dashboard contracts |

Use `acquire inspect` to pin imagery, `acquire plan` to estimate bytes, `acquire run --scope smoke` to verify both 1 km² tiles and `acquire run --scope full` to process the full BBMP plan. `acquire status` reads the local journal without contacting Earth Engine. See [the acquisition runbook](docs/ACQUISITION.md) for options, resume commands and QA. Sampling and training, evaluation, change, thermal and spatial analysis will have separate stage commands.

Use `phase2 prepare` for frozen split, feasibility and reference artifacts, `phase2 match` for cached paired features, and `phase2 context` for bare/open review evidence. `phase2 supplement` requires an approved amendment and human-reviewed records. `phase2 fit` refuses unsupported four-class budgets. [Phase 2 runbook](docs/SAMPLING_AND_CLASSIFICATION.md) · [Bare/open proposal](docs/BARE_OPEN_AMENDMENT.md)

## Phase 2A label recovery

Use the Windows review app for separately assigned training and independent reference sites. Recovery leads from Dynamic World, Sentinel-2 and WorldCover require same-year human evidence before they can enter an approved experiment. The baseline has no eligible bare/open training support. See the [Phase 2A runbook](docs/PHASE2A_LABEL_RECOVERY.md) for data, launch commands and the approval gate.

## Phase 2B review operations

Use the [Phase 2B runbook](docs/PHASE2B_REVIEW_AND_VALIDATION.md) for blinded 100-site-year batches, the Windows draft and submission workflow, and separate class-4 and water decisions. Phase 2B reproduced the eastern-column score effect and retained its recovery quarantine. The readiness audit tracks training labels, paired features, real RF inference and independent reference review separately.

## Phase 3 automated proxy experiments

The owner-directed protocol `bbmp_auto_proxy_v1` uses the frozen training and holdout geography and automatic satellite-derived targets. The original human-reference frame stays archived with independent accuracy unavailable. Use the [Phase 3 results](docs/PHASE3_RESULTS.md) and [technical handoff](docs/PHASE3_VERIFICATION_HANDOFF.md) for observed fits, blocked budgets, source checks and the next-stage decision.

<!-- phase4:readme -->
## Phase 4 land-cover transition analysis

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Use the Phase 4 commands for source integrity, exact pixel accounting, spatial analysis, sensitivity and dependency validation. [Method](docs/PHASE4_CHANGE_METHOD.md) · [Runbook](docs/PHASE4_VERIFICATION_HANDOFF.md) · [Artifact index](docs/PHASE4_ARTIFACT_INDEX.md)
<!-- /phase4:readme -->

