# Phase 3.5 — Defect register and corrections

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

The frozen audit Markdown used P3-L03 for expected masking. The original machine register used P3-L03 for missing independent reference observations. They were written independently and encoded different concepts. The active records are P3-MASK01 and P3-REF01. The original Markdown and registered JSON remain checksum-exact. Three active Python files were changed. Phase 3 `reporting.py` now emits separate findings. `metrics.py` marks unmapped class and nodata as distinct states with undefined comparison agreement. `design.py` restricts fallbacks in derived class-4 recipes to codes 1–3. The archived frozen comparator still retains any class-4 candidates admitted by its own rules. Tests exercise both fixes. No archived pool changed in the corrected replay.

| id | issue | observed_evidence | phase4_effect | disposition | invalidate_numeric_phase4 |
| --- | --- | --- | --- | --- | --- |
| P3-D01 | Historical provenance collision | Two distinct input manifest.json files previously collapse to one digest. | NO_PHASE4_EFFECT | Reverified exact manifest and model hashes. Historical fix retained. | False |
| P3-D02 | Fractional Dynamic World scene edge | Frozen grouped reducer applies fractional T43PHQ masks as probability weights. | STATISTICAL_INTERPRETATION_CHANGE | Confirmed exclusion of 948 site-years from design. Phase 4 keeps its documented seam sensitivity. | False |
| P3-L01 | Shared satellite label source | Spatially held-out labels remain satellite-derived. | STATISTICAL_INTERPRETATION_CHANGE | Report spatially held-out agreement to a satellite proxy. | False |
| P3-L02 | Selective target frame | Temporal and proxy validity selections restrict inference to retained settings and targets. | STATISTICAL_INTERPRETATION_CHANGE | Bootstrap covers the retained block frame and fixed trained seeds. | False |
| P3-MASK01 | Expected evaluation masking | Original audit prose assigned this meaning to P3-L03. | DOCUMENTATION_ONLY | Active register uses its own identifier and records no computational change. | False |
| P3-REF01 | Independent reference availability | Original machine register assigned this meaning to P3-L03. | UNRESOLVED_DEPENDENCY | Independent land-cover and change validation remain unavailable. No analytical reference data were added. | False |
| P3-WC01 | Unmapped context counted as mismatch | Six 2019 herbaceous wetland values were coded as mismatches. Five are in the bare/open comparison. | STATISTICAL_INTERPRETATION_CHANGE | Versioned mapped-only WorldCover comparison. Model targets, scores, and maps remain identical. | False |
| P35-LABEL01 | Frozen class-4 passthrough | Derived label recipes could inherit a frozen bare/open candidate even when it failed their own gates. | NO_PHASE4_EFFECT | Restricted fallback to codes 1–3 for derived recipes. Rebuilt every actual archived pool and compared exact labels. | False |
| P35-SENS01 | Proxy-map instability | Low shared gain, class-4 ambiguity, seasonal differences and patch-size sensitivity remain. | STATISTICAL_INTERPRETATION_CHANGE | Carry the limitations into any conditional thermal comparison. No independent change claim. | False |
