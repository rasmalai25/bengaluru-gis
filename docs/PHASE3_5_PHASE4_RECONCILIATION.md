# Phase 3.5 — Phase 4 impact and reconciled results

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

All 10 original mosaics and 180 original product tiles were cross-checked with raster metadata, frozen per-family feature masks, mosaic lineage and tile bytes. The audit also compared 2,058 held-out model predictions with the class mosaics. The within-year counts use the two-family valid mask for each year. The primary change comparison uses the four-map intersection. All original Phase 4 checksums were preserved. The prior upload retains the historical pending status. This audit and its reconciliation manifest supersede that status for current use. Corrected WorldCover denominators supersede the corresponding legacy context interpretation. The numerical raster, table and figure artifacts remain valid as proxy-derived analyses.

| year | family | model_id | support | mosaic_sha256 | path | paired_pixel_support | differing_predictions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2019 | alphaearth | ecf9c105f7b1f6c08f091964 | 7115983 | a65a448f04502851deba02021527bf34c57741a1b1911de30dd478f79637dc6a | outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif | 7115063 | 1696979 |
| 2019 | sentinel | 01181eb1c449dcba1374c8cc | 7115063 | d10a33582685d0749addbd76cde3ab00ce71c248ad533b0759fb986b17ab3644 | outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif | 7115063 | 1696979 |
| 2024 | alphaearth | 2cea528b0316e87c36c84348 | 7115983 | ee7b26c2d6c57ec77303add2bdce8153577e88485252c613016ea6de42f50ff5 | outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif | 7113879 | 1641917 |
| 2024 | sentinel | 805ebc416a1a254bc555b571 | 7113879 | 7cf0664c05b8b227a81ccdaa9a2e9a37b0de3dbf1aa7091c805d04cef768bb27 | outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif | 7113879 | 1641917 |

| family | common_pixels | gain_pixels | loss_pixels | net_pixels | gain_km2 | loss_km2 | net_km2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | 7113671 | 380685 | 257944 | 122741 | 38.0685 | 25.7944 | 12.2741 |
| sentinel | 7113671 | 832951 | 556427 | 276524 | 83.2951 | 55.6427 | 27.6524 |

| event | intersection | union | iou | dice | alphaearth_only | sentinel_only |
| --- | --- | --- | --- | --- | --- | --- |
| gain | 132399 | 1081237 | 0.122451 | 0.218186 | 248286 | 700552 |
| loss | 59247 | 755124 | 0.07846 | 0.145504 | 198697 | 497180 |

#### Cross-phase impact by issue

| id | phase4_effect | invalidate_numeric_phase4 | disposition |
| --- | --- | --- | --- |
| P3-D01 | NO_PHASE4_EFFECT | False | Reverified exact manifest and model hashes. Historical fix retained. |
| P3-D02 | STATISTICAL_INTERPRETATION_CHANGE | False | Confirmed exclusion of 948 site-years from design. Phase 4 keeps its documented seam sensitivity. |
| P3-L01 | STATISTICAL_INTERPRETATION_CHANGE | False | Report spatially held-out agreement to a satellite proxy. |
| P3-L02 | STATISTICAL_INTERPRETATION_CHANGE | False | Bootstrap covers the retained block frame and fixed trained seeds. |
| P3-MASK01 | DOCUMENTATION_ONLY | False | Active register uses its own identifier and records no computational change. |
| P3-REF01 | UNRESOLVED_DEPENDENCY | False | Independent land-cover and change validation remain unavailable. No analytical reference data were added. |
| P3-WC01 | STATISTICAL_INTERPRETATION_CHANGE | False | Versioned mapped-only WorldCover comparison. Model targets, scores, and maps remain identical. |
| P35-LABEL01 | NO_PHASE4_EFFECT | False | Restricted fallback to codes 1–3 for derived recipes. Rebuilt every actual archived pool and compared exact labels. |
| P35-SENS01 | STATISTICAL_INTERPRETATION_CHANGE | False | Carry the limitations into any conditional thermal comparison. No independent change claim. |

Very low shared gain, marked within-year class disagreement, bare/open ambiguity, sparse patch sensitivity and seasonal Sentinel-2 changes constrain spatial interpretation. Archived 25-pixel filtering withheld approximately 35.5% and 68.7% of AlphaEarth and Sentinel-2 predicted changes on common support. Sentinel seasonal replay changed 10.46%–14.11% of endpoints on a bounded 1 km tile. The archived Phase 4 parent validator treats its pending status snapshot as stale when an audit arrives. The Phase 3.5 reconciled validator verifies the old dependency chain byte-for-byte and records the current status without regenerating its rasters. No validation of real-world change follows.
