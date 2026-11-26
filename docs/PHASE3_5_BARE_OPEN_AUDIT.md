# Phase 3.5 — Bare/open rule and spatial enrollment audit

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

The corrected primary rule requires an annual bare winner, annual bare ≥0.34, margin ≥0.06, at least half of valid dates won by bare, at least six dates, at least three quarters, ≥0.31 in at least two quarterly bare scores, daily peak ≥0.44, frozen 3×3 homogeneity, and valid common features. Geometry gates the 2 km allocation, strict >250 m distance to other split blocks, archive-reference exclusion and seam quarantine. The audit independently rebuilt each candidate raster with the corrected fallback and compared all activated split tiles. It separately reconstructed 8,230 eligible full 3×3 class-4 windows from the published winner array. At tile rims or near the outer boundary the archived native QA supplies the homogeneity flag where a complete published array neighborhood is unavailable. The verified changed-guard difference is zero across those archived enrollments.

| year | method | class_code | candidate_count | candidate_blocks |
| --- | --- | --- | --- | --- |
| 2019 | frozen_dw | 4 | 0 | 0 |
| 2019 | temporal | 4 | 3439 | 17 |
| 2019 | spectral_corroborated | 4 | 3439 | 17 |
| 2019 | conservative | 4 | 2090 | 14 |
| 2019 | exploratory | 4 | 3947 | 21 |
| 2019 | temporal_water_pack | 4 | 3439 | 17 |
| 2024 | frozen_dw | 4 | 0 | 0 |
| 2024 | temporal | 4 | 2886 | 20 |
| 2024 | spectral_corroborated | 4 | 2869 | 20 |
| 2024 | conservative | 4 | 1522 | 14 |
| 2024 | exploratory | 4 | 3193 | 23 |
| 2024 | temporal_water_pack | 4 | 2886 | 20 |

#### Threshold sensitivity

| year | condition | count |
| --- | --- | --- |
| 2019 | existing_frozen_bare_bypasses | 0 |
| 2019 | without_annual | 3453 |
| 2019 | without_common | 3439 |
| 2019 | without_dates | 3439 |
| 2019 | without_homogeneity | 3840 |
| 2019 | without_margin | 3838 |
| 2019 | without_peak | 3461 |
| 2019 | without_quarter_hits | 3439 |
| 2019 | without_quarters | 3551 |
| 2019 | without_share | 3540 |
| 2019 | without_winner | 3470 |
| 2024 | existing_frozen_bare_bypasses | 0 |
| 2024 | without_annual | 2908 |
| 2024 | without_common | 2886 |
| 2024 | without_dates | 2886 |
| 2024 | without_homogeneity | 3341 |
| 2024 | without_margin | 3067 |
| 2024 | without_peak | 2945 |
| 2024 | without_quarter_hits | 2886 |
| 2024 | without_quarters | 2886 |
| 2024 | without_share | 2894 |
| 2024 | without_winner | 3019 |

The threshold rows remove one rule at a time while keeping the remaining rules and geometry. The largest changes under this diagnostic arise from the margin and homogeneity in 2019 and the homogeneity in 2024. The spatial table gives the leading blocks; the complete counts and all class-4 rank budgets appear in the appendix. Agreement with the conservative or spectral recipe increases internal support, with a shared observational source. Locations near a cutoff, short-lived exposed soil, dry vegetation, and mixed impervious surfaces are plausible ambiguities. [Dynamic World product study](https://doi.org/10.1038/s41597-022-01307-4)

| year | method | block_id | candidates | fraction_of_year |
| --- | --- | --- | --- | --- |
| 2019 | temporal | b398_719 | 930 | 0.270427 |
| 2019 | temporal | b394_716 | 753 | 0.218959 |
| 2019 | temporal | b393_719 | 624 | 0.181448 |
| 2019 | temporal | b396_716 | 306 | 0.088979 |
| 2019 | temporal | b392_712 | 161 | 0.046816 |
| 2024 | temporal | b398_719 | 787 | 0.272696 |
| 2024 | temporal | b394_716 | 745 | 0.258143 |
| 2024 | temporal | b393_719 | 287 | 0.099446 |
| 2024 | temporal | b400_718 | 238 | 0.082467 |
| 2024 | temporal | b396_716 | 191 | 0.066182 |

#### Leakage and assignment

| partition | frozen_blocks | chosen_blocks | site_years | within_class_spacing_m | quarantine_or_reference_intersections |
| --- | --- | --- | --- | --- | --- |
| train | 128 | 125 | 30827 | 50 | 0 |
| calibration | 43 | 42 | 1058 | 50 | 0 |
| final | 43 | 42 | 1029 | 50 | 0 |

| split_pair | nearest_centers_m |
| --- | --- |
| calibration_to_final | 520.864666 |
| train_to_calibration | 510.09803 |
| train_to_final | 510 |

Train, calibration and final have disjoint IDs across years. Archived signatures verify frozen training membership, and the unlock pins the pre-final model and calibration hashes with the prespecified temporal RF seed-11 budget 100. The training code consumes no final artifact. Spatially held-out proxy agreement can share sensor and temporal signals. Dynamic World labels derive from Sentinel-2, and the Sentinel predictor shares that sensor and may share scene dates. AlphaEarth embeddings can also encode related sensor and temporal information. This is source dependence, with no evidence of split-ID leakage.
