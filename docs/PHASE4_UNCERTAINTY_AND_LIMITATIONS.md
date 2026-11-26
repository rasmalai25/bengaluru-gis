# Phase 4 — Uncertainty, sensitivities and suspicious transitions

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Scores are the archived maximum of uncalibrated RF class outputs. No class-wise score mosaics were saved, so entropy or class-score margin is unavailable over the study area. For each family we stratified by the lower of its two endpoint scores: low <0.50, intermediate [0.50, 0.70), high ≥0.70. Higher scores describe model behavior.

#### Score strata within all predicted change

| family | stratum | pixels | fraction_of_changed |
| --- | --- | --- | --- |
| alphaearth | high | 78802 | 0.090492 |
| alphaearth | intermediate | 444946 | 0.510954 |
| alphaearth | low | 347066 | 0.398554 |
| sentinel | high | 396075 | 0.247513 |
| sentinel | intermediate | 1015568 | 0.634644 |
| sentinel | low | 188573 | 0.117842 |

#### Minimum mapping unit (MMU)

Same-code patches use four-neighbor adjacency even across tile seams. The sensitivity layer flags whole components under 4, 9 or 25 pixels. The primary transition rasters retain all prediction centers. The experiment measures how many changed centers and built-up events would be withheld.

| family | minimum_pixels | raw_changed_pixels | removed_patches | removed_pixels | removed_gain | removed_loss | retained_changed_pixels | changed_fraction_removed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | 4 | 870814 | 50963 | 78633 | 33651 | 33909 | 792181 | 0.090298 |
| alphaearth | 9 | 870814 | 66827 | 163956 | 70559 | 71101 | 706858 | 0.188279 |
| alphaearth | 25 | 870814 | 76979 | 309180 | 131036 | 131998 | 561634 | 0.355047 |
| sentinel | 4 | 1600216 | 365006 | 505992 | 258595 | 218911 | 1094224 | 0.316202 |
| sentinel | 9 | 1600216 | 418077 | 788028 | 408654 | 329977 | 812188 | 0.492451 |
| sentinel | 25 | 1600216 | 440902 | 1099146 | 575732 | 440289 | 501070 | 0.686874 |

#### Archived fractional-mask seam

The matched-footprint rule keeps supported centers. The exclusion sensitivity withheld the 474 common centers from the archived 474 unique quarantine locations.

| family | withheld_common_centers | gain_pixels_withheld | loss_pixels_withheld | net_km2_after_withholding |
| --- | --- | --- | --- | --- |
| alphaearth | 474 | 34 | 18 | 12.2725 |
| sentinel | 474 | 62 | 57 | 27.6519 |

#### Diagnostic seed, label-recipe and geographic sensitivity

Reapplied ten archived RF pairs without refitting, using the original predictors and 100-label budget. The bounded unweighted draw used 4,280 distinct common centers from 214 frozen spatial blocks and 8,560 authenticated AlphaEarth feature vectors. The four archived baselines were reproduced at all 17,120 endpoints. The union-of-either-bare group includes sites where baseline or alternate assigns bare/open to either epoch. Alternative comparisons hold features and sample geometry fixed. Seed and label-recipe changes can also alter fitted training membership. The draw fixes the sampled geography. The block totals show where fitted-model substitutions change more of the sampled transition predictions. Seed and recipe changes can alter training-site geography together with class labels, so these comparisons cannot identify the isolated effect of candidate geography. No citywide extrapolation, independent validation or geographic uncertainty interval follows from the alternative-model draw.

| family | strategy | seed | group | sites | exact_transition_differences | stable_vs_change_differences | baseline_gain | variant_gain | baseline_loss | variant_loss | baseline_net | variant_net |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | temporal | 11 | all | 4280 | 0 | 0 | 278 | 278 | 166 | 166 | 112 | 112 |
| alphaearth | temporal | 11 | either_bare | 422 | 0 | 0 | 65 | 65 | 99 | 99 | -34 | -34 |
| alphaearth | temporal | 11 | neither_bare | 3858 | 0 | 0 | 213 | 213 | 67 | 67 | 146 | 146 |
| alphaearth | temporal | 23 | all | 4280 | 290 | 239 | 278 | 240 | 166 | 193 | 112 | 47 |
| alphaearth | temporal | 23 | either_bare | 499 | 166 | 122 | 88 | 56 | 100 | 108 | -12 | -52 |
| alphaearth | temporal | 23 | neither_bare | 3781 | 124 | 117 | 190 | 184 | 66 | 85 | 124 | 99 |
| alphaearth | temporal | 173 | all | 4280 | 306 | 249 | 278 | 275 | 166 | 136 | 112 | 139 |
| alphaearth | temporal | 173 | either_bare | 469 | 163 | 117 | 82 | 77 | 99 | 62 | -17 | 15 |
| alphaearth | temporal | 173 | neither_bare | 3811 | 143 | 132 | 196 | 198 | 67 | 74 | 129 | 124 |
| alphaearth | exploratory | 11 | all | 4280 | 153 | 132 | 278 | 264 | 166 | 190 | 112 | 74 |
| alphaearth | exploratory | 11 | either_bare | 463 | 91 | 74 | 69 | 67 | 100 | 118 | -31 | -51 |
| alphaearth | exploratory | 11 | neither_bare | 3817 | 62 | 58 | 209 | 197 | 66 | 72 | 143 | 125 |
| alphaearth | spectral_corroborated | 11 | all | 4280 | 91 | 80 | 278 | 284 | 166 | 161 | 112 | 123 |
| alphaearth | spectral_corroborated | 11 | either_bare | 437 | 61 | 50 | 66 | 82 | 99 | 88 | -33 | -6 |
| alphaearth | spectral_corroborated | 11 | neither_bare | 3843 | 30 | 30 | 212 | 202 | 67 | 73 | 145 | 129 |
| sentinel | temporal | 11 | all | 4280 | 0 | 0 | 535 | 535 | 353 | 353 | 182 | 182 |
| sentinel | temporal | 11 | either_bare | 601 | 0 | 0 | 148 | 148 | 165 | 165 | -17 | -17 |
| sentinel | temporal | 11 | neither_bare | 3679 | 0 | 0 | 387 | 387 | 188 | 188 | 199 | 199 |
| sentinel | temporal | 23 | all | 4280 | 791 | 668 | 535 | 435 | 353 | 471 | 182 | -36 |
| sentinel | temporal | 23 | either_bare | 698 | 318 | 237 | 173 | 82 | 168 | 245 | 5 | -163 |
| sentinel | temporal | 23 | neither_bare | 3582 | 473 | 431 | 362 | 353 | 185 | 226 | 177 | 127 |
| sentinel | temporal | 173 | all | 4280 | 689 | 582 | 535 | 472 | 353 | 400 | 182 | 72 |
| sentinel | temporal | 173 | either_bare | 690 | 324 | 253 | 156 | 209 | 171 | 122 | -15 | 87 |
| sentinel | temporal | 173 | neither_bare | 3590 | 365 | 329 | 379 | 263 | 182 | 278 | 197 | -15 |
| sentinel | exploratory | 11 | all | 4280 | 254 | 218 | 535 | 551 | 353 | 365 | 182 | 186 |
| sentinel | exploratory | 11 | either_bare | 693 | 204 | 168 | 153 | 185 | 171 | 177 | -18 | 8 |
| sentinel | exploratory | 11 | neither_bare | 3587 | 50 | 50 | 382 | 366 | 182 | 188 | 200 | 178 |
| sentinel | spectral_corroborated | 11 | all | 4280 | 131 | 124 | 535 | 527 | 353 | 372 | 182 | 155 |
| sentinel | spectral_corroborated | 11 | either_bare | 648 | 103 | 96 | 150 | 152 | 165 | 180 | -15 | -28 |
| sentinel | spectral_corroborated | 11 | neither_bare | 3632 | 28 | 28 | 385 | 375 | 188 | 192 | 197 | 183 |

On the bounded draw, alphaearth has a seed-11 baseline net count of +112, with alternate fits ranging from +47 to +139. sentinel has a seed-11 baseline net count of +182, with alternate fits ranging from -36 to +186. These net counts concern the sampled centers.

| family | strategy | seed | blocks | different | bare_different | blocks_with_difference | median_block_fraction | max_block_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | exploratory | 11 | 214 | 153 | 91 | 110 | 0.05 | 0.2 |
| alphaearth | spectral_corroborated | 11 | 214 | 91 | 61 | 65 | 0 | 0.15 |
| alphaearth | temporal | 23 | 214 | 290 | 166 | 145 | 0.05 | 0.3 |
| alphaearth | temporal | 173 | 214 | 306 | 163 | 154 | 0.05 | 0.35 |
| sentinel | exploratory | 11 | 214 | 254 | 204 | 144 | 0.05 | 0.3 |
| sentinel | spectral_corroborated | 11 | 214 | 131 | 103 | 99 | 0 | 0.15 |
| sentinel | temporal | 23 | 214 | 791 | 318 | 209 | 0.15 | 0.55 |
| sentinel | temporal | 173 | 214 | 689 | 324 | 199 | 0.15 | 0.55 |

The Phase 3 WorldCover comparison matched only **1 of 28** 2024 bare/open targets, using the 2021 product. The 2019 comparison matched 20 of 33 using the 2020 product. These are date-mismatched modeled comparisons that underline class-4 ambiguity. The bounded archived 1 km Sentinel seasonal replay changed 10.46%–14.11% of endpoint predictions. Four split-window runs reused the two frozen Sentinel endpoint models and respective January–April baselines. The decoded archives record whether a prediction changed. Reapplying the same archived model to the frozen baseline tile identifies sensitivity among baseline class-4 pixels. The archived differences do not encode the alternate class, so transitions into bare/open cannot be identified from these rasters.

| alternate_valid | baseline_valid | fraction_predictions_different | matched_qa_assets | model_id | paired_valid | pinned_assets | tile | window | year |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10000 | 10000 | 0.1411 | 24 | 01181eb1c449dcba1374c8cc | 10000 | 24 | e782000_n1436000_m1000 | jan_feb | 2019 |
| 10000 | 10000 | 0.1355 | 24 | 01181eb1c449dcba1374c8cc | 10000 | 24 | e782000_n1436000_m1000 | mar_apr | 2019 |
| 10000 | 10000 | 0.125 | 24 | 805ebc416a1a254bc555b571 | 10000 | 24 | e782000_n1436000_m1000 | jan_feb | 2024 |
| 10000 | 10000 | 0.1046 | 24 | 805ebc416a1a254bc555b571 | 10000 | 24 | e782000_n1436000_m1000 | mar_apr | 2024 |

#### Within-year seasonal sensitivity by baseline class group

| year | window | tile | baseline_group | paired_centers | different | fraction_different |
| --- | --- | --- | --- | --- | --- | --- |
| 2019 | jan_feb | e782000_n1436000_m1000 | baseline_bare | 1202 | 534 | 0.44426 |
| 2019 | jan_feb | e782000_n1436000_m1000 | baseline_other | 8798 | 877 | 0.099682 |
| 2019 | mar_apr | e782000_n1436000_m1000 | baseline_bare | 1202 | 172 | 0.143095 |
| 2019 | mar_apr | e782000_n1436000_m1000 | baseline_other | 8798 | 1183 | 0.134462 |
| 2024 | jan_feb | e782000_n1436000_m1000 | baseline_bare | 1396 | 688 | 0.492837 |
| 2024 | jan_feb | e782000_n1436000_m1000 | baseline_other | 8604 | 562 | 0.065318 |
| 2024 | mar_apr | e782000_n1436000_m1000 | baseline_bare | 1396 | 41 | 0.02937 |
| 2024 | mar_apr | e782000_n1436000_m1000 | baseline_other | 8604 | 1005 | 0.116806 |

#### Archived bare/open WorldCover context match counts

| year | worldcover_year | targets | matched |
| --- | --- | --- | --- |
| 2019 | 2020 | 33 | 20 |
| 2024 | 2021 | 28 | 1 |

#### Unusual transitions and dated imagery audit

| family | transition | common_pixels | common_km2 | same_transition_both | fraction_same_given_family | low_score_pixels | high_score_pixels | top_3_blocks | review_status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | 12 | 131242 | 13.1242 | 25233 | 0.192263 | 49758 | 5190 | b392_718 (2843) \| b391_726 (2291) \| b393_718 (2203) | unresolved model-predicted transition |
| alphaearth | 13 | 218 | 0.0218 | 106 | 0.486239 | 207 | 0 | b397_719 (40) \| b394_721 (24) \| b397_718 (19) | unresolved model-predicted transition |
| alphaearth | 14 | 126484 | 12.6484 | 32114 | 0.253898 | 39910 | 3297 | b386_720 (3465) \| b388_720 (2601) \| b395_715 (2284) | unresolved model-predicted transition |
| alphaearth | 21 | 274442 | 27.4442 | 91021 | 0.331658 | 99280 | 27525 | b389_711 (5458) \| b398_715 (4714) \| b387_713 (4606) | unresolved model-predicted transition |
| alphaearth | 31 | 201 | 0.0201 | 42 | 0.208955 | 201 | 0 | b397_718 (22) \| b398_715 (22) \| b386_715 (18) | unresolved model-predicted transition |
| alphaearth | 41 | 106042 | 10.6042 | 32579 | 0.307227 | 52153 | 5886 | b398_715 (3551) \| b391_723 (3416) \| b392_724 (2124) | unresolved model-predicted transition |
| sentinel | 12 | 277600 | 27.76 | 25233 | 0.090897 | 26219 | 46985 | b394_713 (3327) \| b393_715 (3296) \| b397_718 (3268) | unresolved model-predicted transition |
| sentinel | 13 | 15436 | 1.5436 | 106 | 0.006867 | 3767 | 5202 | b392_712 (1620) \| b394_721 (906) \| b389_713 (808) | unresolved model-predicted transition |
| sentinel | 14 | 263391 | 26.3391 | 32114 | 0.121925 | 23636 | 43380 | b396_716 (4119) \| b395_715 (3806) \| b396_719 (3491) | unresolved model-predicted transition |
| sentinel | 21 | 536356 | 53.6356 | 91021 | 0.169703 | 49450 | 184253 | b384_719 (7318) \| b389_711 (6769) \| b384_720 (6255) | unresolved model-predicted transition |
| sentinel | 31 | 8405 | 0.8405 | 42 | 0.004997 | 4380 | 1827 | b394_715 (509) \| b398_717 (495) \| b394_716 (438) | unresolved model-predicted transition |
| sentinel | 41 | 288190 | 28.819 | 32579 | 0.113047 | 33766 | 40380 | b392_713 (4154) \| b393_713 (4046) \| b389_717 (3908) | unresolved model-predicted transition |

Selected 12 centers deterministically, aiming for two distinct blocks per targeted code. Retrieved 24 actual 21 × 21 neighborhoods and found 24 clear centers under the Sentinel SCL 4/5/6/7 and Cloud Score+ cs_cdf ≥0.60 screen. The date selector prioritizes those SCL classes before ranking cs_cdf among assets with both products. Acquisition date, asset ID, center quality and clear fractions are preserved. On the RGB contact sheet, H31-1 retains a broad green-toned patch near the center in both scenes despite the selected water-to-built label. H13-2 shows a pronounced tone change at the sampled location. H41-1 develops a brighter elongated feature nearby. RGB contrast, mixed 10 m pixels and differing dates within the seasonal windows leave all twelve predictions unresolved. No WorldCover layer was used as same-year reference. [Cloud Score+ product documentation](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED)

| site_id | target_transition | year | acquired | center_scl | center_cs_cdf | valid_centers | clear_centers | assessment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H12-1 | 12 | 2019 | 2019-01-04 | 4 | 0.913725 | 441 | 441 | unresolved model-predicted transition |
| H12-1 | 12 | 2024 | 2024-02-12 | 5 | 0.905882 | 441 | 441 | unresolved model-predicted transition |
| H12-2 | 12 | 2019 | 2019-01-04 | 5 | 0.909804 | 441 | 441 | unresolved model-predicted transition |
| H12-2 | 12 | 2024 | 2024-02-07 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H13-1 | 13 | 2019 | 2019-01-04 | 5 | 0.898039 | 441 | 441 | unresolved model-predicted transition |
| H13-1 | 13 | 2024 | 2024-04-27 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H13-2 | 13 | 2019 | 2019-02-23 | 5 | 0.898039 | 441 | 441 | unresolved model-predicted transition |
| H13-2 | 13 | 2024 | 2024-02-12 | 6 | 0.890196 | 441 | 441 | unresolved model-predicted transition |
| H14-1 | 14 | 2019 | 2019-02-23 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H14-1 | 14 | 2024 | 2024-04-27 | 5 | 0.890196 | 441 | 441 | unresolved model-predicted transition |
| H14-2 | 14 | 2019 | 2019-01-04 | 5 | 0.909804 | 441 | 441 | unresolved model-predicted transition |
| H14-2 | 14 | 2024 | 2024-04-27 | 5 | 0.898039 | 441 | 441 | unresolved model-predicted transition |
| H21-1 | 21 | 2019 | 2019-01-04 | 5 | 0.905882 | 441 | 441 | unresolved model-predicted transition |
| H21-1 | 21 | 2024 | 2024-04-27 | 5 | 0.894118 | 441 | 441 | unresolved model-predicted transition |
| H21-2 | 21 | 2019 | 2019-01-19 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H21-2 | 21 | 2024 | 2024-02-07 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H31-1 | 31 | 2019 | 2019-01-19 | 5 | 0.905882 | 441 | 409 | unresolved model-predicted transition |
| H31-1 | 31 | 2024 | 2024-02-07 | 5 | 0.901961 | 441 | 381 | unresolved model-predicted transition |
| H31-2 | 31 | 2019 | 2019-01-19 | 5 | 0.905882 | 441 | 441 | unresolved model-predicted transition |
| H31-2 | 31 | 2024 | 2024-04-27 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H41-1 | 41 | 2019 | 2019-01-19 | 5 | 0.898039 | 441 | 441 | unresolved model-predicted transition |
| H41-1 | 41 | 2024 | 2024-04-27 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |
| H41-2 | 41 | 2019 | 2019-01-04 | 5 | 0.905882 | 441 | 441 | unresolved model-predicted transition |
| H41-2 | 41 | 2024 | 2024-02-07 | 5 | 0.901961 | 441 | 441 | unresolved model-predicted transition |

#### Scientific limitations

The study estimates classified map area. True classification and transition error, including omission and commission, remain unknown. We did not apply proxy-derived area adjustments or calculate confidence intervals for true built-up conversion. Results describe spatial predictions over a five-year interval. They do not establish the timing or causes of a particular conversion. Independent probability-sample reference data would be needed for reference-based area and error inference. [Olofsson et al., 2014](https://www.sciencedirect.com/science/article/pii/S0034425714000704)
