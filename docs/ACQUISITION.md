# Phase 1 satellite acquisition and preprocessing

This phase uses the locked [methodology](METHODOLOGY.md) and [experiment protocol](EXPERIMENT_PROTOCOL.md). The source polygon remains the 711.5943 km² historic BBMP footprint. All paired features and validity measurements use the same EPSG:32643 grid with 10 m square pixels and origin (0,0). Phase 1 produces feature rasters, proxy candidates and QA evidence. Model training and Landsat LST processing belong to later phases.

## Pinned imagery and processing

- **Source inventory.** `acquire inspect` authenticates with the configured project, executes a server probe, and records asset IDs, UTC capture dates, dataset identifiers and exact half-open windows. AlphaEarth additionally records all 64 bands and native projection metadata. Subsequent graphs use the pinned assets. `--refresh` explicitly requests a new inventory. The previous inventory is retained by run ID.
- **AlphaEarth.** Filter by BBMP and calendar year. Require A00–A63 in order. Each tile contributes only fully valid vectors. Regrid with nearest neighbor, then mosaic ascending by source index, giving the last valid tile priority. A tile count band detects gaps (0) and overlaps (>1); one source tile per year intersects BBMP in this inventory. Full vectors remain available in the server graph, bounded downloads and the QA smoke products. No scaling or dimensionality reduction is applied.
- **Sentinel-2.** Filter to Jan 1 inclusive–May 1 exclusive. Join Cloud Score+ by exact `system:index`; exclude unmatched scenes from the primary composite and record them. Scale surface reflectance DN by 0.0001. Require ten band and B8A/B9 edge support, SCL 4–7, a 20 m native-SCL dilation of classes 3, 8, 9 and 10, and `cs_cdf >= 0.60`. QA is categorical. Require clear 10 m support over the contributing 20 m native pixel. Apply each native mask before bilinear reflectance resampling. Regrid the mask separately and accept only output pixels with complete interpolation support (within numerical tolerance). B5/B6/B7/B8A/B11/B12 remain 20 m observations represented on a 10 m grid. Mosaic same-day intersections by sorted index and take the per-pixel median of at least three complete clear dates. Compute NDVI, NDBI and MNDWI from the median reflectances. Mask absolute denominators below 1e−6 and require all 13 features. The four day counts record raw native, QA-matched native, SCL-cleared and final complete reflectance support. The SCL-to-final difference includes the Cloud Score+ condition and interpolation support. The alternate SCL-only graph and alternate target grid can support later sensitivity runs. Primary outputs use the frozen rules.
- **Dynamic World.** Use the calendar year and group the nine probabilities into built-up (1), vegetation (2), water (3), bare/open (4), flooded vegetation (5) and snow/ice (6). The last two compete in the annual scores and remain excluded as study labels. Mosaic UTC dates in stable index order. Average within each observed quarter at each pixel, then give each observed quarter equal weight. The annual winner must have at least six dates, at least three quarters, probability ≥0.7, margin ≥0.2 and daily winner agreement ≥0.7. Exclusions and daily ties remain in the agreement denominator. An annual tie or a mixed/incomplete 3×3 annual-winner neighborhood disqualifies the center. `dw_candidate` stores proxy quality before requiring both feature masks. `eligible` further requires common feature validity. Assign the first failing rule in order to `dw_exclusion`; see the [dictionary](DATA_DICTIONARY.md). These are proxy labels. Independent review remains pending.
- **Pairing.** `AnnualGraph.sample()` takes already approved Earth Engine point features and supplies the fixed projection explicitly. It reads both families on the same eligible pixel center. Provide a stable point identifier in `copy_properties`. Eligibility includes all predictor masks and the proxy label gate. Use separate reference evaluation procedures for independently reviewed labels.

## Export transport, integrity and resume

Tiles are nonoverlapping squares on the analysis lattice. The full plan includes all squares with nonzero overlap with BBMP. Compute the authoritative boundary pixel-center mask locally from the unchanged polygon. Scope QA considers only those centers. The chosen smoke tile is the nearest by centroid distance among 1 km squares entirely contained in BBMP with a 50 m neighborhood halo. Geographic bounds and pixel centers are recoverable from the plan's affine. Pass `--smoke-rank` for a documented geometry-ranked alternative.

`computePixels` uses the standard authenticated Earth Engine endpoint and an explicit affine, CRS, width, height and ordered band list. The API limits an uncompressed request to 48 MB. The client uses a conservative 40 MiB payload ceiling and estimates total bytes before it sends requests. Downloads go to the project disk. There is no Drive, Cloud Storage, or Earth Engine asset export destination. The lifecycle is a journaled synchronous request: queued locally, running, verified on disk, failed, or interrupted. There are no remote batch task IDs to recover. [Earth Engine computePixels limits](https://developers.google.com/earth-engine/reference/rest/v1/projects.image/computePixels).

Each plan fingerprints pinned source details, configuration, boundary, code and tile definitions. Jobs have stable identifiers, are protected by OS locks and write progress atomically. Catalog and plan manifests and per-tile ledgers live under `data/interim/phase1`. Output rasters live under `data/processed/phase1/<plan-id>/<year>/<product>/`. A verified tile with the correct checksum is reused when the same plan is run again. Keep the same year, product, tile and scope options for resume. A crashed process's lease is released by the OS and the next run records its incomplete attempt as interrupted. Network and quota failures can retry with backoff. A missing/corrupt file or failed attempt is recalculated on resume. Use `acquire status` to inspect active locks and verified and failed tiles. A partial report never validates full coverage. Persisted artifact manifests are under `outputs/provenance`.

The primary full product is `analysis`, a 32-band GeoTIFF carrying the 13 Sentinel features plus 19 named QA bands, including AlphaEarth validity and Dynamic World candidates. It avoids storing a redundant two-year 64-band city raster. For later embedding maps or change, use the full annual array in the server graph or opt into tiled `alphaearth` exports. A 4 km tile fits the per-request cap for that product. Phase 2 can locate eligible pixels using local QA rasters and obtain embeddings on the same grid from the pinned server graph.

Every downloaded tile is checked for expected dimensions, CRS, affine and dtype. Continuous features have a shared per-family mask. Checks include independent normalized-difference arithmetic, numeric ranges, embedding norms, finite values, counters, valid class codes, binary flags and eligibility gates. A temporary GeoTIFF is reopened and verified before atomic promotion. Output has named bands, explicit Float32 nodata −9999, year and tile identity. QGIS can load the GeoTIFFs directly. The independent smoke audit compares the exact raster masks between products and years. The candidate and clear-day QA figure is based on the actual exported data. It has 2019 and 2024 rows. Left panels show eligible proxy class (gray excluded, brick built-up, green vegetation, blue water, ochre bare). Right panels use a pale-to-blue scale for zero through 24 final clear dates. It is a diagnostic, not a classification map.

## Reproduce

Run from the project root using the existing environment and authorized Earth Engine project:

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m bengaluru_gis acquire inspect
& $py -m bengaluru_gis acquire plan --scope smoke
& $py -m bengaluru_gis acquire run --scope smoke --workers 1
& $py -m bengaluru_gis acquire plan --scope full --tile-m 5000
& $py -m bengaluru_gis acquire run --scope full --tile-m 5000 --workers 6 --timeout-s 240
& $py -m bengaluru_gis acquire status --scope full --tile-m 5000
& $py -m ruff check src tests scripts
& $py -m ruff format --check src tests scripts
& $py -m pytest -q
```

Use the report path printed by the relevant `acquire run` command:

```powershell
& $py scripts\phase1_qa.py <smoke-manifest-path> --sample-probe --sentinel-sensitivities
& $py scripts\phase1_qa.py <full-manifest-path>
```

The optional authenticated smoke probe compares a single QA-only eligible grid center against all 96 exported bands across both products. The second option isolates the effect of Cloud Score+ and writes the verified Sentinel 20 m smoke rasters. Neither run builds a sample frame. The full audit rechecks the SHA-256 of every file and compares each year's tile masks with independent polygon rasterization. It writes a WGS84 GeoJSON tile index and a coverage CSV. See [phase status](PHASE_STATUS.md) for observed outcomes and limitations.
