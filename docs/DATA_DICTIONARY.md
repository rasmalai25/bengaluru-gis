# Data dictionary

Status: Phase 1 feature and QA rasters implement the schema below. Other raster and table definitions remain contracts for later phases.

| Input | Temporal support and resolution | Bands and interpretation | Terms |
|---|---|---|---|
| GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL | Catalog starts 2017 and covers both endpoints, 10 m local UTM tiled | A00–A63 unit-vector components, dimensionless; observed masks and projection retained | CC BY 4.0, credit Google and Google DeepMind per catalog |
| COPERNICUS/S2_SR_HARMONIZED | Since Mar 2017, use Jan–Apr. 10 m B2/3/4/8, 20 m B5/6/7/8A/11/12 and SCL | 10 reflectance bands scaled by 0.0001; SCL categorical QA; derived NDVI/NDBI/MNDWI | Copernicus Sentinel Data Terms, preserve attribution |
| GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED | Since Jun 2015, joined to Sentinel scenes; 10 m | cs and cs_cdf clarity scores on [0,1] | CC BY 4.0 with catalog attribution |
| GOOGLE/DYNAMICWORLD/V1 | Since Jun 2015, per clear Sentinel-2 observation at 10 m | Nine probabilities sum to 1, label 0–8. Annual stack records confidence, margin, seasonal support, class and stability | CC BY 4.0, attribute Google, National Geographic Society and WRI per catalog, acknowledge modified Copernicus data |
| LANDSAT/LC08/C02/T1_L2 | Since Mar 2013, primary both years; 30 m product, ~100 m thermal source | ST_B10 scaled K, QA_PIXEL, QA_RADSAT, ST_QA (0.01 K), ST_CDIST (0.01 km), L2SP filter | U.S. public domain, courtesy USGS |
| LANDSAT/LC09/C02/T1_L2 | Since 2021, use 2024 sensitivity only | Same product schema as Landsat 8. Track sensor per observation | U.S. public domain, courtesy USGS |
| BBMP 2012 and human reference | Fixed boundary, dated imagery review both years | Boundary CRS EPSG:4326, polygon; reference points keyed by stable ID and year | [Boundary attribution](../data/boundaries/README.md); source-specific imagery terms |

| Study code | Cover | Dynamic World label codes |
|---|---|---|
| 1 | Built-up, including roofs and impervious pavement | 6 |
| 2 | Vegetation, including trees, managed grass, active crops and scrub | 1, 2, 4, 5 |
| 3 | Open water | 0 |
| 4 | Bare/open unvegetated soil, rock or cleared ground | 7 |
| Null / raster 0 | Missing, ambiguous, masked or outside support as applicable | 3 flooded vegetation, 8 snow/ice excluded from proxy construction |

## Phase 1 GeoTIFF bands

All files use EPSG:32643, a 10 m affine aligned to the fixed lattice, Float32 and explicit nodata −9999. Year, tile ID, product and export ID are embedded in the GeoTIFF. Integer QA values are stored exactly as Float32 to keep a single GeoTIFF dtype. Valid zeros are distinct from nodata. Outside BBMP pixel centers are nodata in all bands.

| Bands | Values |
|---|---|
| `A00`–`A63` | Full AlphaEarth vector in the `alphaearth` product. Missing vectors are masked in all 64 bands. |
| `B2,B3,B4,B5,B6,B7,B8,B8A,B11,B12,NDVI,NDBI,MNDWI` | 13 Sentinel feature bands in `sentinel` and `analysis`. Reflectance is unitless DN × 0.0001. Indices are on [−1,1] and share the complete-vector mask. |
| `aoi,alpha_valid,s2_valid,common_features,eligible` | Binary flags within AOI. `alpha_tile_count` is the count of overlapping valid full AlphaEarth vectors. |
| `s2_native_days,s2_matched_days,s2_scl_days,s2_clear_days` | Unique days supporting native data, matched QA, SCL clear, and final full reflectance. |
| `dw_winner,dw_candidate` | Annual winner 1–6, where 5 is flooded vegetation and 6 is snow/ice. Candidate 1–4 passes the proxy-only gates or is 0 if rejected. Use `eligible` to require paired features. |
| `dw_days,dw_quarters,dw_probability,dw_margin,dw_agreement,dw_homogeneous` | Unique clear days, quarters represented, top score, top-two gap, daily agreement and binary 3×3 homogeneity. Probabilities/ratios are on [0,1] with nodata where there are no observations. |
| `dw_exclusion` | First failing gate. 0 eligible, 1 too few days, 2 too few quarters, 3 tied winner, 4 excluded winner, 5 low probability, 6 low margin, 7 low agreement, 8 mixed neighborhood, 9 missing paired features. |

`quality` contains the 19 QA bands. `analysis` is the 13 Sentinel feature bands followed by those 19 QA bands. Class areas in Phase 1 summaries are pixel-center counts × 100 m² within the fixed boundary.

## Phase 2 tables and maps

| Artifact | Key and fields |
|---|---|
| `split_blocks.geojson`, `block_class_support.csv` | WGS84 display geometry carrying the 2 km UTM block ID/bounds, quadrant and split. Support table is keyed by year/split/label/block, with eligible counts before and after the 250 m exclusion. |
| `feasibility.csv`, `nested_samples.parquet` | Feasibility keyed by year/label/seed/budget, candidate pixels/blocks, selected count, per-block cap and availability flag. Per-coordinate rank is a nested prefix. Pixel IDs are derived from north/east grid indices. |
| `matched_supported.parquet` | Unique year/pixel ID, label, source, split, block, exact UTM center, tile ID and ordered 77 feature columns. Seed/budget membership stays in the nested table. `PROXY` and approved `REVIEWED_TRAIN` have distinct origins. |
| Bare/open queue and GeoJSON footprints | Review ID, original year/pixel, split, location, ranked probability/agreement/margin/support and 10 m target footprint. `PENDING_REVIEW` entries are requests for review. |
| Private reference frame and blinded assignments | Paired site ID and coordinates, independent calibration/final splits, primary/reserve status, stratum population and draw sizes, primary inclusion probability. Reviewer files omit splits, proxy labels, weights and strata. Reviewer evidence includes date bounds, provider, imagery reference, terms, class, decision, confidence and rationale. |
| Classification tiles when legitimate training is possible | UInt8 class codes (0 nodata, 1–4 classes), separate Float32 uncalibrated maximum model class score (−9999 nodata), model ID, year, source identity and tile QA. |

See [Phase 2 runbook](SAMPLING_AND_CLASSIFICATION.md) for freeze, reviewer handoff and resumption details.

## Output schemas and validity

| Entity / key | Fields and units |
|---|---|
| Sample / `sample_id, year` | UTM cell center in m, reference lon/lat where needed, block_id, class_code, confidence, margin, clear_day_count, quarter_count, temporal_agreement, split, source type, A00…A63 and ten Sentinel reflectances plus three indices. Unique sample per grid pixel and year, both families complete for paired comparisons. |
| Reference / `site_id, year, reviewer_id` | Coordinates and chip footprint, capture date and provider, class or null, quality, explanation, stratum, inclusion probability, calibration/final role, review state. Adjudicated table additionally records adjudicator, timestamp and inclusion reason. |
| Model metrics / `run_id, year, family, model, budget, seed, evaluation_source, metric, class_code` | Value on [0,1] for scores, support n, confidence bounds and interval method, effective block count, seconds, peak memory bytes and feasible status. Confusion table carries true/predicted codes and both weighted and raw counts. Models use joblib with feature order and package versions. |
| Land-cover rasters / year and family | UInt8 class 1–4, 0 nodata on 10 m UTM grid. Float32 vote fraction/margin [0,1] if present and tagged uncalibrated. |
| Change / representation and date pair | UInt8 transition 11…44 (valid digits 1…4), 0 nodata. Change flags 0/1 with 255 nodata. Continuous angle Float32 in [0,π], radians. Matrix records area m², pixel count and shared validity denominator. |
| Thermal / year, sensor scenario and date pair | Float32 degrees Celsius or Celsius differences, thermal grid nominal 30 m. Valid date count integer, QA support and paired mask. |
| Analytic grid / `grid_id, run_id` | EPSG:32643 clipped geometry, original UTM indices, clipped area m², each valid area m², common fraction, exclusion code, built and vegetation fractions [0,1] per year, deltas in [−1,1], expansion/loss fractions, mean angle in radians, raw/anomaly LST and deltas °C, observation counts, local Gi* statistic and p/q fields. |
| Provenance / run_id | Schema version, UTC timestamp, config and hash, dataset and asset identifiers, masks, input/output paths and SHA-256, units, CRS/affine, tags for real/provisional/synthetic_test/diagnostic, procedure, version, random seeds, hyperparameters, QA and validation status. |

Use masked/nodata float values (COG sentinel −9999 with metadata and internal mask, null in tables). Keep valid zeros in indices, differences, counts and probabilities. Export tables as typed Parquet/GeoParquet with CSV for small views. Preserve m² and radians in artifacts. Derive km², percent and display conversions on read. Validate code sets, keys, CRS, affine, checksum, bounds, count consistency and expected finite values. Label each output as research, provisional or diagnostic through its manifest. Keep synthetic files in temporary test directories.

## Phase 2A recovery outputs

Evidence GeoTIFFs store nine annual Dynamic World probabilities, eight quarterly bare/water means, two daily peaks, three daily winner counts and two dated WorldCover map codes on the frozen grid. Float32 nodata is −9999. The lead inventory Parquet adds year and pixel identity, paired-feature and buffer checks, bitwise provenance, spectral fields, risk flags, and provider values. `review_queue.csv` provides ranks, 10 m footprint metadata and viewer links. `expanded_capacity_by_seed.csv` records nested budget/seed feasibility under hypothetical confirmation. Role packets provide only site ID, assigned year, grid/geographic coordinates and pixel size. Reviewer history and exports store human decisions and capture bounds separately from approval. See [schemas and methods](PHASE2A_LABEL_RECOVERY.md).

## Phase 2B operational records

`quarantine.csv` lists exact grid centers and original/native scores. `aligned_windows.csv` records the original, native and unweighted comparison, and `native_asset_trace.csv` retains source masks and projections. Versioned role packets expose site-year and coordinates. Private draft revisions remain in SQLite. Review exports contain latest submitted rows and immutable submission history. `budget_readiness.csv` enumerates approved candidate support, actual prefix counts, spatial integrity, matched status and permission to fit. The Phase 3 checklist keeps software, training, models and independent evaluation separately auditable.

## Phase 3 proxy supervision

Automated roles are `AUTO_PROXY_TRAIN`, `AUTO_PROXY_VALIDATION` and `AUTO_PROXY_TEST`. Bare candidate evidence is keyed to year, projected 10 m location and block. The raster pool masks encode role-specific permitted centers and class, with the original per-pixel score evidence accessible from checksummed inputs. Training rows retain nested ranks, strategy and seed. Paired predictions retain site, model family and the proxy metric caveat. Class GeoTIFF nodata is 0, maximum uncalibrated score nodata is −9999, and disagreement nodata is 255. [Artifact contract and reproduction](PHASE3_EXPERIMENTS.md)

<!-- phase4:dictionary -->
## Phase 4 land-cover transitions

Class and transition nodata are 0. Binary GeoTIFF nodata is 255 and valid no-event is 0. Mask C is the common four-map support. The GeoPackage includes 500 m cells, 2 km blocks and descriptive hotspot units. [Phase 4 methods](PHASE4_CHANGE_METHOD.md) · [Artifact index](PHASE4_ARTIFACT_INDEX.md)
<!-- /phase4:dictionary -->

