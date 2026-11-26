# Phase 3.5 — Executive audit summary and baseline integrity

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

**CONDITIONAL_GO_PHASE_5**

All 4,049 registered baseline files retained their hashes. The initial workspace had no Git metadata, so a tracked/untracked distinction was unavailable. The replay covered 1,080 fitted artifacts and 555,660 prediction rows. The four map IDs and central Phase 4 pixel totals were reproduced. Two confirmed implementation issues affected future class-4 eligibility and the legacy WorldCover context denominator, respectively. Actual archived model target membership and the built-up-change calculations were preserved. The phase decision is conditional because the experiment uses satellite proxy labels.

| component | evidence_status |
| --- | --- |
| Frozen provenance, manifest hashes and boundary | INDEPENDENTLY_RECOMPUTED |
| All model artifact predictions and evaluation tables | INDEPENDENTLY_RECOMPUTED |
| Factorial eligibility and rank prefixes | INDEPENDENTLY_RECOMPUTED |
| Paired intervals and independent random stream | INDEPENDENTLY_RECOMPUTED |
| Class-4 pools, actual target classes, split geometry and spacing | INDEPENDENTLY_RECOMPUTED |
| Historical training, fitting procedure and pre-final data flow | SOURCE_INSPECTED |
| WorldCover class interpretation and original export graph | SOURCE_INSPECTED |
| WorldCover coded context and same-year authenticated scene selection | INDEPENDENTLY_RECOMPUTED |
| Independent physical labels at the 28 locations | NOT_VERIFIED |
| Phase 3 maps and central Phase 4 pixel statistics | INDEPENDENTLY_RECOMPUTED |
| Phase 4 seasonal and patch-size sensitivity in this 3.5 audit | SOURCE_INSPECTED |
| True urban expansion or causal relationship | NOT_VERIFIED |
| Original timing and resource claims | REPORT_ONLY |

#### Active study geometry and protocol

```json
{
  "protocol": "bbmp_auto_proxy_v1",
  "spatial": {
    "block_m": 2000,
    "crs": "EPSG:32643",
    "exclusion_m": 250,
    "grid_m": 500,
    "origin_xy": [
      0,
      0
    ],
    "pixel_m": 10,
    "sample_spacing_m": 50
  },
  "experiment": {
    "bootstrap_seed": 3703,
    "budgets": [
      50,
      100,
      200,
      300,
      500
    ],
    "reference_seed": 1703,
    "seeds": [
      11,
      23,
      41,
      59,
      71,
      89,
      101,
      127,
      149,
      173
    ],
    "split_seed": 703,
    "statistics_seed": 2703
  },
  "windows": {
    "sentinel": [
      "01-01",
      "05-01"
    ],
    "thermal": [
      "03-01",
      "06-01"
    ]
  }
}
```
