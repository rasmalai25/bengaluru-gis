# Phase 4 — Matched AlphaEarth versus Sentinel-2 comparison

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Both models predict built-up gain at 132,399 centers. The union is 1,081,237, giving IoU 0.1225 and Dice 0.2182. Similar conclusions about the net direction can coexist with substantially different geographic predictions. AlphaEarth uses annual embeddings. Sentinel-2 uses the frozen January–April composite, so the endpoint time supports differ. The cross-tabs measure agreement among model outputs.

#### Matched class-area differences (AlphaEarth minus Sentinel-2)

| class | alphaearth_2019_km2 | sentinel_2019_km2 | alphaearth_2024_km2 | sentinel_2024_km2 | difference_2019_km2 | difference_2024_km2 |
| --- | --- | --- | --- | --- | --- | --- |
| Built-up | 489.4106 | 392.1565 | 501.6847 | 419.8089 | 97.2541 | 81.8758 |
| Vegetation | 181.0483 | 248.3118 | 161.8644 | 215.3091 | -67.2635 | -53.4447 |
| Water | 7.673 | 8.8176 | 10.0003 | 10.2254 | -1.1446 | -0.2251 |
| Bare/open | 33.2352 | 62.0812 | 37.8177 | 66.0237 | -28.846 | -28.206 |

#### Matched per-year class cross-tabs

| year | alphaearth_class | sentinel_class | pixels | km2 |
| --- | --- | --- | --- | --- |
| 2019 | 1 | 1 | 3602009 | 360.2009 |
| 2019 | 1 | 2 | 872854 | 87.2854 |
| 2019 | 1 | 3 | 7241 | 0.7241 |
| 2019 | 1 | 4 | 412002 | 41.2002 |
| 2019 | 2 | 1 | 231673 | 23.1673 |
| 2019 | 2 | 2 | 1553356 | 155.3356 |
| 2019 | 2 | 3 | 10036 | 1.0036 |
| 2019 | 2 | 4 | 15418 | 1.5418 |
| 2019 | 3 | 1 | 1006 | 0.1006 |
| 2019 | 3 | 2 | 7141 | 0.7141 |
| 2019 | 3 | 3 | 68553 | 6.8553 |
| 2019 | 3 | 4 | 30 | 0.003 |
| 2019 | 4 | 1 | 86877 | 8.6877 |
| 2019 | 4 | 2 | 49767 | 4.9767 |
| 2019 | 4 | 3 | 2346 | 0.2346 |
| 2019 | 4 | 4 | 193362 | 19.3362 |
| 2024 | 1 | 1 | 3819503 | 381.9503 |
| 2024 | 1 | 2 | 770852 | 77.0852 |
| 2024 | 1 | 3 | 7888 | 0.7888 |
| 2024 | 1 | 4 | 418604 | 41.8604 |
| 2024 | 2 | 1 | 250642 | 25.0642 |
| 2024 | 2 | 2 | 1343052 | 134.3052 |
| 2024 | 2 | 3 | 7227 | 0.7227 |
| 2024 | 2 | 4 | 17723 | 1.7723 |
| 2024 | 3 | 1 | 6383 | 0.6383 |
| 2024 | 3 | 2 | 6638 | 0.6638 |
| 2024 | 3 | 3 | 86183 | 8.6183 |
| 2024 | 3 | 4 | 799 | 0.0799 |
| 2024 | 4 | 1 | 121561 | 12.1561 |
| 2024 | 4 | 2 | 32549 | 3.2549 |
| 2024 | 4 | 3 | 956 | 0.0956 |
| 2024 | 4 | 4 | 223111 | 22.3111 |

#### Matched transition area differences

| source_code | destination_code | alpha_minus_sentinel_pixels | alpha_minus_sentinel_km2 | percentage_points |
| --- | --- | --- | --- | --- |
| 1 | 1 | 1271024 | 127.1024 | 17.867343 |
| 1 | 2 | -146358 | -14.6358 | -2.057419 |
| 1 | 3 | -15218 | -1.5218 | -0.213926 |
| 1 | 4 | -136907 | -13.6907 | -1.924562 |
| 2 | 1 | -261914 | -26.1914 | -3.68184 |
| 2 | 2 | -406627 | -40.6627 | -5.716134 |
| 2 | 3 | 9515 | 0.9515 | 0.133757 |
| 2 | 4 | -13609 | -1.3609 | -0.191308 |
| 3 | 1 | -8204 | -0.8204 | -0.115327 |
| 3 | 2 | 545 | 0.0545 | 0.007661 |
| 3 | 3 | -3619 | -0.3619 | -0.050874 |
| 3 | 4 | -168 | -0.0168 | -0.002362 |
| 4 | 1 | -182148 | -18.2148 | -2.560534 |
| 4 | 2 | 17993 | 1.7993 | 0.252936 |
| 4 | 3 | 7071 | 0.7071 | 0.0994 |
| 4 | 4 | -131376 | -13.1376 | -1.84681 |

#### Joint model agreement categories

| Category | Pixels | Fraction of C |
| --- | --- | --- |
| Same stable class | 4357610 | 0.612568 |
| Same change | 274865 | 0.038639 |
| Both change, different transitions | 168181 | 0.023642 |
| Only AlphaEarth changes | 427768 | 0.060133 |
| Only Sentinel-2 changes | 1157170 | 0.162668 |
| Both stable, different classes | 728077 | 0.102349 |

#### Built-up gain and loss overlap

| Event | alphaearth_only | dice | intersection | iou | neither | sentinel_only | union |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gain | 248286 | 0.218186 | 132399 | 0.122451 | 6032434 | 700552 | 1081237 |
| loss | 198697 | 0.145504 | 59247 | 0.07846 | 6358547 | 497180 | 755124 |

If an event union is empty, both overlap coefficients are recorded as unavailable. The two stable categories together give the counts where neither model predicts change. Within-year disagreements below use C. The earlier Phase 3 totals use each year's two-family support. Bare/open involvement, class margins, water edges, mixed vegetation neighborhoods and predictions of change all concentrate disagreement. The two margin strata use four-neighbor class edges. Mixed vegetation uses a 3 × 3 window with both vegetation and another supported class. Diagnostic strata overlap.

| year | condition | valid | different | fraction_different |
| --- | --- | --- | --- | --- |
| 2019 | all_common | 7113671 | 1696391 | 0.238469 |
| 2019 | bare_predicted_by_either | 759802 | 566440 | 0.74551 |
| 2019 | built_margin_either | 3081752 | 1293191 | 0.419629 |
| 2019 | water_edge_either | 53878 | 26274 | 0.487657 |
| 2019 | vegetation_mixed_neighborhood_either | 3003623 | 1155314 | 0.38464 |
| 2019 | either_family_temporally_changed | 2027984 | 968314 | 0.477476 |
| 2019 | both_families_temporally_stable | 5085687 | 728077 | 0.143162 |
| 2019 | low_minimum_score | 566914 | 298457 | 0.526459 |
| 2019 | intermediate_minimum_score | 2470603 | 904855 | 0.366249 |
| 2019 | high_minimum_score | 4076154 | 493079 | 0.120967 |
| 2024 | all_common | 7113671 | 1641822 | 0.230798 |
| 2024 | bare_predicted_by_either | 815303 | 592192 | 0.726346 |
| 2024 | built_margin_either | 3110849 | 1298397 | 0.417377 |
| 2024 | water_edge_either | 62700 | 31368 | 0.500287 |
| 2024 | vegetation_mixed_neighborhood_either | 2799296 | 1056453 | 0.3774 |
| 2024 | either_family_temporally_changed | 2027984 | 913745 | 0.450568 |
| 2024 | both_families_temporally_stable | 5085687 | 728077 | 0.143162 |
| 2024 | low_minimum_score | 515852 | 266179 | 0.515999 |
| 2024 | intermediate_minimum_score | 2495925 | 947961 | 0.379803 |
| 2024 | high_minimum_score | 4101894 | 427682 | 0.104265 |
