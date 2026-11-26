# Phase 4 — Technical handoff, reproducibility and readiness

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

28 named scientific checks completed, with 0 failures. The independent raster audit rederived every core product against actual source windows and sampled 201 geometry and code rows for standalone inspection. Decoding the original binary assets externally is needed to repeat the full-city equality and hash audit. The numerical tables and bounded rows here can be checked without local files.

- PASS · phase3 stage and lineage
- PASS · phase3.5 artifact scan
- PASS · four actual mapping models
- PASS · mosaic hashes
- PASS · exact CRS affine and dimensions
- PASS · decoded mosaics equal their 180 tiles
- PASS · Phase 1 validity and boundary masks
- PASS · class codes and score bounds
- PASS · coverage counts
- PASS · recomputed within-year disagreement
- PASS · Decoded GeoTIFF geometry, type, compression, nodata, band descriptions and model IDs
- PASS · Full independent scalar truth-table comparison across all core raster windows
- PASS · Independent raster frequency totals including unpopulated tile windows
- PASS · Independent A/B/C temporal mask conservation
- PASS · Four transition matrices independently reconstructed from class-pair conditions
- PASS · All class matrix marginals and areas against independently accumulated endpoints
- PASS · Gain, loss, persistence and zero-sum net accounting
- PASS · Maximum-score stratum partition of each transition
- PASS · Six matched categories are exhaustive
- PASS · Exact gain and loss set intersections, unions, IoU and Dice
- PASS · Spatial grid denominators, count conservation and decoded GeoPackage geometry
- PASS · Hotspot threshold and eligibility independently recalculated
- PASS · Directional sector and radial count conservation
- PASS · MMU decoded raster support and exact patch size totals
- PASS · Archived model IDs and reproduced baseline on the bounded sample
- PASS · Bare/open sensitivity partitions each alternative model summary
- PASS · Paired historical imagery metadata, geometry and acquisition years
- PASS · Actual deterministic audit samples include common and excluded support

#### Readiness decision

**PHASE4_PROVISIONAL_COMPLETE**

Phase 3.5 dependency is PENDING. This is an engineering and numerical decision for proxy-derived change. The test suite passed 106 tests. Both Ruff checks passed. The source lineage and decisions above govern any future regeneration.

The dependency manifest is `data/interim/phase4/dependency_52483a4aae81d52e/manifest.json`. Open the QGIS rasters and GeoPackage using `outputs/maps/phase4/figures_d949463f0bd8c9b7/qgis_phase4_layer_index.json`. The associated layers include all four original class mosaics, 17 primary and matched GeoTIFFs, two MMU layers and the 500 m/2 km GeoPackage grids with hotspot attributes. The artifact index and consolidated audit list figure paths, captions and hashes.

Run dependency validation before using a previous package. An upstream checksum or relevant Phase 3.5 decision change marks affected stages and files stale and emits a versioned correction record. Reconcile the scientific protocol and approved source hashes first. Run affected stages against the updated sources, record the new manifest IDs, rerun tests, regenerate the figures and package, and compare them with the archived provisional run. A new audit that changes mapping assumptions requires explicit source-gate reconciliation.

#### Reproduction commands

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/phase4.py integrity
& $py scripts/phase4.py change --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json'
& $py scripts/phase4.py spatial --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json'
& $py scripts/phase4.py robustness --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json' --spatial 'data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json'
& $py scripts/phase4.py variants --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json'
& $py scripts/phase4.py historical --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --robustness 'data/interim/phase4/robustness_e81192ed638fff75/manifest.json'
& $py scripts/phase4.py verification --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json' --spatial 'data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json' --robustness 'data/interim/phase4/robustness_e81192ed638fff75/manifest.json' --variants 'data/interim/phase4/variants_3b749eb8ea9083c0/manifest.json' --historical 'data/interim/phase4/historical_00d6be8ac3148fd2/manifest.json'
& $py scripts/phase4.py figures --base-matplotlib --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json' --spatial 'data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json' --robustness 'data/interim/phase4/robustness_e81192ed638fff75/manifest.json' --historical 'data/interim/phase4/historical_00d6be8ac3148fd2/manifest.json'
& ./scripts/phase4_software.ps1 -Report 'outputs/reports/phase4_software_verification_2026-11-25.txt'
& $py scripts/phase4.py package --integrity 'data/interim/phase4/integrity_a705bc4327a47908/manifest.json' --change 'data/interim/phase4/change_35c398f9121d46fd/manifest.json' --spatial 'data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json' --robustness 'data/interim/phase4/robustness_e81192ed638fff75/manifest.json' --variants 'data/interim/phase4/variants_3b749eb8ea9083c0/manifest.json' --historical 'data/interim/phase4/historical_00d6be8ac3148fd2/manifest.json' --verification 'data/interim/phase4/verification_2ccc7458de815c62/manifest.json' --figures 'data/interim/phase4/figures_d949463f0bd8c9b7/manifest.json' --tests 'outputs/reports/phase4_software_verification_2026-11-25.txt'
& $py scripts/phase4.py validate --dependency 'data/interim/phase4/dependency_52483a4aae81d52e/manifest.json'
```

Only the bounded alternative predictor and dated-context stages need the existing authenticated Earth Engine session when their artifacts are absent. This is an exploratory Phase 4 record.
