# Architecture and data movement

Phase 1 now implements asset pinning, deterministic UTM tiling, Earth Engine preprocessing and local GeoTIFF validation. `acquisition/graphs.py` builds reusable annual feature and QA images. `acquisition/exports.py` records synchronous `computePixels` requests, checksums and resumable local jobs. The primary 32-band full-area output includes Sentinel features, both family masks and Dynamic World candidate diagnostics. Complete AlphaEarth vectors remain available in the Earth Engine graph and bounded exports. [Acquisition runbook](ACQUISITION.md)

The Python package supplies actual configuration, catalog metadata, a CLI and provenance. Later phases add modules at the seams below as behavior becomes available. Source PDFs stay at project root. Earth Engine's authenticated operations are limited to live diagnostics in Phase 0.

```mermaid
flowchart LR
    CLI[Pipeline CLI] --> CFG[Validated settings]
    CFG --> REG[Dataset registry]
    CFG --> ACQ[Earth Engine acquisition]
    REG --> ACQ
    ACQ --> PRE[Preprocessing and QA]
    PRE --> FEAT[Feature extraction]
    PRE --> LABEL[Proxy label construction]
    FEAT --> SAMPLE[Matched spatial sampling]
    LABEL --> SAMPLE
    SAMPLE --> MODEL[Classification]
    MODEL --> EVAL[Evaluation]
    REVIEW[Independent review] --> EVAL
    MODEL --> CHG[Change detection]
    FEAT --> CHG
    REVIEW --> CHG
    PRE --> LST[Thermal processing]
    LST --> STATS[Spatial statistics]
    CHG --> STATS
    EVAL --> OUT[Reporting and visualization]
    STATS --> OUT
    QA[Quality checks and provenance] -.-> OUT
```

```mermaid
flowchart TD
    AOI[Frozen BBMP GeoJSON and grid] --> EE[Earth Engine filtered scenes]
    EE --> GRAPH[Masks, composites, labels and angles]
    GRAPH --> SMALL[Paired point and metadata exports]
    GRAPH --> RASTER[Windowed tile exports]
    SMALL --> LOCAL[Python joins, spatial split, fitting and evaluation]
    REVIEW[Blinded historical imagery review] --> LOCAL
    LOCAL --> INFER[Windowed inference]
    RASTER --> INFER
    RASTER --> GRID[500 m spatial aggregation]
    INFER --> GRID
    INFER --> PRODUCT[COG and GeoPackage]
    GRID --> PRODUCT
    LOCAL --> TABLES[Parquet and CSV]
    GRID --> TABLES
    MAN[Validated manifests and checksums] --> DASH[Streamlit and QGIS]
    PRODUCT --> DASH
    TABLES --> DASH
```

## Responsibilities and stage interfaces

| Layer | Files/module namespace | Input → output |
|---|---|---|
| Configuration and bootstrap | `config.py`, `defaults.toml`, `configs/`, `cli.py` | Defaults + optional overrides → validated config and artifact paths |
| Acquisition | `datasets.py`, `gee.py`; later `acquisition/` | Catalog, AOI, project OAuth → query diagnostics, Earth Engine stage graph and pinned asset lists |
| Preprocessing / features / labels | Later `preprocessing/`, `features/`, `labels/` | Scenes → QA, aligned feature views, masks and proxy eligibility |
| Sampling / classification / evaluation | Later `sampling/`, `classification/`, `evaluation/` | Small paired exports + reviewed points → frozen splits, models and evidence |
| Change / thermal / spatial statistics | Later `change_detection/`, `thermal/`, `spatial_statistics/` | Aligned grids and paired reference → transitions, angles, LST areas, associations and spatial inference |
| Reporting, visualization, validation | `provenance.py`; later `reporting/`, `visualization/`, `validation/`, `dashboard/` | Validated build products and manifests → release, QGIS styles, Streamlit and report |

Earth Engine does filtering, masking, tiled compositing, sampling, and continuous angular change before export. Local Python owns final paired tables, spatial split, scikit-learn pipelines, budgets and evaluation, consistent windowed inference by feature family, area closure and spatial stats. Prefer Earth Engine reductions when fewer scalar outputs suffice and verify agreement against local grid reference tests. GeoPandas/Shapely/PyProj own boundary and grid geometry, Rasterio reads/writes windows, NumPy/Pandas/PyArrow handle tables, and SciPy plus libpysal/esda support statistics when added. QGIS is a consumer of durable GIS files.

## Scale and export lifecycle

On the measured ~711.6 km² footprint, 10 m gives roughly 7.12 million pixels/year and 14.23 million for two years. At 64 × float32, the ideal clipped footprint is ~1.82 GB/year and 3.64 GB total (decimal). A ~36 × 35 km rectangular export would be ~12.6 million pixels/year and ~6.45 GB of two-year float32 embeddings before compression. Masks, bounding-box geometry, overviews, staging and derived maps change totals. Allow at least 20 GB for active intermediates in later phases. These are capacity estimates. A 1,024² × 64 float32 tile needs 256 MiB for one tensor. Two such inputs need 512 MiB before scratch buffers. Default 512² windows need 64 MiB per 64-band tensor, and classifiers may allocate copies. Benchmark peak resident RAM before increasing worker count.

At the top budget 2,000 matched training rows × (64+13) float32 predictors use ~0.62 MB/year before metadata. Reuse one larger eligible pool and immutable nested IDs. Full city processing remains necessary for maps. Export compact final maps and angular layers, sample predictors on the server and move full predictor tiles only once per dependency version as needed for local inference using the same fitted estimators. The AOI implies ~2,846 full-cell equivalents at 500 m and about 2,500 10 m samples or 278 nominal 30 m samples per full cell before masks. Use area-weighted/streaming aggregation and sparse queen weights to keep memory bounded.

Use Earth Engine batch tasks to Drive, a user-authorized GCS bucket or an EE asset as appropriate. Set CRS and explicit affine, region, no-data and format. Estimate bounding-box pixels and guard `maxPixels` accordingly (API default 100 million). Treat time, memory, simultaneous aggregations, batch concurrency, storage and queue quota independently. Prefer tiled GeoTIFF/COG with an index and overlap-free windows. Use `getInfo` only for bounded metadata/small probes, not bulk pixels. Start with one task and check granted concurrency. Persist task ID, tile, attempts, request settings and destination immediately. Poll READY/RUNNING to COMPLETED/FAILED/CANCELLED with backoff. Reuse completed tasks whose outputs validate, retry transient failures at most three times with exponential backoff and jitter, and split diagnosed memory failures into smaller deterministic tiles. Permanent permission/schema errors require correction. Audit completeness, sizes, SHA-256, dimensions, affine, masks, nodata, overlap and coverage before promotion. [Earth Engine exports](https://developers.google.com/earth-engine/guides/exporting_images), [Earth Engine quotas](https://developers.google.com/earth-engine/guides/usage).

Cache key = schema + stage/implementation version + input manifest hashes + effective scientific settings + AOI hash + grid + sorted asset IDs. Keep local raws immutable and cache completed outputs with matching checksums. Record dependency lock and code revision or source checksum. Treat failed or incomplete outputs as resumable only after validating their task/output metadata. Never permit provisional or smoke-test artifacts to be promoted to city-wide output.

## Dashboard contract for Phase 6

Load outputs from one manifest index with AOI, project title, years, coverage and reference status. Use the [data dictionary](DATA_DICTIONARY.md) as the typed schema. Validate availability, key uniqueness, unit/range, checksums and manifest compatibility at startup. Missing layers display status and provenance. Validation-pending and proxy-only outputs display their state. Model files remain outside dashboard ingestion.

| View | Inputs | Display controls and acceptance |
|---|---|---|
| Overview | AOI, mapped areas, changes, LST and metric summaries | Show title, study area, years and denominators. Link to source and evidence state. |
| Land-cover explorer | Aligned 2019/2024 class COGs, per-class area table | Year/family switch and synchronized view, fixed palette, nodata and coverage. |
| Representation comparison | Metrics and confusion table | Filter year, model and budget, display paired learning curves, support, intervals and evaluation source. |
| Urban change | Transition COG/table, gain/loss and angle COGs, agreement table | Consistent masks, class legend, angle in radians, overview of threshold calibration and change validity. |
| Thermal analysis | LST/anomaly COGs, grid GeoParquet, correlations, Moran/Gi* tables | Shared temperature ranges where applicable, coverage toggle, selective hotspot legends with q-values and unit labels. |
| Research methods | Config and provenance, reference summary, methods and citations | Show acquisition dates, assumptions, caveats and reproducibility metadata. |

QGIS consumes GeoPackage, COG and optional QML styles directly. For web mapping, use locally generated overviews or a permitted tile source. Serve color-rendered tiles with full-resolution data retained behind downloads. Compare displayed statistics against the versioned tables. No dashboard code belongs to Phase 0.

## Phase 2A extension

The `recovery` package reads the verified Phase 1/2 inputs, materializes bounded Earth Engine diagnostics, and builds a checksummed separate discovery lineage. `scripts/phase2a.py` exposes the forensic, reviewer, comparison and promotion entry points. The native Tk workbench reads verified local satellite windows and appends review revisions to one role-scoped SQLite workspace. The coordinator alone joins role submissions. An approved preparation manifest feeds the existing matched-data and classifier entry points.

## Phase 2B operational validation

`scripts/phase2b.py` dispatches bounded evidence diagnosis, role packet planning, optional registry binding, reviewer submission reconciliation, scoped approval, conditional fitting, and independent reference freezing. It reuses the native Tk workbench, Phase 2 sampler, paired graph, classifier factory and tiled inference. Derived products and manifests live in versioned Phase 2B directories. The readiness audit checks artifact lineage across the workflows.

## Phase 3 autonomous experiment

`src/bengaluru_gis/phase3` adds independent prior-stage audits, separate split designs, authenticated paired matching, repeatable fits, a final unlock, evaluation/bootstrap, and verification of prediction mosaics. `scripts/phase3.py` exposes the stages. It reuses the original geospatial grid, Sentinel and AlphaEarth source builders, model factory, and inference engine. The versioned report links the same model set to quantitative evaluation and aligned map artifacts.
