# Phase 4 Complete Verification

Prepared 2026-11-25 for **Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings**.

**Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.**

## Previous-phase integrity and Phase 3.5 dependency

`PHASE3_5_STATUS = PENDING`

`PHASE4_PROVISIONAL_EXECUTION = AUTHORIZED`

The project scan found no completed Phase 3.5 audit. The authorization covers engineering and exploratory analysis, with final scientific reconciliation pending.

Decoded all ten Phase 3 mosaics and compared every mapped window with its actual class and score tiles. All 180 product-tiles matched the Phase 1 feature support and frozen boundary. The class products share EPSG:32643, shape [3500, 4000], and affine [10.0, 0.0, 765000.0, 0.0, -10.0, 1455000.0]. The tracked RF settings are protocol `bbmp_auto_proxy_v1`, recipe `temporal`, 100 training labels per class, seed 11, 500 trees, sqrt features, and minimum leaf size 2. Feature ordering and preprocessing match the archived models. The hash audit matched the archived Phase 3 source checksums.

| Year | Family | Valid centers | Model ID | Model SHA-256 | Map SHA-256 | Valid-mask bit SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| 2019 | alphaearth | 7115983 | ecf9c105f7b1f6c08f091964 | 7f1a96f3c582fefeb18c5b2d9764866eaf6ae800ec0daa98ebfbeff8e7962252 | a65a448f04502851deba02021527bf34c57741a1b1911de30dd478f79637dc6a | cf24d84e0c596e3839fbdf7e31e7ef92cfabe4af1a2565ab5cc2e049b9e9373c |
| 2019 | sentinel | 7115063 | 01181eb1c449dcba1374c8cc | bfd7215dcd352695fa1d001b9daa7f8574314179975f7794210911c5fb2101e5 | d10a33582685d0749addbd76cde3ab00ce71c248ad533b0759fb986b17ab3644 | bb657524ca736c7a34ff6a66f005c51a9b02db5f1222803984f00662e631323c |
| 2024 | alphaearth | 7115983 | 2cea528b0316e87c36c84348 | 0e1de8a4fa175c4466e9919e2c52505f10c807a9c3daef070a02e01022d780cd | ee7b26c2d6c57ec77303add2bdce8153577e88485252c613016ea6de42f50ff5 | cf24d84e0c596e3839fbdf7e31e7ef92cfabe4af1a2565ab5cc2e049b9e9373c |
| 2024 | sentinel | 7113879 | 805ebc416a1a254bc555b571 | 9a54e38a246be1aa55cf2b0ddab57b5234e90b4138521b6992c7c02b28b610ef | 7cf0664c05b8b227a81ccdaa9a2e9a37b0de3dbf1aa7091c805d04cef768bb27 | 9eca665a1679e6b1e0b140e848fb48531cc31010d828c2d03ce35d884a81fe9d |

Archived within-year disagreement was reproduced exactly in 2019 (1,696,979 pixels), 2024 (1,641,917 pixels).

## Change method and common-mask audit

Phase 4 compares model-predicted 2019 and 2024 land-cover states within the historical 2012 BBMP boundary. Class definitions are 1 built-up, 2 vegetation, 3 water and 4 bare/open. Analyses use the original raster grid and centers, with zero class/transition nodata and 255 binary nodata. Mask A intersects the two AlphaEarth epochs. Mask B intersects the two Sentinel epochs. Mask C intersects all four and is the sole denominator for primary family comparisons. The own-family transition GeoTIFFs preserve A or B. To derive the matched view in QGIS, intersect them with the C mask.

| mask | valid_pixels | valid_km2 | excluded_inside_bb_municipal_pixels |
| --- | --- | --- | --- |
| A | 7115983 | 711.5983 | 0 |
| B | 7113671 | 711.3671 | 2312 |
| C | 7113671 | 711.3671 | 2312 |

The raster-center area is 711.5983 km², and the projected vector area is 711.594262867 km². Each eligible center contributes 100 m² (0.0001 km²) using the native grid area. B and C have the same membership because AlphaEarth covers all supported BBMP centers. Missing contributors use a bit code with weights 1, 2, 4 and 8 for AlphaEarth 2019, AlphaEarth 2024, Sentinel 2019 and Sentinel 2024. Boundary-partial cells carry both within-boundary missingness and out-of-boundary counts.

| missing_map_bits | pixels |
| --- | --- |
| 0 | 7113671 |
| 4 | 208 |
| 8 | 1392 |
| 12 | 712 |

Stable encoding is 10 × old code + new code. Row and column sums match independently counted year-specific classes. For each class, gain = column total minus persistence and loss = row total minus persistence. All class net counts sum to zero on each fixed footprint. For the five-year interval the annual area summary is net area ÷ 5. The separate compounded summary is (2024 built-up ÷ 2019 built-up)^(1/5) − 1 where defined. These summaries describe endpoint differences over a five-year interval.

## Transition matrices, class areas and built-up changes

Across the same 7,113,671 centers, AlphaEarth predicts 38.0685 km² gains and 25.7944 km² losses, a net increase of 12.2741 km². Sentinel-2 predicts 83.2951 km² gains and 55.6427 km² losses, a net increase of 27.6524 km². Vegetation is the largest predicted source of gain in both models.

#### alphaearth · own · exact counts

| 2019 → 2024 | Built-up | Vegetation | Water | Bare/open | 2019 total |
| --- | --- | --- | --- | --- | --- |
| Built-up | 4636260 | 131281 | 235 | 126490 | 4894266 |
| Vegetation | 274550 | 1402195 | 27485 | 107462 | 1811692 |
| Water | 227 | 13926 | 62452 | 915 | 77520 |
| Bare/open | 106047 | 71895 | 11174 | 143389 | 332505 |
| 2024 total | 5017084 | 1619297 | 101346 | 378256 | 7115983 |

#### alphaearth · common · exact counts

| 2019 → 2024 | Built-up | Vegetation | Water | Bare/open | 2019 total |
| --- | --- | --- | --- | --- | --- |
| Built-up | 4636162 | 131242 | 218 | 126484 | 4894106 |
| Vegetation | 274442 | 1401613 | 26991 | 107437 | 1810483 |
| Water | 201 | 13907 | 61724 | 898 | 76730 |
| Bare/open | 106042 | 71882 | 11070 | 143358 | 332352 |
| 2024 total | 5016847 | 1618644 | 100003 | 378177 | 7113671 |

#### sentinel · own · exact counts

| 2019 → 2024 | Built-up | Vegetation | Water | Bare/open | 2019 total |
| --- | --- | --- | --- | --- | --- |
| Built-up | 3365138 | 277600 | 15436 | 263391 | 3921565 |
| Vegetation | 536356 | 1808240 | 17476 | 121046 | 2483118 |
| Water | 8405 | 13362 | 65343 | 1066 | 88176 |
| Bare/open | 288190 | 53889 | 3999 | 274734 | 620812 |
| 2024 total | 4198089 | 2153091 | 102254 | 660237 | 7113671 |

#### sentinel · common · exact counts

| 2019 → 2024 | Built-up | Vegetation | Water | Bare/open | 2019 total |
| --- | --- | --- | --- | --- | --- |
| Built-up | 3365138 | 277600 | 15436 | 263391 | 3921565 |
| Vegetation | 536356 | 1808240 | 17476 | 121046 | 2483118 |
| Water | 8405 | 13362 | 65343 | 1066 | 88176 |
| Bare/open | 288190 | 53889 | 3999 | 274734 | 620812 |
| 2024 total | 4198089 | 2153091 | 102254 | 660237 | 7113671 |

#### Class areas and pixel-count conservation

| family | population | class_name | pixels_2019 | pixels_2024 | km2_2019 | km2_2024 | fraction_2019 | fraction_2024 | gain_pixels | loss_pixels | persistence_pixels | net_pixels | net_km2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | own | Built-up | 4894266 | 5017084 | 489.4266 | 501.7084 | 0.687785 | 0.705044 | 380824 | 258006 | 4636260 | 122818 | 12.2818 |
| alphaearth | own | Vegetation | 1811692 | 1619297 | 181.1692 | 161.9297 | 0.254595 | 0.227558 | 217102 | 409497 | 1402195 | -192395 | -19.2395 |
| alphaearth | own | Water | 77520 | 101346 | 7.752 | 10.1346 | 0.010894 | 0.014242 | 38894 | 15068 | 62452 | 23826 | 2.3826 |
| alphaearth | own | Bare/open | 332505 | 378256 | 33.2505 | 37.8256 | 0.046727 | 0.053156 | 234867 | 189116 | 143389 | 45751 | 4.5751 |
| alphaearth | common | Built-up | 4894106 | 5016847 | 489.4106 | 501.6847 | 0.687986 | 0.70524 | 380685 | 257944 | 4636162 | 122741 | 12.2741 |
| alphaearth | common | Vegetation | 1810483 | 1618644 | 181.0483 | 161.8644 | 0.254508 | 0.22754 | 217031 | 408870 | 1401613 | -191839 | -19.1839 |
| alphaearth | common | Water | 76730 | 100003 | 7.673 | 10.0003 | 0.010786 | 0.014058 | 38279 | 15006 | 61724 | 23273 | 2.3273 |
| alphaearth | common | Bare/open | 332352 | 378177 | 33.2352 | 37.8177 | 0.04672 | 0.053162 | 234819 | 188994 | 143358 | 45825 | 4.5825 |
| sentinel | own | Built-up | 3921565 | 4198089 | 392.1565 | 419.8089 | 0.551272 | 0.590144 | 832951 | 556427 | 3365138 | 276524 | 27.6524 |
| sentinel | own | Vegetation | 2483118 | 2153091 | 248.3118 | 215.3091 | 0.349063 | 0.302669 | 344851 | 674878 | 1808240 | -330027 | -33.0027 |
| sentinel | own | Water | 88176 | 102254 | 8.8176 | 10.2254 | 0.012395 | 0.014374 | 36911 | 22833 | 65343 | 14078 | 1.4078 |
| sentinel | own | Bare/open | 620812 | 660237 | 62.0812 | 66.0237 | 0.08727 | 0.092812 | 385503 | 346078 | 274734 | 39425 | 3.9425 |
| sentinel | common | Built-up | 3921565 | 4198089 | 392.1565 | 419.8089 | 0.551272 | 0.590144 | 832951 | 556427 | 3365138 | 276524 | 27.6524 |
| sentinel | common | Vegetation | 2483118 | 2153091 | 248.3118 | 215.3091 | 0.349063 | 0.302669 | 344851 | 674878 | 1808240 | -330027 | -33.0027 |
| sentinel | common | Water | 88176 | 102254 | 8.8176 | 10.2254 | 0.012395 | 0.014374 | 36911 | 22833 | 65343 | 14078 | 1.4078 |
| sentinel | common | Bare/open | 620812 | 660237 | 62.0812 | 66.0237 | 0.08727 | 0.092812 | 385503 | 346078 | 274734 | 39425 | 3.9425 |

#### Built-up metrics

| family | population | valid_pixels | gain_km2 | loss_km2 | net_km2 | gross_turnover_km2 | persistence_km2 | relative_net_change | net_km2_per_year | compounded_rate_per_year |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | own | 7115983 | 38.0824 | 25.8006 | 12.2818 | 63.883 | 463.626 | 0.025094 | 2.45636 | 0.004969 |
| alphaearth | common | 7113671 | 38.0685 | 25.7944 | 12.2741 | 63.8629 | 463.6162 | 0.025079 | 2.45482 | 0.004966 |
| sentinel | own | 7113671 | 83.2951 | 55.6427 | 27.6524 | 138.9378 | 336.5138 | 0.070514 | 5.53048 | 0.013721 |
| sentinel | common | 7113671 | 83.2951 | 55.6427 | 27.6524 | 138.9378 | 336.5138 | 0.070514 | 5.53048 | 0.013721 |

#### Source composition of predicted built-up gains

| family | population | source | pixels | km2 | share_of_built_gain |
| --- | --- | --- | --- | --- | --- |
| alphaearth | own | Vegetation | 274550 | 27.455 | 0.720937 |
| alphaearth | own | Water | 227 | 0.0227 | 0.000596 |
| alphaearth | own | Bare/open | 106047 | 10.6047 | 0.278467 |
| alphaearth | common | Vegetation | 274442 | 27.4442 | 0.720916 |
| alphaearth | common | Water | 201 | 0.0201 | 0.000528 |
| alphaearth | common | Bare/open | 106042 | 10.6042 | 0.278556 |
| sentinel | own | Vegetation | 536356 | 53.6356 | 0.643923 |
| sentinel | own | Water | 8405 | 0.8405 | 0.010091 |
| sentinel | own | Bare/open | 288190 | 28.819 | 0.345987 |
| sentinel | common | Vegetation | 536356 | 53.6356 | 0.643923 |
| sentinel | common | Water | 8405 | 0.8405 | 0.010091 |
| sentinel | common | Bare/open | 288190 | 28.819 | 0.345987 |

#### All transition areas and fractions

```csv
family,population,source_code,destination_code,source,destination,pixels,km2,pct_2019_source,pct_valid
alphaearth,own,1,1,Built-up,Built-up,4636260,463.626,94.72840258375822,65.15276947682422
alphaearth,own,1,2,Built-up,Vegetation,131281,13.1281,2.682342970324866,1.844875121258721
alphaearth,own,1,3,Built-up,Water,235,0.0235,0.0048015371457129,0.0033024249776875
alphaearth,own,1,4,Built-up,Bare/open,126490,12.649,2.584452908771203,1.7775478103306317
alphaearth,own,2,1,Vegetation,Built-up,274550,27.455,15.15434190800644,3.858216074996245
alphaearth,own,2,2,Vegetation,Vegetation,1402195,140.2195,77.39698580111852,19.70486719824935
alphaearth,own,2,3,Vegetation,Water,27485,2.7485,1.5170901014079656,0.3862431936669888
alphaearth,own,2,4,Vegetation,Bare/open,107462,10.7462,5.931582189467084,1.5101497572436584
alphaearth,own,3,1,Water,Built-up,227,0.0227,0.2928276573787409,0.0031900019997237
alphaearth,own,3,2,Water,Vegetation,13926,1.3926,17.96439628482972,0.1957002988905397
alphaearth,own,3,3,Water,Water,62452,6.2452000000000005,80.562435500516,0.8776299774746511
alphaearth,own,3,4,Water,Bare/open,915,0.0915,1.180340557275542,0.0128583781046132
alphaearth,own,4,1,Bare/open,Built-up,106047,10.6047,31.89335498714305,1.4902649430163055
alphaearth,own,4,2,Bare/open,Vegetation,71895,7.189500000000001,21.622231244642936,1.0103312500887087
alphaearth,own,4,3,Bare/open,Water,11174,1.1174,3.3605509691583584,0.1570267944709817
alphaearth,own,4,4,Bare/open,Bare/open,143389,14.3389,43.12386279905565,2.0150272984069804
alphaearth,common,1,1,Built-up,Built-up,4636162,463.6162000000001,94.7294970726012,65.17256701919445
alphaearth,common,1,2,Built-up,Vegetation,131242,13.1242,2.681633785618865,1.8449264802940704
alphaearth,common,1,3,Built-up,Water,218,0.0218,0.0044543375235436,0.0030645218200279
alphaearth,common,1,4,Built-up,Bare/open,126484,12.6484,2.5844148042563853,1.7780411829560294
alphaearth,common,2,1,Vegetation,Built-up,274442,27.4442,15.158496379143024,3.857951822624353
alphaearth,common,2,2,Vegetation,Vegetation,1401613,140.1613,77.4165236569468,19.703090007957915
alphaearth,common,2,3,Vegetation,Water,26991,2.6991,1.4908176436895568,0.379424350662267
alphaearth,common,2,4,Vegetation,Bare/open,107437,10.7437,5.934162320220627,1.510289132010744
alphaearth,common,3,1,Water,Built-up,201,0.0201,0.2619575133585299,0.0028255453478239
alphaearth,common,3,2,Water,Vegetation,13907,1.3907,18.124592727746645,0.1954968117024248
alphaearth,common,3,3,Water,Water,61724,6.1724000000000006,80.44311221165124,0.8676813982541504
alphaearth,common,3,4,Water,Bare/open,898,0.0898,1.1703375472435813,0.0126235807081885
alphaearth,common,4,1,Bare/open,Built-up,106042,10.6042,31.906532832659348,1.4906790038504734
alphaearth,common,4,2,Bare/open,Vegetation,71882,7.1882,21.62827363758906,1.0104768691158197
alphaearth,common,4,3,Bare/open,Water,11070,1.107,3.3308058925476605,0.1556158557234373
alphaearth,common,4,4,Bare/open,Bare/open,143358,14.3358,43.13438763720393,2.015246417777825
sentinel,own,1,1,Built-up,Built-up,3365138,336.5138,85.811098375266,47.30522398351006
sentinel,own,1,2,Built-up,Vegetation,277600,27.76,7.078806547896057,3.902345216696133
sentinel,own,1,3,Built-up,Water,15436,1.5436,0.3936183640969868,0.2169906367612446
sentinel,own,1,4,Built-up,Bare/open,263391,26.3391,6.71647671274096,3.702603058252202
sentinel,own,2,1,Vegetation,Built-up,536356,53.6356,21.60010116313441,7.539792042673888
sentinel,own,2,2,Vegetation,Vegetation,1808240,180.824,72.82134799876607,25.41922447636389
sentinel,own,2,3,Vegetation,Water,17476,1.7476,0.703792570469869,0.2456678134257263
sentinel,own,2,4,Vegetation,Bare/open,121046,12.1046,4.87475826762965,1.7015968267298276
sentinel,own,3,1,Water,Built-up,8405,0.8405,9.532072219197968,0.1181527793455727
sentinel,own,3,2,Water,Vegetation,13362,1.3362,15.153783342406095,0.1878355071523549
sentinel,own,3,3,Water,Water,65343,6.5343,74.10519869352204,0.9185552719545224
sentinel,own,3,4,Water,Bare/open,1066,0.1066,1.2089457448738885,0.0149852305511458
sentinel,own,4,1,Bare/open,Built-up,288190,28.819000000000003,46.42146092536871,4.051213501439693
sentinel,own,4,2,Bare/open,Vegetation,53889,5.3889000000000005,8.680405662261682,0.7575413594471827
sentinel,own,4,3,Bare/open,Water,3999,0.3999,0.6441563629569016,0.0562157007261089
sentinel,own,4,4,Bare/open,Bare/open,274734,27.4734,44.253977049412704,3.862056594970445
sentinel,common,1,1,Built-up,Built-up,3365138,336.5138,85.811098375266,47.30522398351006
sentinel,common,1,2,Built-up,Vegetation,277600,27.76,7.078806547896057,3.902345216696133
sentinel,common,1,3,Built-up,Water,15436,1.5436,0.3936183640969868,0.2169906367612446
sentinel,common,1,4,Built-up,Bare/open,263391,26.3391,6.71647671274096,3.702603058252202
sentinel,common,2,1,Vegetation,Built-up,536356,53.6356,21.60010116313441,7.539792042673888
sentinel,common,2,2,Vegetation,Vegetation,1808240,180.824,72.82134799876607,25.41922447636389
sentinel,common,2,3,Vegetation,Water,17476,1.7476,0.703792570469869,0.2456678134257263
sentinel,common,2,4,Vegetation,Bare/open,121046,12.1046,4.87475826762965,1.7015968267298276
sentinel,common,3,1,Water,Built-up,8405,0.8405,9.532072219197968,0.1181527793455727
sentinel,common,3,2,Water,Vegetation,13362,1.3362,15.153783342406095,0.1878355071523549
sentinel,common,3,3,Water,Water,65343,6.5343,74.10519869352204,0.9185552719545224
sentinel,common,3,4,Water,Bare/open,1066,0.1066,1.2089457448738885,0.0149852305511458
sentinel,common,4,1,Bare/open,Built-up,288190,28.819000000000003,46.42146092536871,4.051213501439693
sentinel,common,4,2,Bare/open,Vegetation,53889,5.3889000000000005,8.680405662261682,0.7575413594471827
sentinel,common,4,3,Bare/open,Water,3999,0.3999,0.6441563629569016,0.0562157007261089
sentinel,common,4,4,Bare/open,Bare/open,274734,27.4734,44.253977049412704,3.862056594970445
```

## Matched AlphaEarth versus Sentinel-2 comparison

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

## Spatial hotspots and directional summaries

The frozen polygon centroid is (782446.215 E, 1436230.844 N) meters in EPSG:32643. Eight 45° sectors are centered on N, NE, E, SE, S, SW, W and NW, measured clockwise from grid north, with North spanning [337.5°, 360°) and [0°, 22.5°). Radial bands use breaks at 5, 10 and 15 km. There are 3,021 500 m units and 214 frozen 2 km blocks. Citywide sums match the common matrices on both grids. A descriptive hotspot requires common support over at least half of the nominal cell and predicted built-up gain over at least 20% of its valid centers. Hotspot counts are descriptive and carry no spatial-test significance.

#### Highest absolute predicted-gain sector in each family

| family | sector_or_radius | valid | gain_km2 | loss_km2 | net_km2 |
| --- | --- | --- | --- | --- | --- |
| sentinel | E | 1199751 | 14.5648 | 12.1735 | 2.3913 |
| alphaearth | E | 1199751 | 8.0076 | 5.8383 | 2.1693 |

#### Directional and radial summaries, both populations

| family | population | sector_or_radius | valid | gain | loss | net | gain_km2 | loss_km2 | net_km2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alphaearth | common | N | 1051069 | 67615 | 41754 | 25861 | 6.7615 | 4.1754 | 2.5861 |
| alphaearth | common | NE | 570038 | 28736 | 21374 | 7362 | 2.8736 | 2.1374 | 0.7362 |
| alphaearth | common | E | 1199751 | 80076 | 58383 | 21693 | 8.0076 | 5.8383 | 2.1693 |
| alphaearth | common | SE | 751499 | 32052 | 31510 | 542 | 3.2052 | 3.151 | 0.0542 |
| alphaearth | common | S | 853595 | 45399 | 25476 | 19923 | 4.5399 | 2.5476 | 1.9923 |
| alphaearth | common | SW | 996295 | 57070 | 23500 | 33570 | 5.707 | 2.35 | 3.357 |
| alphaearth | common | W | 818637 | 29536 | 18739 | 10797 | 2.9536 | 1.8739 | 1.0797 |
| alphaearth | common | NW | 872787 | 40201 | 37208 | 2993 | 4.0201 | 3.7208 | 0.2993 |
| alphaearth | common | 0–5 km | 784784 | 18801 | 33569 | -14768 | 1.8801 | 3.3569 | -1.4768 |
| alphaearth | common | 5–10 km | 2355584 | 60929 | 80339 | -19410 | 6.0929 | 8.0339 | -1.941 |
| alphaearth | common | 10–15 km | 3238928 | 234623 | 119171 | 115452 | 23.4623 | 11.9171 | 11.5452 |
| alphaearth | common | 15+ km | 734375 | 66332 | 24865 | 41467 | 6.6332 | 2.4865 | 4.1467 |
| alphaearth | own | N | 1051177 | 67617 | 41754 | 25863 | 6.7617 | 4.1754 | 2.5863 |
| alphaearth | own | NE | 570100 | 28738 | 21374 | 7364 | 2.8738 | 2.1374 | 0.7364 |
| alphaearth | own | E | 1199829 | 80078 | 58383 | 21695 | 8.0078 | 5.8383 | 2.1695 |
| alphaearth | own | SE | 752479 | 32115 | 31514 | 601 | 3.2115 | 3.1514 | 0.0601 |
| alphaearth | own | S | 853935 | 45433 | 25511 | 19922 | 4.5433 | 2.5511 | 1.9922 |
| alphaearth | own | SW | 996807 | 57088 | 23523 | 33565 | 5.7088 | 2.3523 | 3.3565 |
| alphaearth | own | W | 818653 | 29536 | 18739 | 10797 | 2.9536 | 1.8739 | 1.0797 |
| alphaearth | own | NW | 873003 | 40219 | 37208 | 3011 | 4.0219 | 3.7208 | 0.3011 |
| alphaearth | own | 0–5 km | 785396 | 18803 | 33582 | -14779 | 1.8803 | 3.3582 | -1.4779 |
| alphaearth | own | 5–10 km | 2356196 | 60997 | 80349 | -19352 | 6.0997 | 8.0349 | -1.9352 |
| alphaearth | own | 10–15 km | 3239824 | 234682 | 119210 | 115472 | 23.4682 | 11.921 | 11.5472 |
| alphaearth | own | 15+ km | 734567 | 66342 | 24865 | 41477 | 6.6342 | 2.4865 | 4.1477 |
| sentinel | common | N | 1051069 | 136864 | 79932 | 56932 | 13.6864 | 7.9932 | 5.6932 |
| sentinel | common | NE | 570038 | 63854 | 57414 | 6440 | 6.3854 | 5.7414 | 0.644 |
| sentinel | common | E | 1199751 | 145648 | 121735 | 23913 | 14.5648 | 12.1735 | 2.3913 |
| sentinel | common | SE | 751499 | 87616 | 68345 | 19271 | 8.7616 | 6.8345 | 1.9271 |
| sentinel | common | S | 853595 | 101243 | 71279 | 29964 | 10.1243 | 7.1279 | 2.9964 |
| sentinel | common | SW | 996295 | 116776 | 60454 | 56322 | 11.6776 | 6.0454 | 5.6322 |
| sentinel | common | W | 818637 | 88403 | 46752 | 41651 | 8.8403 | 4.6752 | 4.1651 |
| sentinel | common | NW | 872787 | 92547 | 50516 | 42031 | 9.2547 | 5.0516 | 4.2031 |
| sentinel | common | 0–5 km | 784784 | 66029 | 52266 | 13763 | 6.6029 | 5.2266 | 1.3763 |
| sentinel | common | 5–10 km | 2355584 | 206124 | 177489 | 28635 | 20.6124 | 17.7489 | 2.8635 |
| sentinel | common | 10–15 km | 3238928 | 449084 | 271331 | 177753 | 44.9084 | 27.1331 | 17.7753 |
| sentinel | common | 15+ km | 734375 | 111714 | 55341 | 56373 | 11.1714 | 5.5341 | 5.6373 |
| sentinel | own | N | 1051069 | 136864 | 79932 | 56932 | 13.6864 | 7.9932 | 5.6932 |
| sentinel | own | NE | 570038 | 63854 | 57414 | 6440 | 6.3854 | 5.7414 | 0.644 |
| sentinel | own | E | 1199751 | 145648 | 121735 | 23913 | 14.5648 | 12.1735 | 2.3913 |
| sentinel | own | SE | 751499 | 87616 | 68345 | 19271 | 8.7616 | 6.8345 | 1.9271 |
| sentinel | own | S | 853595 | 101243 | 71279 | 29964 | 10.1243 | 7.1279 | 2.9964 |
| sentinel | own | SW | 996295 | 116776 | 60454 | 56322 | 11.6776 | 6.0454 | 5.6322 |
| sentinel | own | W | 818637 | 88403 | 46752 | 41651 | 8.8403 | 4.6752 | 4.1651 |
| sentinel | own | NW | 872787 | 92547 | 50516 | 42031 | 9.2547 | 5.0516 | 4.2031 |
| sentinel | own | 0–5 km | 784784 | 66029 | 52266 | 13763 | 6.6029 | 5.2266 | 1.3763 |
| sentinel | own | 5–10 km | 2355584 | 206124 | 177489 | 28635 | 20.6124 | 17.7489 | 2.8635 |
| sentinel | own | 10–15 km | 3238928 | 449084 | 271331 | 177753 | 44.9084 | 27.1331 | 17.7753 |
| sentinel | own | 15+ km | 734375 | 111714 | 55341 | 56373 | 11.1714 | 5.5341 | 5.6373 |

#### Primary 500 m hotspot denominators

| cell_size_m | family | threshold_gain_fraction | eligible_units | hotspots | total_hotspot_valid_pixels | total_hotspot_gain_pixels |
| --- | --- | --- | --- | --- | --- | --- |
| 500 | alphaearth | 0.2 | 2839 | 115 | 276255 | 74701 |
| 500 | sentinel | 0.2 | 2839 | 308 | 741816 | 185025 |

#### Hotspot threshold and grid-scale sensitivity

| cell_size_m | family | threshold_gain_fraction | eligible_units | hotspots | total_hotspot_valid_pixels | total_hotspot_gain_pixels |
| --- | --- | --- | --- | --- | --- | --- |
| 500 | alphaearth | 0.1 | 2839 | 505 | 1229183 | 207204 |
| 500 | alphaearth | 0.2 | 2839 | 115 | 276255 | 74701 |
| 500 | alphaearth | 0.3 | 2839 | 31 | 75631 | 27224 |
| 500 | sentinel | 0.1 | 2839 | 1496 | 3679541 | 599206 |
| 500 | sentinel | 0.2 | 2839 | 308 | 741816 | 185025 |
| 500 | sentinel | 0.3 | 2839 | 44 | 103514 | 36903 |
| 2000 | alphaearth | 0.1 | 177 | 23 | 839721 | 108031 |
| 2000 | alphaearth | 0.2 | 177 | 1 | 40000 | 8287 |
| 2000 | alphaearth | 0.3 | 177 | 0 | 0 | 0 |
| 2000 | sentinel | 0.1 | 177 | 109 | 4099014 | 576724 |
| 2000 | sentinel | 0.2 | 177 | 3 | 103948 | 25130 |
| 2000 | sentinel | 0.3 | 177 | 0 | 0 | 0 |

#### Actual counts by frozen 2 km block

```csv
block_id,frozen_partition,nominal_centers,bbmp_centers,valid,outside_footprint,missing_inside_footprint,alphaearth_gain,alphaearth_loss,alphaearth_net,alphaearth_change,sentinel_gain,sentinel_loss,sentinel_net,sentinel_change,transition_agreement_rate
b383_713,train,40000,13241,13241,26759,0,945,646,299,2656,1963,815,1148,3427,0.6320519598217658
b383_714,train,40000,4022,4022,35978,0,583,40,543,1091,710,459,251,1497,0.5437593237195425
b383_718,final,40000,1623,1623,38377,0,71,313,-242,480,210,343,-133,684,0.5169439309919901
b383_719,train,40000,148,148,39852,0,0,0,0,0,76,18,58,103,0.277027027027027
b384_712,final,40000,14686,14686,25314,0,2091,470,1621,4187,2618,866,1752,4472,0.5665259430750375
b384_713,calibration,40000,31025,31025,8975,0,2891,899,1992,4925,5178,1899,3279,7990,0.6112167606768735
b384_714,calibration,40000,38306,38298,1694,8,2380,1085,1295,3944,4688,2259,2429,7444,0.6942399080891952
b384_715,train,40000,16178,16178,23822,0,608,290,318,904,1891,1183,708,3369,0.6985412288292743
b384_716,train,40000,33440,33440,6560,0,4085,660,3425,4963,6272,2272,4000,9140,0.6027811004784689
b384_717,train,40000,34548,34548,5452,0,3437,1030,2407,5408,6105,2354,3751,9560,0.5714078962602755
b384_718,calibration,40000,37883,37883,2117,0,1351,551,800,2096,4718,2938,1780,8091,0.6820737533986221
b384_719,train,40000,35783,35783,4217,0,3937,404,3533,4876,9124,2420,6704,12940,0.5122823687225777
b384_720,calibration,40000,28197,28197,11803,0,4412,601,3811,5828,7588,1510,6078,10567,0.5077135865517608
b384_721,calibration,40000,18078,18078,21922,0,2362,347,2015,3068,4331,546,3785,5345,0.6044363314525943
b385_712,train,40000,26883,26883,13117,0,1096,363,733,2584,4002,1143,2859,5527,0.6203548711081353
b385_713,train,40000,40000,40000,0,0,2928,1047,1881,5025,4638,1549,3089,7133,0.764125
b385_714,train,40000,40000,40000,0,0,3462,1215,2247,5456,5629,3138,2491,9592,0.629725
b385_715,calibration,40000,40000,40000,0,0,2243,1269,974,4191,4809,1871,2938,7224,0.704175
b385_716,final,40000,40000,40000,0,0,1328,267,1061,1718,3515,1560,1955,5220,0.8106
b385_717,train,40000,40000,40000,0,0,2236,403,1833,4474,5096,2675,2421,9283,0.710275
b385_718,train,40000,40000,40000,0,0,1024,605,419,1989,4263,2036,2227,6781,0.770925
b385_719,final,40000,40000,40000,0,0,174,1263,-1089,1437,4531,2655,1876,7385,0.71625
b385_720,train,40000,40000,40000,0,0,2221,2424,-203,7022,6620,3901,2719,12570,0.5776
b385_721,train,40000,38725,38725,1275,0,2003,617,1386,3613,4770,2431,2339,8201,0.6681730148482892
b385_722,train,40000,34398,34398,5602,0,737,649,88,1490,3637,1681,1956,5682,0.7266410837839409
b385_723,train,40000,17176,17176,22824,0,1913,1096,817,3203,2565,872,1693,3812,0.6369352585002329
b386_712,train,40000,30009,30009,9991,0,2550,571,1979,4015,4032,1273,2759,5911,0.7410443533606584
b386_713,train,40000,40000,40000,0,0,4664,1415,3249,6762,6866,2302,4564,10104,0.656
b386_714,final,40000,40000,40000,0,0,1473,332,1141,1895,4864,2140,2724,7243,0.674325
b386_715,train,40000,40000,39940,0,60,2824,1429,1395,5119,4820,3044,1776,8765,0.6318978467701553
b386_716,final,40000,40000,40000,0,0,1518,1056,462,3032,3337,1663,1674,5276,0.7813
b386_717,calibration,40000,40000,39984,0,16,459,661,-202,1351,2738,1745,993,4711,0.8052721088435374
b386_718,train,40000,40000,40000,0,0,1147,1123,24,2774,4012,2880,1132,7526,0.68735
b386_719,calibration,40000,40000,40000,0,0,556,749,-193,1519,3156,2062,1094,5569,0.8026
b386_720,train,40000,40000,40000,0,0,331,3604,-3273,4362,3770,3281,489,7709,0.657375
b386_721,train,40000,40000,40000,0,0,765,874,-109,1792,4714,2336,2378,7197,0.66525
b386_722,train,40000,40000,40000,0,0,2080,1254,826,3974,4582,2266,2316,7614,0.725875
b386_723,final,40000,28166,28166,11834,0,3994,886,3108,6767,4843,1976,2867,8029,0.5679542711070085
b386_724,train,40000,233,233,39767,0,31,10,21,165,4,23,-19,136,0.6137339055793991
b387_711,final,40000,10071,10071,29929,0,717,719,-2,1955,2044,854,1190,3400,0.5419521398073677
b387_712,train,40000,37812,37812,2188,0,3497,397,3100,4272,5009,2302,2707,8139,0.6730138580344864
b387_713,calibration,40000,40000,40000,0,0,5644,929,4715,7575,7087,3184,3903,11325,0.6019
b387_714,train,40000,40000,39980,0,20,3410,750,2660,5005,5352,2577,2775,8630,0.651400700350175
b387_715,train,40000,40000,40000,0,0,2530,1549,981,4733,4269,3412,857,8304,0.684375
b387_716,train,40000,40000,40000,0,0,672,837,-165,2099,3175,2738,437,6220,0.73405
b387_717,train,40000,40000,40000,0,0,75,152,-77,227,1672,1543,129,3231,0.80695
b387_718,calibration,40000,40000,40000,0,0,95,93,2,192,2261,1482,779,3822,0.818075
b387_719,train,40000,40000,40000,0,0,251,1597,-1346,1906,1461,1341,120,2806,0.82085
b387_720,calibration,40000,40000,40000,0,0,702,2809,-2107,3625,3996,2743,1253,7042,0.648025
b387_721,calibration,40000,40000,40000,0,0,2102,2820,-718,5253,3486,2517,969,6349,0.667625
b387_722,train,40000,40000,40000,0,0,1811,1536,275,3913,2740,1649,1091,4702,0.77005
b387_723,train,40000,39527,39527,473,0,2520,1616,904,6543,5254,2328,2926,9026,0.652971386647102
b387_724,train,40000,14282,14282,25718,0,1204,359,845,2625,2226,1119,1107,4438,0.6183307659991598
b388_710,final,40000,8061,8017,31939,44,783,444,339,2499,1413,816,597,3094,0.5091680179618311
b388_711,calibration,40000,33024,33024,6976,0,4019,355,3664,5042,6087,1350,4737,7810,0.6898619186046512
b388_712,calibration,40000,39995,39995,5,0,4409,894,3515,5942,6962,2894,4068,10612,0.554544318039755
b388_713,train,40000,40000,39984,0,16,1915,1026,889,3518,4519,3135,1384,8231,0.6671418567426971
b388_714,train,40000,40000,40000,0,0,311,432,-121,903,2471,2317,154,4997,0.790575
b388_715,final,40000,40000,40000,0,0,119,571,-452,690,1885,1397,488,3297,0.814575
b388_716,train,40000,40000,39984,0,16,274,812,-538,1159,2324,1984,340,4425,0.7971688675470188
b388_717,train,40000,40000,40000,0,0,229,600,-371,841,3081,2329,752,5515,0.7698
b388_718,final,40000,40000,40000,0,0,149,933,-784,1096,2386,1765,621,4291,0.754375
b388_719,final,40000,40000,39976,0,24,432,1047,-615,1487,2823,1660,1163,4614,0.7396437862717631
b388_720,final,40000,40000,40000,0,0,1268,3137,-1869,4814,4254,2809,1445,7581,0.6666
b388_721,calibration,40000,40000,40000,0,0,1425,2056,-631,4138,3339,2106,1233,6020,0.740025
b388_722,calibration,40000,40000,40000,0,0,1719,2666,-947,5846,2949,2578,371,6430,0.72155
b388_723,train,40000,40000,40000,0,0,1512,1126,386,2880,3261,1950,1311,5559,0.733325
b388_724,train,40000,37014,36982,2986,32,4557,1271,3286,8905,5929,2704,3225,11715,0.5656265210102212
b388_725,train,40000,13082,13082,26918,0,1652,456,1196,4645,1929,896,1033,4671,0.6391224583397034
b388_726,final,40000,1514,1514,38486,0,47,33,14,395,170,154,16,498,0.5845442536327609
b389_710,final,40000,24221,24093,15779,128,1474,770,704,4225,3588,2812,776,7527,0.520483127879467
b389_711,final,40000,40000,39968,0,32,6326,1189,5137,8575,8418,3592,4826,13408,0.5034777822257807
b389_712,final,40000,40000,40000,0,0,1347,1011,336,2677,5252,2916,2336,8709,0.6566
b389_713,train,40000,40000,40000,0,0,946,1236,-290,4000,3467,3728,-261,8084,0.71105
b389_714,calibration,40000,40000,40000,0,0,398,331,67,729,2642,2132,510,4904,0.74385
b389_715,train,40000,40000,39956,0,44,512,565,-53,1104,2293,1848,445,4213,0.7500500550605667
b389_716,train,40000,40000,39996,0,4,479,638,-159,1133,3375,1878,1497,5305,0.6986448644864487
b389_717,train,40000,40000,40000,0,0,527,1756,-1229,2815,5392,3025,2367,8573,0.61605
b389_718,train,40000,40000,40000,0,0,697,1329,-632,2100,4189,2399,1790,6724,0.6432
b389_719,train,40000,40000,40000,0,0,656,1002,-346,1849,3439,1164,2275,4716,0.717975
b389_720,train,40000,40000,40000,0,0,2404,1636,768,4441,3154,1594,1560,5309,0.719325
b389_721,train,40000,40000,40000,0,0,499,576,-77,1085,3116,1754,1362,4981,0.72645
b389_722,train,40000,40000,40000,0,0,1267,1293,-26,4519,4498,3865,633,9350,0.673325
b389_723,final,40000,40000,40000,0,0,1504,1174,330,4374,2958,1517,1441,5156,0.7521
b389_724,final,40000,40000,40000,0,0,1122,1627,-505,4537,2438,1394,1044,5416,0.72465
b389_725,train,40000,40000,40000,0,0,4285,1223,3062,7267,5929,3195,2734,10685,0.642025
b389_726,train,40000,33296,33296,6704,0,2648,966,1682,6970,5857,1912,3945,9764,0.5969485824123018
b389_727,calibration,40000,4365,4365,35635,0,137,21,116,702,1140,115,1025,1652,0.6387170675830469
b390_710,train,40000,23724,23724,16276,0,1110,685,425,2011,2666,1519,1147,4486,0.6799022087337717
b390_711,train,40000,40000,39880,0,120,2630,1058,1572,5029,4852,3957,895,10095,0.5938565697091274
b390_712,train,40000,40000,39984,0,16,1964,1902,62,5485,4187,3723,464,9571,0.6418567426970788
b390_713,calibration,40000,40000,40000,0,0,576,1874,-1298,3028,2788,3485,-697,6645,0.69705
b390_714,final,40000,40000,40000,0,0,236,663,-427,919,2321,2072,249,4427,0.7145
b390_715,train,40000,40000,40000,0,0,1024,916,108,2338,2676,2218,458,5120,0.654825
b390_716,train,40000,40000,39656,0,344,608,1241,-633,2037,3288,2287,1001,5705,0.6848900544684284
b390_717,train,40000,40000,40000,0,0,957,1372,-415,2376,3960,2655,1305,6835,0.623825
b390_718,train,40000,40000,40000,0,0,1592,2122,-530,4020,2871,2482,389,5519,0.58555
b390_719,final,40000,40000,39840,0,160,1406,2414,-1008,4425,3618,2495,1123,6676,0.6477911646586345
b390_720,calibration,40000,40000,40000,0,0,822,1425,-603,2398,2578,2154,424,4895,0.713725
b390_721,train,40000,40000,39976,0,24,1622,1676,-54,4158,3672,2957,715,7331,0.6755053031819092
b390_722,calibration,40000,40000,40000,0,0,1306,927,379,2661,4586,2549,2037,7761,0.67275
b390_723,final,40000,40000,40000,0,0,2526,1141,1385,5486,5274,1749,3525,8274,0.636175
b390_724,calibration,40000,40000,39984,0,16,2973,2186,787,6310,4639,2711,1928,8450,0.638405362144858
b390_725,final,40000,40000,39956,0,44,2411,1785,626,6068,4370,3264,1106,8712,0.6674091500650716
b390_726,train,40000,30084,30084,9916,0,2887,356,2531,7931,5412,998,4414,10932,0.6122191197978992
b391_710,train,40000,2564,2564,37436,0,93,28,65,281,263,226,37,612,0.6661466458658346
b391_711,calibration,40000,37945,37945,2055,0,5312,1683,3629,9130,7456,4116,3340,13727,0.4932138621689287
b391_712,train,40000,40000,40000,0,0,2100,817,1283,5462,5292,3644,1648,11066,0.6479
b391_713,calibration,40000,40000,40000,0,0,589,470,119,1292,3137,3169,-32,6537,0.71055
b391_714,calibration,40000,40000,40000,0,0,292,1055,-763,1498,2456,2717,-261,5292,0.74875
b391_715,train,40000,40000,40000,0,0,882,964,-82,1869,3999,3224,775,7511,0.6044
b391_716,final,40000,40000,40000,0,0,928,1422,-494,2406,4076,2751,1325,6997,0.678775
b391_717,train,40000,40000,40000,0,0,1056,1309,-253,2460,3239,2282,957,5788,0.6052
b391_718,train,40000,40000,40000,0,0,1029,1619,-590,2782,3441,3660,-219,7261,0.6195
b391_719,train,40000,40000,40000,0,0,522,1742,-1220,3029,2928,2907,21,6251,0.693425
b391_720,train,40000,40000,40000,0,0,289,1467,-1178,1783,2989,3365,-376,6440,0.730725
b391_721,train,40000,40000,40000,0,0,1481,906,575,2651,4050,4272,-222,8798,0.676625
b391_722,train,40000,40000,40000,0,0,1239,1112,127,2948,5318,3031,2287,9240,0.67455
b391_723,train,40000,40000,40000,0,0,4908,2122,2786,9852,7861,2555,5306,12519,0.55655
b391_724,final,40000,40000,40000,0,0,5680,1953,3727,11284,7559,2613,4946,13453,0.618875
b391_725,train,40000,40000,40000,0,0,3358,2320,1038,8864,5939,3404,2535,12043,0.61135
b391_726,train,40000,26807,26783,13193,24,1350,2743,-1393,5010,2881,2326,555,6372,0.560579472053168
b392_711,calibration,40000,18710,18710,21290,0,3451,723,2728,6097,3528,1792,1736,6966,0.5196151790486371
b392_712,train,40000,40000,40000,0,0,2782,1317,1465,9598,5425,6018,-593,14684,0.57245
b392_713,train,40000,40000,40000,0,0,254,712,-458,999,4801,4241,560,9127,0.636575
b392_714,calibration,40000,40000,40000,0,0,550,1509,-959,2400,3644,2706,938,6613,0.7207
b392_715,train,40000,40000,40000,0,0,1448,2535,-1087,4099,3608,2401,1207,6116,0.6073
b392_716,train,40000,40000,40000,0,0,1371,2276,-905,4827,2687,3155,-468,6504,0.7034
b392_717,final,40000,40000,40000,0,0,1625,3034,-1409,4880,2616,2585,31,5378,0.648075
b392_718,train,40000,40000,39892,0,108,952,3142,-2190,4805,2592,2361,231,5370,0.6660733981750727
b392_719,train,40000,40000,40000,0,0,555,1452,-897,2111,2792,2692,100,5861,0.731625
b392_720,final,40000,40000,40000,0,0,611,483,128,1580,2893,3960,-1067,7342,0.72765
b392_721,train,40000,40000,40000,0,0,1620,951,669,2852,4564,4797,-233,10061,0.634425
b392_722,train,40000,40000,40000,0,0,2287,1810,477,4797,7377,4432,2945,13363,0.52445
b392_723,final,40000,40000,40000,0,0,3341,1333,2008,6783,6600,3147,3453,12136,0.560475
b392_724,calibration,40000,40000,40000,0,0,4958,2435,2523,10816,7351,3924,3427,14462,0.504875
b392_725,final,40000,38671,38671,1329,0,3761,1657,2104,7420,6140,3915,2225,12242,0.5916061131080138
b392_726,train,40000,10392,10392,29608,0,880,382,498,1343,1432,604,828,2173,0.6801385681293303
b393_711,calibration,40000,21780,21780,18220,0,2876,384,2492,4825,3843,1723,2120,6911,0.5778236914600551
b393_712,train,40000,40000,39964,0,36,2573,1658,915,5272,6313,4310,2003,11558,0.5799969972975678
b393_713,train,40000,40000,40000,0,0,1161,1997,-836,3932,5890,3941,1949,10626,0.6154
b393_714,train,40000,40000,39812,0,188,409,673,-264,2042,2117,3103,-986,5379,0.7647694162564052
b393_715,train,40000,40000,39944,0,56,838,898,-60,2874,4883,4253,630,10415,0.6672841978770279
b393_716,final,40000,40000,40000,0,0,1291,1507,-216,4553,3543,3783,-240,8258,0.66975
b393_717,train,40000,40000,40000,0,0,133,1267,-1134,1419,2123,2478,-355,4653,0.6896
b393_718,final,40000,40000,40000,0,0,2403,3647,-1244,7132,3659,3790,-131,8165,0.595325
b393_719,train,40000,40000,40000,0,0,1311,1973,-662,4245,3481,2542,939,6679,0.745625
b393_720,final,40000,40000,40000,0,0,290,335,-45,675,2859,2705,154,5679,0.7434
b393_721,train,40000,40000,40000,0,0,2082,1456,626,5157,4595,5299,-704,11560,0.604875
b393_722,calibration,40000,40000,40000,0,0,2416,1722,694,5094,5412,4251,1161,10885,0.56605
b393_723,train,40000,37165,37165,2835,0,3742,2484,1258,7876,5678,4344,1334,12118,0.5651284810978071
b393_724,calibration,40000,18480,18480,21520,0,2464,812,1652,6447,3461,1732,1729,7546,0.5372835497835498
b393_725,train,40000,4796,4796,35204,0,261,136,125,1275,654,433,221,1556,0.6128023352793995
b394_711,final,40000,12925,12925,27075,0,510,995,-485,2064,2452,1693,759,4738,0.4561702127659574
b394_712,calibration,40000,39935,39919,65,16,2554,1487,1067,5715,6100,3811,2289,11860,0.5649189608958141
b394_713,final,40000,39995,39599,5,396,1837,1822,15,5342,5402,4899,503,11420,0.5945857218616631
b394_714,train,40000,40000,39780,0,220,1350,1834,-484,4298,2771,2925,-154,6675,0.7571644042232277
b394_715,final,40000,40000,40000,0,0,1116,638,478,13141,7733,1956,5777,17000,0.5553
b394_716,train,40000,40000,40000,0,0,1209,1714,-505,4009,4174,3213,961,7919,0.634525
b394_717,calibration,40000,40000,40000,0,0,668,2724,-2056,3542,2666,3968,-1302,6921,0.612775
b394_718,train,40000,40000,40000,0,0,2828,2677,151,6974,3780,3756,24,8196,0.61705
b394_719,train,40000,40000,40000,0,0,1588,2196,-608,4767,3451,3822,-371,8053,0.70395
b394_720,calibration,40000,40000,40000,0,0,1030,1438,-408,3467,4742,3767,975,9436,0.6812
b394_721,train,40000,40000,39992,0,8,2597,1401,1196,6169,4886,5992,-1106,12618,0.5771904380876175
b394_722,calibration,40000,39964,39964,36,0,5142,1600,3542,8886,6833,3968,2865,13011,0.5398108297467721
b394_723,train,40000,5146,5146,34854,0,947,232,715,1342,801,479,322,1413,0.5880295375048581
b395_712,train,40000,3968,3968,36032,0,559,81,478,736,631,383,248,1134,0.6108870967741935
b395_713,calibration,40000,11207,11199,28793,8,340,713,-373,1114,1668,1172,496,3115,0.6009465130815251
b395_714,train,40000,37715,37715,2285,0,1816,1074,742,4056,4510,4469,41,9938,0.6071589553228158
b395_715,calibration,40000,40000,40000,0,0,2350,2791,-441,8021,5162,5674,-512,13629,0.527475
b395_716,calibration,40000,40000,40000,0,0,1293,2372,-1079,5813,4503,3552,951,9445,0.5807
b395_717,train,40000,40000,40000,0,0,1391,1743,-352,4835,3853,4215,-362,9160,0.62925
b395_718,train,40000,40000,40000,0,0,1646,790,856,3625,3327,4667,-1340,9012,0.6839
b395_719,final,40000,40000,40000,0,0,1212,2736,-1524,4503,3251,3485,-234,7364,0.6854
b395_720,final,40000,40000,40000,0,0,893,1195,-302,2849,3957,4387,-430,9129,0.6867
b395_721,train,40000,25167,25167,14833,0,1509,1180,329,4163,3926,3668,258,8998,0.5559264115707077
b395_722,train,40000,12190,12190,27810,0,1687,536,1151,3936,2608,1757,851,5664,0.4875307629204266
b395_723,train,40000,149,149,39851,0,25,8,17,33,25,11,14,36,0.6912751677852349
b396_714,train,40000,35379,35379,4621,0,1836,1397,439,5057,4277,3201,1076,9536,0.682834449814862
b396_715,final,40000,40000,40000,0,0,2417,2117,300,7548,5847,4850,997,14101,0.578225
b396_716,train,40000,40000,40000,0,0,1526,1751,-225,5052,4008,6067,-2059,12097,0.607125
b396_717,train,40000,40000,40000,0,0,2766,2785,-19,6394,4379,5182,-803,10399,0.61495
b396_718,train,40000,40000,40000,0,0,1945,2494,-549,4938,5519,5962,-443,12792,0.5068
b396_719,train,40000,40000,39976,0,24,1218,674,544,2661,4469,4677,-208,9992,0.6376325795477287
b396_720,final,40000,36255,36255,3745,0,2530,1744,786,4879,3989,3639,350,9052,0.625899875879189
b396_721,calibration,40000,36,36,39964,0,0,0,0,0,4,8,-4,15,0.5
b397_714,final,40000,25880,25820,14120,60,2435,1029,1406,7709,4033,1775,2258,9258,0.6185515104570101
b397_715,final,40000,40000,40000,0,0,5261,700,4561,11681,5345,2104,3241,12867,0.66525
b397_716,final,40000,40000,40000,0,0,3868,2200,1668,9495,6756,4293,2463,13295,0.559675
b397_717,calibration,40000,40000,40000,0,0,1535,2919,-1384,5435,4463,4831,-368,10433,0.619525
b397_718,train,40000,40000,40000,0,0,1512,2448,-936,5498,3946,5909,-1963,11783,0.5473
b397_719,train,40000,40000,40000,0,0,3635,1871,1764,8999,5952,5921,31,14747,0.5364
b397_720,train,40000,37213,37213,2787,0,2921,1888,1033,6550,5105,4828,277,12697,0.5821352753070164
b397_721,train,40000,6942,6942,33058,0,689,332,357,1588,1073,963,110,2635,0.503169115528666
b398_714,train,40000,11096,11096,28904,0,1612,243,1369,2778,1718,768,950,3178,0.6251802451333814
b398_715,train,40000,40000,40000,0,0,8287,1342,6945,13121,7754,3983,3771,16519,0.50735
b398_716,train,40000,40000,40000,0,0,3851,776,3075,8956,5216,2775,2441,11998,0.6453
b398_717,calibration,40000,40000,40000,0,0,3142,1537,1605,6188,7101,2787,4314,11150,0.52295
b398_718,train,40000,40000,40000,0,0,2898,2605,293,6336,4714,4267,447,10247,0.553475
b398_719,train,40000,36860,36860,3140,0,4184,2095,2089,9880,6215,3906,2309,13190,0.5392023874118286
b398_720,train,40000,938,938,39062,0,115,70,45,205,213,111,102,369,0.4104477611940298
b399_714,train,40000,123,123,39877,0,11,0,11,18,35,0,35,45,0.6829268292682927
b399_715,train,40000,30452,30452,9548,0,3136,663,2473,6689,4257,1372,2885,8108,0.684257191645869
b399_716,final,40000,39768,39768,232,0,2850,863,1987,6515,4990,2445,2545,9951,0.7074783745725206
b399_717,train,40000,39888,39888,112,0,2193,1165,1028,4232,5222,2865,2357,9323,0.6329973926995588
b399_718,train,40000,40000,40000,0,0,4213,1802,2411,7034,6678,3544,3134,12389,0.544825
b399_719,train,40000,33060,33060,6940,0,2476,1347,1129,5841,5488,3203,2285,10631,0.5501814882032667
b400_715,train,40000,986,986,39014,0,289,21,268,637,260,28,232,400,0.3671399594320487
b400_716,train,40000,719,719,39281,0,66,77,-11,217,76,71,5,255,0.6481223922114048
b400_717,calibration,40000,19867,19867,20133,0,2144,456,1688,3559,3059,2389,670,6350,0.5622388886092515
b400_718,train,40000,24167,24167,15833,0,1300,1233,67,3599,3440,2427,1013,6678,0.6334257458517814
b400_719,calibration,40000,15686,15686,24314,0,897,265,632,2037,2122,2355,-233,4912,0.5739512941476476
b400_720,train,40000,2054,2054,37946,0,188,0,188,602,538,420,118,1083,0.3149951314508276
b401_717,train,40000,123,123,39877,0,0,0,0,0,31,0,31,31,0.7479674796747967
```

## Uncertainty, sensitivities and suspicious transitions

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

## Technical handoff, reproducibility and readiness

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

## Exact source and output hashes

| stage | path | sha256 | run_id | status | files |
| --- | --- | --- | --- | --- | --- |
| integrity | data/interim/phase4/integrity_a705bc4327a47908/manifest.json | d729c74378e9c1fef1db37ad18d45805dd0b979f28f2fb0f896c44e88de91b25 | 5f18eb6541844676b22b1786a4a9c03d | PASSED | 0 |
| change | data/interim/phase4/change_35c398f9121d46fd/manifest.json | 0e74db624f34e98e8b1ab4d8f247954acad9fdccdaeacf3554d07c62c4cbe583 | d87097b5bb0d44d3b7260584fbfbbcae | PASSED | 26 |
| spatial | data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json | 74aa60879dbab18168a577314711fccf599e99adb76f1f0194c73373a9e99b21 | 5b6a5757ac744654a784ffee6a6c1460 | PASSED | 7 |
| robustness | data/interim/phase4/robustness_e81192ed638fff75/manifest.json | cf2253ec9126dda3478f3cd4388e0099ec6adf21b47b9c4e77b808739c4f4d71 | fc610cc4850146a683aec729ba61270d | PASSED | 8 |
| variants | data/interim/phase4/variants_3b749eb8ea9083c0/manifest.json | c4af8795d0434b8019840f93ce78d8d9a75794ec419d577aeaee79057c750eb4 | 12f5301d314744f39a00b7cab3d9d1ed | PASSED | 71 |
| historical | data/interim/phase4/historical_00d6be8ac3148fd2/manifest.json | 4c7597feddf5b1258b9d1d54d42dff2f70f50a725ae19120f699f3d8232622a7 | e217ea579c4149c8af3d06d43759ef21 | PASSED | 25 |
| verification | data/interim/phase4/verification_2ccc7458de815c62/manifest.json | c96c45aff4afcecba2c5e6ccda4af491dc3cdf98b62ac3f902c7e2d34b4971e9 | 55594befc9df4e21ac99a3c8e82f54ce | PASSED | 1 |
| figures | data/interim/phase4/figures_d949463f0bd8c9b7/manifest.json | 0b7310447c683f75745578ad4978c180a78163e37d996296db916be235e39369 | 6294a2f129a74ee299eebf31574390db | PASSED | 13 |

#### All registered input, output and implementation file hashes

```csv
bytes,path,sha256
1235,configs/phase3_auto_proxy_v1.json,83db1c15d07088ad92a4fc21cf99322c99715b5d422c402a2df451470162c0eb
678,configs/phase4_proxy_change_v1.json,7ee8dfb2bba43b827570dd6c566afeb65945bb29e69b8d516e770e16d74b61ef
213203,data/boundaries/bbmp_2012.geojson,424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349
94013,data/interim/phase1/sources.json,16e839d9ee8364e2d323651e82ca68eb6b44d2aff184e2297bb1525d254f04cc
465085,data/interim/phase2/92cb8c621d93167e3e34/split_blocks.geojson,803f0472f50450bda5b23eff23c09d8d757ce51bc23017865c83fdf30044451d
14826,data/interim/phase3/audit_6c29b45401ed92e9/manifest.json,db1a06398231b943eda2558ad1e5b7f2a0f29cce80e4d9102f28009b0498fbff
41730,data/interim/phase3/audit_6c29b45401ed92e9/quarantine.csv,152178ef1f8cfdc794d495c8a3874c1874eeffddbb4e1b855e8cb1b544d63921
7982,data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json,189f88f15b7da88e849a5b4d13816eeacbfa4cc1093af2d64410b3ec2d481265
64043,data/interim/phase3/evaluate_final_81ce502b28159edf/worldcover_context.csv,6ea0f916c5e8d66175866c9269ab4a73983b413477ea83b81fb1df3f7cffbdb8
26144,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/city_manifest.json,87b665f42de01d628a7b4d0637b3bdd23f37a4945c486848ac162b71e4dfb48c
3489,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1420000_m5000_class.tif,70bdf68d750f9c8695c95475b8cbbd697147c4b52652692601911934cab06915
24365,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1420000_m5000_confidence.tif,289ec6a8ea46e3b56249e47311be4369be057425162ea8e9ee33d5cc284864e9
11359,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1425000_m5000_class.tif,45d1d23f52d6f5338518d1e928dd9b5fce47232c5acbf14436027402fe9b2663
347347,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1425000_m5000_confidence.tif,843fcaec362f72b90ce44e56391a2b33697f21a86d4c23f62d7cdf00f50cfc82
8449,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1430000_m5000_class.tif,4239406bb3948e3120e95b55bd7672b7fe064f56db7ee99331415914689f68fb
246303,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1430000_m5000_confidence.tif,a9481d976e2c1b80db949c27f2306d46466f6eab86844d24ac3a1e735a2fc658
9119,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1435000_m5000_class.tif,f050c4dc5adb871ad3e2a86105227e4ac3dc277624e107fdc86b7865409990d6
324735,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1435000_m5000_confidence.tif,040de1cb6c63912191083d90624569da0bb3e6944f6d7fadcdb3a2d2b8f32962
7455,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1440000_m5000_class.tif,058bfd6198ed525cc6cd897c39511b380c1b636ccdd17917f1a68f3996152970
174285,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e765000_n1440000_m5000_confidence.tif,72a745ddb9d492713c833ade67976e654bf89a5e4737da20ed789ce69415f980
6033,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1420000_m5000_class.tif,e104d03c33701ada1e27b3c50b4f30ee6828c620b2c6091403bd28c121bae923
123661,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1420000_m5000_confidence.tif,b839a8c3f1e44870432fb10636d261a5928db5a50a95b84340bcf88aca2f7d0b
16205,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1425000_m5000_class.tif,a3d56986e779a3803c6b7dafcd5fff9d39bccb25ea988fcd67e9500c09ae6dab
836733,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1425000_m5000_confidence.tif,7c892f2c22c59fde5d9c2ba819e8a9804807515b2e4bbf038c71a9a14ef8e38a
13215,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1430000_m5000_class.tif,4ed260204a80567be85a3a05aacd1ed488c34cf345e19b23dc0f04863e42503f
821715,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1430000_m5000_confidence.tif,02725a92d06280579265f19e86a5355267a63ada273ffaa15b808b1c75a0b70b
8231,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1435000_m5000_class.tif,3cdb1980b3ae90c9eccc6474d88dac20e40c48e00d1e2d81736cc7997068aad9
816251,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1435000_m5000_confidence.tif,4740da30c017166aa338f589e6f294dfa239c2e3ff6938fdd17278fdf2bc5115
12629,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1440000_m5000_class.tif,59070887c40bf8b97c58c94aa0bfb109882ca9a071a949f7baa64dc15c5fd570
813423,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1440000_m5000_confidence.tif,0a11e1c3d9d48e6b44066196f8b068e4e322fb4941c7d2245dec91a4bd8787f4
10583,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1445000_m5000_class.tif,8fe62f71c58accfa7b9d6688d62cb87970fdf3e067e836e069c607cfc09a307a
385021,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e770000_n1445000_m5000_confidence.tif,48eb8c12f163eac3b8b4c76d436222d979727a07ad9bbf11863fc1f2ee1c6f82
12519,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1420000_m5000_class.tif,ff7daf0ef321fc9ed896bfbfcfcc1429179b4bb8c758a1e0bab57336a4613d8b
540603,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1420000_m5000_confidence.tif,1dcd385092ce58edf08befe3a501d6c42c3e28f09a75364762cf81e6d5a93f00
11501,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1425000_m5000_class.tif,2d1e4bfe38faee2d447dc6245bc2cbff1e46667755fbde4257a9a7736b02188f
815041,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1425000_m5000_confidence.tif,ce8fdd2b6e41f76ad52bd24af281d99c07eccc0f84509392dc96348ffef84d5e
7669,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1430000_m5000_class.tif,babaaa3ea95f98525b2a0942ee852683efd4f4ee97737f49bec655081de8e567
819859,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1430000_m5000_confidence.tif,9cb9a54964fde8296b898305e823b482d32fc36cfafc87568dd897a0d8d1fec5
8029,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1435000_m5000_class.tif,8f6e621f9d889fd5d00bfa2bdcaef58b80b3fb5f68e971d86fd505bdf4bb1572
819229,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1435000_m5000_confidence.tif,d53e02082b687174670c147771c4fa955fad4503578dc5a4a494c217ad5188c6
15599,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1440000_m5000_class.tif,e3bc2341442fcccbd425efcd2bb31ebc4f4d54469f8e3139009f00e8e0bd2d68
830055,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1440000_m5000_confidence.tif,d4073536dcf25bcff89d92ef53ab918d94765bcd84298e11c1a3c145dd44158c
16571,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1445000_m5000_class.tif,e3fe7b5e2c16f3303e00db4b3665231d09e76155aa4d23ea318850748453f243
790323,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1445000_m5000_confidence.tif,011436db9d1de14ae29cf3f92fa9481a644d8ee22b0bb5029e1460505b73a3cf
10251,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1450000_m5000_class.tif,a7abcab41d1fb4edbc60bda18241baecc95bb17309fc9026c13a981c148f07b8
324955,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e775000_n1450000_m5000_confidence.tif,4690dc94d67107ea914cff1e5255209354582cdd0b5d247db68a87c0ee75eaf9
13783,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1420000_m5000_class.tif,ad955738531e587181723ec0996edbbc0c0d8fb6041a43ab8c94eb9128156999
556791,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1420000_m5000_confidence.tif,e5866dde6ede78b794dd4b009b5266e54668823aadd4ace1cf51b97fe44aba5a
8751,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1425000_m5000_class.tif,871db3ad55006b7401afbfb11596ff3780771e3cc72c76c95c70367ee3739a94
788751,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1425000_m5000_confidence.tif,4d9e4f419266c9b05d4159c5a0fd45d9ab6209791909e4aa26256048a6cde3b8
12919,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1430000_m5000_class.tif,9a7167fdac429faf2f4cc7a88289dc684b9a71203f06cdca899fb006fd115adf
835999,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1430000_m5000_confidence.tif,ab8cbe68019a31446ad4a4fd6f2216e4220a57c12347b88995a20a7643f219d4
16457,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1435000_m5000_class.tif,19cef1c9e6e191b462b600eba23f3b3182629b7f5be394d7db5c5f618f847183
841365,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1435000_m5000_confidence.tif,6766f22c51291d2a9464371f7bd7f9d2da9168357340468a919aa52d287304ab
11337,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1440000_m5000_class.tif,7ac0c4ef7335abe40ab69bcbfaebcdd316ae7e26c08975cb8545221459e52d18
804057,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1440000_m5000_confidence.tif,ce70a0542eb2547524f5300203b135e5fcc797aa804e287663e3b9f04eb56e07
19873,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1445000_m5000_class.tif,2f21a263c4e9029718054c1b7691b7b214238ead3bacd45ce6f6c7f402a03454
840321,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1445000_m5000_confidence.tif,44d07c72a562ae0590f576559f3995bb412ed1fc11b4ea0bc5601c2e0a92c1af
15739,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1450000_m5000_class.tif,dd37dc408d7033ad7a0a617b2cf7bcb59f5edc5e7f21abe6746a27f4cf4f5193
556841,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e780000_n1450000_m5000_confidence.tif,65daa9b6d74b0ab0cba23c8c38876ddbe6b4d03bb5845b24b3bba5eaf838e046
9245,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1420000_m5000_class.tif,649f5b7c1fee476f0632c988cdb3a9f50e4131e0f0dc9f151d368be5d2a3b161
324339,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1420000_m5000_confidence.tif,1c7a9a525462c019180adfb923d20aad067560d4a6904838a6ea668777a99134
13497,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1425000_m5000_class.tif,7392db21c7f06eab9f3c4b8eeea6f0678c395bbd8f5da5d0e536bf46a64b03d6
813705,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1425000_m5000_confidence.tif,c727a976fbdc40a3efa06c172298fb0ff2062b5755b8585aca72496482f56c15
15189,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1430000_m5000_class.tif,aacdf981c919f58c7048589f060459049735fde02b6e633d3f2545b62e1b75b2
830015,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1430000_m5000_confidence.tif,124d4ca8368bbab6cba3b6d573f66db53ade08ee9ad8c94ad5dd9004ec9c8caa
15891,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1435000_m5000_class.tif,1483aa64059ce5a6d2dd05cbc8ccad1c7fb2d82c27970e6eb9980c6bc3726c42
834017,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1435000_m5000_confidence.tif,281aaf8c38b8547e8a52bcaa00be39b4bf5151cfefbb4a3abaaf04946f645c9b
12113,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1440000_m5000_class.tif,5b20b352bff3f396e1bb4e60de1da706d2313ab2fda8d697e95dbc05fc701df8
797521,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1440000_m5000_confidence.tif,f3596c764ba53cabd372dd86c2429c3714e20eee866c44ff14ddca5804007a2f
15661,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1445000_m5000_class.tif,36e1d8fa39c3a19ae26f54bdc01f3071129b7db270f7e4a879a6e1d8ceb8278d
523157,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1445000_m5000_confidence.tif,916cc0800e09962ee719e9ddf330e862db717f8deb864e4e2b64327dc1515475
5553,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1450000_m5000_class.tif,a48bea86a5a471eb29b1fbd474afb02ff76052917e09f5a1237782316c2ba658
97359,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e785000_n1450000_m5000_confidence.tif,061e2e4d1645037ba5527b474732d15dea1c6f1796094365908961a5afe18e9c
3411,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1420000_m5000_class.tif,dd70e8eda4574d67f29a2727e1485a5e3b1415d7bec2a6bfed6a9d9462884b62
17521,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1420000_m5000_confidence.tif,07acc0bd03f59e9595828da588cb25d21ca809874bd1ad5b7418a15f3e73c407
9619,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1425000_m5000_class.tif,647792cf3679069caffad79fd5f0beeda60b3cdb9937aa1a10d741dde212ff49
339691,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1425000_m5000_confidence.tif,5c00cb9903e488b88629bd9a211793d645e2ace9a5d7969ffe5e06ad66ec7404
16349,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1430000_m5000_class.tif,2fa11f2ea501045d0ac803c3ae3488e65c988f8fea449f0146f375076543a4fb
836413,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1430000_m5000_confidence.tif,8c5917d69208f8ac6977a35c1bf88ba323d8cdf68c40cc547298e54b00d53f08
12837,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1435000_m5000_class.tif,009eef088895c9b0a1a545e10da0919a5fe3230a90784d58d16f13d7b66370af
826655,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1435000_m5000_confidence.tif,79b7c457ba86a0bc6cdb17c347d555826f3891c24efedcf46cd8ad6d58686da0
10343,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1440000_m5000_class.tif,98e4d2981d21284d324139be952474d4fb64123cd6ce7d42e7c4d032d3b23c79
444913,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1440000_m5000_confidence.tif,aec2321de5d85c92675bde1e339ecf32492256352ad0e01ad90d4be8fc3213c1
3449,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1445000_m5000_class.tif,819c9feebc3b1e3629591512a61b645a0627c93c1114657582dea801caa2c010
25739,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e790000_n1445000_m5000_confidence.tif,3b08eac4be063e63d7e0816d9574b13be17eadcd67b62d9f4ae2793d6a590328
4873,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1425000_m5000_class.tif,454dad9ddefd6911be0285792eb58dfca7a1509e94b5c71a869a6a07a1b348c0
90255,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1425000_m5000_confidence.tif,12396a36e19364fb30d901090d4245a701cc4a35b688254d1002f3b75743c741
17413,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1430000_m5000_class.tif,dcb3d0d9416da03fe473d136095ac13e8a58b44413e8c3ad0a16e13d379a5da0
807023,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1430000_m5000_confidence.tif,5ce9b845e2196d20c1c6746a4dbaeca1d33c6956c2b64516a7e57ac00a88120a
18227,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1435000_m5000_class.tif,b68f3673fd171bc57bd5e9ba2a04fe2d24005cb05a10e1034d130d18bfb2057b
812847,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1435000_m5000_confidence.tif,40714a550bfc0f2369744fbb78f6b88613ac26bbd0e23a56090f8beee42e043d
5263,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1440000_m5000_class.tif,e394927bbf3bf1c6cb798fc3e30cdbc0f66143b56226ad77cd5af898e8612d4b
88269,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e795000_n1440000_m5000_confidence.tif,87d1a2d4fd6fa70a6dcf2be3b08a7aaa25451b7333faccb7f11bd4f4e01f3fe0
4123,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1430000_m5000_class.tif,e66d8b1b299fe36f5b257d7db614621f40b1a87f1c3e593ce1a1fac3d3c5f8f0
31569,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1430000_m5000_confidence.tif,d7f1c307ad8404e91585de0f95fe1b4517fa5a0678709fe2c8e8569f6bac99fc
7517,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1435000_m5000_class.tif,ab706a89119f0b5cd459c87c0399aea40c4d5fa84fe9593705eeb402b9500a78
205187,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1435000_m5000_confidence.tif,0919ac11df890b6296c1211c082a8dfa80bce9e11f1d178ea69dd79a539035e6
3157,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1440000_m5000_class.tif,6f6f10a8c05b3044e4cbdc0b5fa080e8c4d3a5e67f5369e1b5c513708e77efdc
16013,data/interim/phase3/maps_7b9e16d6c2916129/2019_alphaearth/e800000_n1440000_m5000_confidence.tif,d4e2239505a2e42deea2b35bf318329613b4468e69cd462fd480ccd218644d4a
25968,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/city_manifest.json,94312a57dd9bffbab8daf828f4bde87a38dddee47cfd802f9318abcce9080ac5
3925,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1420000_m5000_class.tif,fc49f5c57bec37b9435c9dd8919fe04d398a56ac103298e1074d83400c54ca09
23851,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1420000_m5000_confidence.tif,854aeed08172cba6b14fcc2c31759db578fc969df7fba780721315785068f3e3
17663,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1425000_m5000_class.tif,dfb20db36b4234c7d3997674106392d0c26c38dcec107407bee87fc3668d1f7a
341269,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1425000_m5000_confidence.tif,f6bc236b82fbdac08f7f68445645dc634103a2fd0b611f1c508dfa63fb8175bf
14713,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1430000_m5000_class.tif,712ea200da1aefbb28a2a9afaf3bfe7efa830d04b48181926b896f798d544a82
248123,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1430000_m5000_confidence.tif,133249cffe4cf91ff5ff026f4e112cbbfc2010b73d5ccdd6c72569364996c8a1
18551,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1435000_m5000_class.tif,763543509a25f2c9e94eb7e7be0d1a275223b799e2a20b517307cabcdd21434a
328719,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1435000_m5000_confidence.tif,46fec300f48506d720d8c4239c775fd788aa1fba2eb7d7c9f40552db0815abbd
11399,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1440000_m5000_class.tif,9aef028833ece81e6eb3881e6b1751de2d9cf91a710b1c21eb8f28748fa4abc7
173835,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e765000_n1440000_m5000_confidence.tif,d4ad1999ad8f93c402497cb19c76486a7b1ce7ed2e9bb16aef1f437e73ff82c1
8395,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1420000_m5000_class.tif,bf611bbbef04a80995699bc0efd08bcd6b4cdfd97f6d4c6b7fcdb1dc0953877a
122263,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1420000_m5000_confidence.tif,b11168632f239973a55e1443fd07deafca37b133622f52b02307b5a6344617ec
31889,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1425000_m5000_class.tif,fc8d102ad75303f9e61494af71528a3a5a396be84fb745f1dea3103c163fc2bc
818673,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1425000_m5000_confidence.tif,93b3e3ab4e87f4a0cf2d6dc647663b26530ad3028c28100d2389462d8d94a035
32167,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1430000_m5000_class.tif,a17558dd5cf49e5ade99ca640f9957c83061a683bcc48f5a9cb0b0d2fca1c29c
830015,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1430000_m5000_confidence.tif,b492b687156d4b0156bdac4f05725ef1c51746ae9634f50e572a71875eccebf6
30361,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1435000_m5000_class.tif,d58b8955872f205eec15340e91f8c0556b95d563f014ee2d1ae4bd38b8b5a5f8
840151,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1435000_m5000_confidence.tif,5622f35d0525e8c5f26faa2e749f3e3ceaeeec6dc78f243f200727d0d782c540
36377,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1440000_m5000_class.tif,44dacf4ff9536d8d043f3d790c62bec3fb5c9260f866d32ba0e38e8ec65e5691
830477,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1440000_m5000_confidence.tif,7b3fbbf692bd6076097e7cde7be7207ef96ffa96a67cb11dea57e594788433ca
18937,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1445000_m5000_class.tif,f4237b85e0c5a8afcbf20767582fcb1eb807439dcd44b9150f5726428ef5f86a
391381,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e770000_n1445000_m5000_confidence.tif,6f7821e2009aa4b6e3a21f2f0388e56ce14f57fc27a125d99495aa19fe0d5b9c
25951,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1420000_m5000_class.tif,5accba45c443b69032ad23feb2424d12db3709a1fd338f71bbfefbb0c56e52ac
540673,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1420000_m5000_confidence.tif,9158a9e653ff529e02d602af5f10177e4bef9fc9d965b34d7ca7ff517945b818
33915,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1425000_m5000_class.tif,766bf0fb3a74e0cbc97fb61b39d9102d5008c6efc558d13ef2356350e18a9f6c
838905,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1425000_m5000_confidence.tif,d6d4e8b55ef6ca2e0d12b2c5d759cadf729fce7ff32874a38774535be1b00adf
32713,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1430000_m5000_class.tif,abe6de170ea7af9c4bdb848849cbbab43b66772cbdaa8832e82c2141297006f9
836095,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1430000_m5000_confidence.tif,2ff16f9540f0ec1427abe9ca77c1bf2bd691947f33d4f4cc59555083ba81bdb7
34053,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1435000_m5000_class.tif,0d0be3b2f8b74099095a0f9b65a19916444645298f55db3462a6e416f41747b9
839311,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1435000_m5000_confidence.tif,802a2f9f7ad20cd1c493264a111d99973cd8dbbf96397af70b33af0b8678c06e
32677,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1440000_m5000_class.tif,fa838287298a03472697b14be5f407ecfc0c4b7ec15802286f7a7619ef1f6e71
831329,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1440000_m5000_confidence.tif,16b1dcd68ac9f0a1b970f09ae9d130eb13e655b5bb64769459287b44528e4c6c
31467,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1445000_m5000_class.tif,5db44ddabc6e5b1287918b902e4f75b6737a6a2572798fda6a19f57e79c84f97
807643,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1445000_m5000_confidence.tif,5a36c0a026f9711816749b5518f522fbfd7c2b874e0419fdd01dfa2d6d0b13c6
16491,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1450000_m5000_class.tif,94ca28e9aa9a29dafbebf305e019cec7b0b090885e53e9c56e7f0d1fcb8794dd
323227,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e775000_n1450000_m5000_confidence.tif,775a606165b2f14fe722f3a2023761f62b08e4058f9d69378e76593b0907c67c
27021,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1420000_m5000_class.tif,96194b2f73455234c37804f02b9137701beb2b4e9544e91fb58de79168eb43c9
559559,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1420000_m5000_confidence.tif,05c4fddc9f80abf834259b6ef2f67cd62576d05dec55911d92fe47b3569645e7
34031,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1425000_m5000_class.tif,65a9bd63bc7273d5d5c8b86c7e1d062854723bed859a0469bac0dd800289e61f
821099,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1425000_m5000_confidence.tif,bf78dd882a8b5fcd7dfb5d0291e2a95139ca5abd0e25c8e10f1d20f180eab38e
36371,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1430000_m5000_class.tif,12c62634cf2d930feeb249e2e43b1449c0d6dabd3d90c7487d23a553c8472032
829031,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1430000_m5000_confidence.tif,0b5a7f9801178943baa2d4c381ec992715ae14380955004bb5212b4345a2b5fe
36369,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1435000_m5000_class.tif,fdd4fd94811b331bb5a687654db6794d3b40d1177c01a21120580a97aacbf9a6
817133,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1435000_m5000_confidence.tif,713701762396006caa2825093497191d08d63e4ad83f1f68b0a71051c088ce72
34513,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1440000_m5000_class.tif,9cf70d5b55256255a027e2d6c3e920795f715d7954497b466f52839dbdb98784
829213,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1440000_m5000_confidence.tif,778d872d53e7ac1031004fb041327d2ca487854e4aab68df5efc0b8e22e67efa
38229,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1445000_m5000_class.tif,fc6faa9e0bc3a6ad031e8970a91a7550b0a01cd3797f6c4fef8db177f2cbae18
826875,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1445000_m5000_confidence.tif,5f0f7c1ff7e0192dc727e68f4d7567ebcf3ca2626946ca66b2aa49054996ed2c
24903,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1450000_m5000_class.tif,c6c185f245d30c037f3a408eee60b302376dd53e7e567102f06b2cd6dd0afca1
541245,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e780000_n1450000_m5000_confidence.tif,042d20a002ff90a7bcf1a0b82fd2cddea5c3c2ae74ce5750d962f7677451f59c
17641,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1420000_m5000_class.tif,a289ddaf8bfad62713cb2f43c3ce35c1da3934929dcffe6a10e9a1ba32697c84
326835,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1420000_m5000_confidence.tif,d05178f173aa42ac630d63b9a46c6fd407cf0fad05bf03e1513d4a17ccf3ee8f
36435,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1425000_m5000_class.tif,abd3ad640d6c0a8910c454b1053a604628829bcc8f808d435297eb31b6e4e799
836787,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1425000_m5000_confidence.tif,2353e396b45930ba28d3efba5d0c65b1777662eb204ed2fa806c9a84f8edf886
31975,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1430000_m5000_class.tif,13cea95656870df53913f591a7a223d8d89a2147b38b54379bd89ec1150bc9e2
799845,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1430000_m5000_confidence.tif,f44cd55bd445b5a60a6f089958e8f6c70daf9c20743d88e5c4128e01b8aea854
33585,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1435000_m5000_class.tif,c97a07c58f260ee513db064d82900344d1e5d64c5737ba3eb48bd6cccac7ad16
828927,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1435000_m5000_confidence.tif,8f41612d01f00ad9d11fce58ce9703371ca0c81c0af546f81f874274161d93f8
35979,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1440000_m5000_class.tif,fd62917116af3a15c6948bf2358bfd37e16a58c05975c23a1dc3e7aa0dfd7585
833115,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1440000_m5000_confidence.tif,691b605b168ba836c4818345986e6b8b785cfc8ca01a77014a6ffd06f08465d7
27843,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1445000_m5000_class.tif,c49452e558985866607008c28c2bd35a0a5fd695c83bb1e4cfe332cc39464902
524201,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1445000_m5000_confidence.tif,24633547e45787facce5617ccf4aa3171e1800ffa82eab57919c5bb7c4047dff
7449,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1450000_m5000_class.tif,dc4558c12ddd3cd33176c624ae971d7853d13d1abe1a61af0a26d381b62da515
96823,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e785000_n1450000_m5000_confidence.tif,7c20fe19f52cdc69b9304bc7c62b6b4bee47017d2ca611f9e34fb6e055b58fec
3679,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1420000_m5000_class.tif,1b17b71aff8dce7c495787b0d0a39ccc7db564c564fbc4787dcbbfc41b559fa4
17393,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1420000_m5000_confidence.tif,3d83fe0fbb227fd4e8e718fab5d17bae3d65b16a53bb1bf441edfecf8436354e
18137,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1425000_m5000_class.tif,771863e99d0d3391510b7bcf5b5811d92e4b839b744d499b53f6ba85c7b12209
343003,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1425000_m5000_confidence.tif,bafdce08801070dbfdce4d7e324b16706132a05f8851ff2291020ac79a46ea11
36467,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1430000_m5000_class.tif,93035495071cd54b82d99059f613cd5334c4b9b539a09c7aa32879ac770c33bf
830313,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1430000_m5000_confidence.tif,f0a28ed17efb94363e64b8e8f8f51cd24005ec05098638ff7c5c6f4f9a4a97a3
35767,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1435000_m5000_class.tif,aa382a6a0326eb2be144516960169c7c53eb57ea634b86ddbd6848ea10d1f085
844131,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1435000_m5000_confidence.tif,a5455b82e94ad58293a95795e2ac7f120ff8e0fe8c3396d7dee71b3e083aa637
22207,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1440000_m5000_class.tif,949a31b61d7e8a5f55790eed53d9a6506466297f00d5750492cf06ac1f5c792c
454217,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1440000_m5000_confidence.tif,40c9b359a3a7cf44deb415d78bebbfdcb0f9d9bc9fe5f30cc79bde5a860a44cd
3917,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1445000_m5000_class.tif,181cc1bf5e75d38066b668d217a1a0dcbc5d55d59d9e084a1899a283b0ab5fce
25775,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e790000_n1445000_m5000_confidence.tif,fa1368a0a5c29ade08f4a73229024ffc9e9af243ae64df0e2f762bb71401b833
6239,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1425000_m5000_class.tif,fb0c88f6b680e51fc761b236d67c3e636a4e9958fb363ff9df6d1be63a2ad84b
90055,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1425000_m5000_confidence.tif,d27bc4786422fba03dc5f99b0fae36b0efe58ad43536b173e87481bfb243a24a
31455,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1430000_m5000_class.tif,f7122de62f198ece626d2e6af3f5b0efafccad2778eb200de8ea267c86b4c769
777751,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1430000_m5000_confidence.tif,0b06aada3b7426a217f9a5c13314316e073266660a98c30f7bf2bb5123fa0dec
37875,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1435000_m5000_class.tif,665eba3d0c756412df26da8e4bbcdfa7d31587965f704d37659ee7ae32d8297a
813057,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1435000_m5000_confidence.tif,b51fc2c2ad4bbdc02f2a47a3c10875e1b8bf921a13d706e922c4d9261e1d4678
7147,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1440000_m5000_class.tif,46f75f6b13bff778671dea313bb7ded28d5d52c7de9b47d7054664241ee735d2
80797,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e795000_n1440000_m5000_confidence.tif,c0e2ac2da398e42e371c4682fde844aec931c915e84115f6e5f33f1e074c9c26
4669,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1430000_m5000_class.tif,727c237706d89796b27641db73a361bc951d5c8fbdcfb56b4f98eac86200ddee
31591,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1430000_m5000_confidence.tif,fbe120910a38c4a7c912020ba8e2c3245705b61657039e4dde04f674768ec17f
12023,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1435000_m5000_class.tif,a501bacbeff569f55a61695cc6e34d250f63fbd2c02f72f8937c31378665249f
205155,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1435000_m5000_confidence.tif,0fe9c3cf36fa2bc3ed1781cde006a65112362ab04ae9adb6e5154ca307aa9510
3425,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1440000_m5000_class.tif,5cc0c8786f36a1d088bf8c78134ad63e8638aa24690cb15c28b93466dd558a63
16019,data/interim/phase3/maps_7b9e16d6c2916129/2019_sentinel/e800000_n1440000_m5000_confidence.tif,7648c1ff08efef77c5111943a50c48b465935e7d5087aa6c8ea53e912664fa04
26145,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/city_manifest.json,5a12ec86a951d47a36667c935f4f506434197e871483ee866bdaad2ebf6dc0ca
3573,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1420000_m5000_class.tif,85cb925d5896d959cf65f6f98e34cef774782e4b626a229ebf301a3330265334
24375,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1420000_m5000_confidence.tif,a50349bcf8fd98d2a5947e8b00cc8bc2f110ebbb4f2ee563f05eca1283780be5
11413,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1425000_m5000_class.tif,885ef5091a941e9a0d39ca2437c510884dc2d7128bdec88c4e1c68242b612914
345145,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1425000_m5000_confidence.tif,f5a65b0b05a234d1afcfd184ffa9cf5b699ff6830cb00f73782c7778839e850c
7665,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1430000_m5000_class.tif,243848ae8ea24194699c0c4f64a128fbba75d4c85da6e0ddb0b2431220b55b66
244065,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1430000_m5000_confidence.tif,a81d436ccc004c081831b93eedcb5b8548e142b3fd834979953c4e964106ffd3
8333,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1435000_m5000_class.tif,ae5f9a7baf8e32844965f806f8e013490611b89cb4affb8d01080d8936bbcd54
317615,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1435000_m5000_confidence.tif,a1bfc2f9b75597d959eb23566f63d661b823cdec13e96a1c2b0adff7e2bb9a65
6669,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1440000_m5000_class.tif,2759065abf9159a00df731897c268a966490553fc1a8a0f7a82ca7fab54d57af
171803,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e765000_n1440000_m5000_confidence.tif,572a4c0b6bd66e866ebda60258c87f49cf05a468f5ade5e4e29a61a599ac304f
6239,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1420000_m5000_class.tif,4cf61a5357462b8a06343d3cb009c2df765beacc44778d72e969f5383885ad7a
123481,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1420000_m5000_confidence.tif,b74f1d8e41b0d5c1e8c0157b9e71cb2e2241c2098afdd5a141b35c41fc1f279c
15683,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1425000_m5000_class.tif,e5dd9b5c0e20873ec54471ba8ea483c7d282828e550d46dbd7a95e0f8a5a3f79
835459,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1425000_m5000_confidence.tif,49f29fe621ee521518f0ecc9cc081027735994f207871306cdd6b5cf60d4f3b4
13273,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1430000_m5000_class.tif,4a07e6f19a16792bc8f2acc02c40193f594634fb2bd03ddf05deea23110800c5
806675,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1430000_m5000_confidence.tif,6fa1ec5863163bcd84585dd1298baa6dea9c04e07c47389b9363a3034aa5e014
9265,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1435000_m5000_class.tif,cd7e77978de6b27ef2c7240a66670f2852f9043ff3ee4eaed50c27b6ec051296
793177,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1435000_m5000_confidence.tif,21ae3416ce1cb6fa3cf70f296340323272ca46ed5a2dec7028280d92144fcf5c
15025,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1440000_m5000_class.tif,7fa6f11c494090e5e1c501ebff1f909070e32ed9297d284f5dba9529372578b1
802303,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1440000_m5000_confidence.tif,43210a9e6083f3b038d442f8c2ffafb6c53d9d1c696d4d654c1e14b71bd9e5b9
10699,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1445000_m5000_class.tif,b7a0a2336a3ed819e96ba7fff3289a736b09eb16d25c54e718e489c5e82fa5f0
381947,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e770000_n1445000_m5000_confidence.tif,8dee107002787a9d709f280858f3f05f887eae69b55f0e3f3126de22305538f0
13143,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1420000_m5000_class.tif,72e057e39846823bcc547fe987d68af5ec9ed318e6513ddfe73624378a7ca9a8
537877,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1420000_m5000_confidence.tif,4df098b6cc44ba0b430aee5c679e14c36035204235e7aa174b2effbe15531c27
11039,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1425000_m5000_class.tif,6af1a4817d7d8356bae8db537f5c1492bcdd898c8ac967cccdb5bd29afda0530
801645,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1425000_m5000_confidence.tif,f0f2e96ea44a589cf7eb14b0c716174a5edee3e7f1b2b3334baa4fa3e9b1d15d
8961,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1430000_m5000_class.tif,b85200f242f1e3e7e658c5447cef5807cfa351e2eee48388313e6bbec05e9b27
793503,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1430000_m5000_confidence.tif,e94e9e27a046c5917cf73c4ac55b888c52b5a6a265d4f1c1d4231b28664b50cf
9869,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1435000_m5000_class.tif,30c50146ec0d459509f9e2d5d3c10a573b6b3d4f82f6310820fbe30bc0c6a090
798605,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1435000_m5000_confidence.tif,64dcfd490009d8dad02c6ba41dba7a0c70fed3390a7b6b9848d2fbf486dc28f7
16897,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1440000_m5000_class.tif,cde3565424cac4f7305089e3dcfa6cadd862a0bccdeeae0f266dc285c17b037b
817849,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1440000_m5000_confidence.tif,295f5baf25eb7fb14e145120671d6ff80b0940571f8d6e6a36df3468e0a4f8fe
16375,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1445000_m5000_class.tif,1a44b40af98ab3e590b1d07d167b782aab73e35e78ee77edd872dc7ae24104de
778119,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1445000_m5000_confidence.tif,b36caa6d54c2b3b14e14db94df89e388f51649589d14b6afe38f6a2687a7352c
10811,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1450000_m5000_class.tif,cc31a8aaedd6e1535f4d0b0722ca161663b93dc753657e6ce7af36b30b203803
326255,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e775000_n1450000_m5000_confidence.tif,b4b190ac16c6360628d928e80abff0ddb654ddd0897a7e14d6a8bb4b2b6635ce
13713,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1420000_m5000_class.tif,c14b59d8c722f591a6af40eda1dc8aa7d39de1b30b8337dd17a8b3603c922ddb
556611,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1420000_m5000_confidence.tif,f515bda2e5334429a3551157221b922ec24ddefff7ad8acd07e56e3a3f9086f6
10529,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1425000_m5000_class.tif,f781e48519e6d7ed6b7bc4052ecae6fb652a86ff324dbaa364287474bd772354
787933,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1425000_m5000_confidence.tif,cacdf4958a74196f9f2925ddd84d500d978688181a9102808d72ce77b860b524
14277,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1430000_m5000_class.tif,97f312aaea51a3ee307df91fe28e97aa9c580fd45642804fe58f04dd734aefa3
826077,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1430000_m5000_confidence.tif,e78ff956ff88f5d06e0ffa480e00a7777baf81dd70de57c385a13f464376c5e3
17873,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1435000_m5000_class.tif,72cea52d198011fd5349ba783011df5322c3de71edf9097976d86643c1f93bee
838717,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1435000_m5000_confidence.tif,c8f328cf4208108fcc5933add070aee390a8e1eaf8ece363404f7b19536d1ebb
11343,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1440000_m5000_class.tif,c4a78f0a50ba3af22c5ac6f8edc70f58409eeb8f2cc815ad086c16e702ac216a
783309,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1440000_m5000_confidence.tif,1ba656fcd3c22b684064436c284fdd7a7d0fa0dab00ba71de319940783dbcfce
19379,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1445000_m5000_class.tif,045a93c082025b442623a5eb70dde447b5416fee9d91ae5423564c2ee5f30649
836327,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1445000_m5000_confidence.tif,39ac2f1a44ec62b5999b2405b66b5d9a8930f5ccb0f6605b5245eecf07287369
15375,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1450000_m5000_class.tif,b2e2f5ef82c5d4287f562d1ddd2e93ae3e2db5c7a6d8b9b5186355c41dbb7436
550929,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e780000_n1450000_m5000_confidence.tif,8f3a2d4ae94b8e857de2d0ae5e36b4ef81e6d1cf317f09592a37d1ad20da0deb
9209,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1420000_m5000_class.tif,9acc557460dd18e2ae97fecab7299f024b8e026e886d77ab1c0992fb60da4c39
319539,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1420000_m5000_confidence.tif,57c4030ce359140c915d2de639dd901f308bbdf1bea275a1a6947b6494949dd2
14107,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1425000_m5000_class.tif,2092d9277703a13121c29b7fead633c4bcf9cc76baaac276817151c3d12f040d
813379,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1425000_m5000_confidence.tif,73fc780e29c5032f31aa0e866c33f2538b8d5555593ed16334464c432d5c89b5
16649,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1430000_m5000_class.tif,48baa699f3cc3e451e56fa6c3e35a9d0fcefc64dff216915feccafaaf7afe443
835299,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1430000_m5000_confidence.tif,d888757a1017d0f6efeb2ebd0e47bdf0c01a49726c50338dc1fecb870a37b4fa
17431,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1435000_m5000_class.tif,0eee253d47dbea4cf3ae6a6c75726f74b13cb65d6e32143a050512369dc69e09
828605,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1435000_m5000_confidence.tif,8254dbeeb8a9330f8370a70f8e19bbc7ec783541f6f3fd847e65c7c36ddc0e9d
12037,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1440000_m5000_class.tif,3daadb0c5b59e2806dc297ab9bb781f24439e8dd1c3fae8386ff328e24ad6ad2
791941,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1440000_m5000_confidence.tif,fed85db68e58a8140e4b22fe40f293129008f009682fd95d12fba8a64e9e01cf
14381,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1445000_m5000_class.tif,2bb26928d5a7ade84c46921cab017a9ee57564779060e8d363509c2103f117c4
517607,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1445000_m5000_confidence.tif,eb6619b947b20a947aea533efa98e81f2b920ad8b02a8284615337f229616c60
5603,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1450000_m5000_class.tif,a7dd6e4aedcd0f1de825174ada5be58c1eb978ea2a5f8dab56fb17579f515421
96833,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e785000_n1450000_m5000_confidence.tif,441291fe1bc08d5f39df74b920147ca7b24b7a02ea65c2e18ae3ca591385b0af
3353,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1420000_m5000_class.tif,1d041dfb2a411d407011d1362e2c7006806d149126eae3db636f9530d20ed9ce
17421,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1420000_m5000_confidence.tif,fab444fe69fe2f341a338016c60f96fb59cb40e7373ac645bfd45ea8f2ae5d99
9631,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1425000_m5000_class.tif,dc93e67029a5e73f64482ccf53810465e93091a2db554bac8fb32129fa66a452
340149,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1425000_m5000_confidence.tif,64ee9a89de8493e969d3df6d67329c644377c8e188d2e693d75c28abdb30bef1
17553,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1430000_m5000_class.tif,b1aa28939dd33b125156357ed71cf341496ffe3800fe3675e028d19cf1116458
843781,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1430000_m5000_confidence.tif,56e894ff92eefe74e6ddd1658df8369f3d7a0355fd2e346967d7f3a70fe7b703
13851,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1435000_m5000_class.tif,3fcf5d4f0cced393c8a9f4dbcc20239a01b7162d7d71c53bdc8c45f433974cc0
822331,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1435000_m5000_confidence.tif,09cb0ab16156f40a4af4476837b1f3ac3576e81b468dde7c87db8eebb4738a57
11221,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1440000_m5000_class.tif,97fd94269f821fd19b39507cd5f00c7c26a9bbbd0f442514279bf4b6335bedca
449045,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1440000_m5000_confidence.tif,b4e8742f09a158eb7e3af63887e14d5246969844b3c387dbacf56626a83870be
3501,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1445000_m5000_class.tif,a7de8d7cc59cb4b7d717907ce7921a8fdb74594362bc1d681fe7cd119646ad11
25539,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e790000_n1445000_m5000_confidence.tif,0073c5dfeacdf91cdfe33537f5a7aa556671349430f3b0ea7c7384a72370bb23
5257,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1425000_m5000_class.tif,8a7e382d77212a08c17a0ce9c7006ef845496583552de741e2e86ac7ac19207c
92725,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1425000_m5000_confidence.tif,49c37936d38bfe6e9c126241d6b00495ad86172530cc11a136b749de74d27dc2
18863,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1430000_m5000_class.tif,0d5c06bc687f633d1a6fecb73db42d5e5bc48982b2bd0d7a96e43077cbb9e887
820317,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1430000_m5000_confidence.tif,fbc8963955a31eeff363aa83a7fe26470140a9c6309335cabca697ca0f9d3770
18747,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1435000_m5000_class.tif,c9eaa70c0e6bcb906b76356f3e5b6b00d15db74db3814ed4ebae30840f44d6dd
815117,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1435000_m5000_confidence.tif,d05b7be5e1c04af984e855411ab525b3c46cc6dfda71d73b93680e8a9fafffd8
5065,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1440000_m5000_class.tif,1b7b673fa07cf8c16688c5f7f9447373e0fe168eb1d467d410f2cd69ec480d9a
88561,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e795000_n1440000_m5000_confidence.tif,60b74385ba4d9f5d56dc7ef32c2b9c5fd824c3e35d93bfd496685aed0223a34a
4331,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1430000_m5000_class.tif,13f5736e2cbcb16d73b840ed5972c9639167e27a77c5dede51d95712f7ad7be7
31843,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1430000_m5000_confidence.tif,a40d3c5c505df3570c1113585370f95e677a30f98f13b358895f2302f79535ff
7801,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1435000_m5000_class.tif,9145b410ae296a9d8259c1cd5db70f2bb5a1d837dc935900d061ed8771e21cb0
206433,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1435000_m5000_confidence.tif,5ec0c8cd554feecf78fc483c6d0b58bf9da83be9a907b8ae6a71b5842e42e4b4
3293,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1440000_m5000_class.tif,c768bb6816830c04f8595d48128949d1111261b755ee1da832b049bd315153ec
16163,data/interim/phase3/maps_7b9e16d6c2916129/2024_alphaearth/e800000_n1440000_m5000_confidence.tif,88bce26b48a5b3e3accb9dae3acebd3c5507baba726ebeaeb2d968e537dfeb36
25968,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/city_manifest.json,63e6e5cdb9002bc3e098d0be8991dce8ef90a81ff4fc1eec584b725e0fa5e9dc
3975,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1420000_m5000_class.tif,d70d399b48ed89bb86a58c630dbb04d2eda942daef004b92f5f3f8b3420c7c6e
23473,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1420000_m5000_confidence.tif,4cd062c786710ce0cfe16b4e63a3ad2445f22e1f76e399573418925c15a866fc
18497,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1425000_m5000_class.tif,2e01b942a4378a4aa695576185fb47d65aa49dd2c4ee10c0f235703c16e7c437
343737,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1425000_m5000_confidence.tif,6fa7a45e1718336101943e6aa1e1a46d96e99bdad4cf6d271843f9e7e3a29454
14659,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1430000_m5000_class.tif,5de42f0b17262580211776feb1dd710f440ebe939a8007b74b6f234019e9cb0b
247505,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1430000_m5000_confidence.tif,af5b5ed17f64281318e891b0d73ea9fceb271608fc9db44fa1ee96f958c25ee6
17959,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1435000_m5000_class.tif,7aac677de38ea26d15f21398f81816d295a4752727b7cb67c72dc478b53d70db
327361,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1435000_m5000_confidence.tif,ff22cf1b55d50dabfd9ecdcb27014bf1e740e4e8c62cc6c32dd353d513a7f931
11399,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1440000_m5000_class.tif,88fe1ddc85f3f6c6c515de794147d9f2b48ed807c9c054e3b14fd5d6c7f4dda4
172973,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e765000_n1440000_m5000_confidence.tif,1b4e9a07a5356e1e24828d75329d8de8585ab0640502c2cfceb58882a7d81a51
8987,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1420000_m5000_class.tif,177645588b75f9623c5f22f78677ef038445a7daf5053c855450143e297e86dd
124053,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1420000_m5000_confidence.tif,55c3c8b8e2fc2b3b0e3b71845e769567036db081c74d07122f6a17c9a12beeb2
33057,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1425000_m5000_class.tif,2a43ba2d61dedf1078a0f80698c042f05744a31e72bf10c4a9c4f391d7c173a2
838535,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1425000_m5000_confidence.tif,4c8c33c9b46d20cd8663b4ca360babd42a83a1da9e432a7aed9752b323ebfd28
31857,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1430000_m5000_class.tif,7183b5db7398073969c5fdfe19aa4ad1f750e03498bd95d317a46526f8dbc467
841017,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1430000_m5000_confidence.tif,5b2d57ac4135e715fd18541ddad1e3cb7c16f89988544d51000cda1488ed1c52
27221,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1435000_m5000_class.tif,f7e86de4deb1cf8821159f114572e1c1f76efb084a62f647c657d8efecfe68a7
842479,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1435000_m5000_confidence.tif,bef8ed91cf732dc2ae7f62523a928515fd6c42359e6285c8b58d1374897a53ed
33827,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1440000_m5000_class.tif,26125732e41b58c656269c02a3b06a081add555d4e5bc33ef6528d0ecf635814
834785,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1440000_m5000_confidence.tif,ecb0e3ff53217e71a362846963962f1f9dace4fac86d7fad31f077118ab4f69c
18459,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1445000_m5000_class.tif,decde8bfb55934ef3c9ece20f082469adc5209635445eb05bf60870e13424c98
390055,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e770000_n1445000_m5000_confidence.tif,29e488712a41579b73a330cd5b32ab1ef90f974e0cd953c2a714bb3508ed51e9
26999,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1420000_m5000_class.tif,8bcb395dad3e62d517528b2fb63a7e68c112c66eacba3e7315b1a3e74c65ecd6
544729,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1420000_m5000_confidence.tif,5ecfe2949c3dcdce437056593b31a5299e81f31c348962523294800edebacb2d
33857,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1425000_m5000_class.tif,d0141c48532c17454936a6336dbc0383cda14d31867778134882e325d38ddb7f
841367,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1425000_m5000_confidence.tif,d99fe38c8e74bb5f44dd0e6da3df7c8bdb55a371c6036f9fe2c84044d1e0ab88
29601,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1430000_m5000_class.tif,133690e6ce38f56091f01a806e6bbb045a802891f19b903afc401eaa590fd9a9
841291,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1430000_m5000_confidence.tif,115b9ac553e676b6456d689a6823cb7eaa86a90a58474a1ba7a4464828f95ec4
30025,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1435000_m5000_class.tif,013427d10e1f695ec0eecd87f889e12a7ce8cac60a63b459ff6bed382e3a7913
839133,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1435000_m5000_confidence.tif,0114acb6dc79a6acd9b7c6ae9a03c1c688a8bbd71dca1915d062f1f5a7855df4
31813,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1440000_m5000_class.tif,34d669fdaaf6a8b3e71644c6b8235fcfceb943b09efe778ad6b2e7f47f602854
832837,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1440000_m5000_confidence.tif,11042a663fb19ba50c0dece4d9aa4af684ca9f80908f64c09f19542f05e452a7
30443,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1445000_m5000_class.tif,0f8b66f9a18c1ddcb0758f230035794268d50ca19ec08f11ba8d22a0d4e27c32
801985,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1445000_m5000_confidence.tif,1ae81b9c1c0511379c0fb08aef357f26a8a6b3b7212814c4c58bc6fc65e4e468
17763,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1450000_m5000_class.tif,8b056d40b20d223d25c745345e512473f7fbfac1df5fd5a4ad32cc655d364411
324769,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e775000_n1450000_m5000_confidence.tif,52f5f8a505faccac2aa4d744f77e4f43a4c5d69a1930296d158f28277490ee7d
27995,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1420000_m5000_class.tif,ac8bb12fd73b38fa809f4f5eeec069644ec99de7f68da25183160ababaa0761a
563057,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1420000_m5000_confidence.tif,309483d8708326c5ad771df817a19d6f480d17e498f59f3fd203aa2e04597541
32887,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1425000_m5000_class.tif,42f33bcd56c4a14dd2c539d8241a819e4a172dbceb58d849228b4c2c646dea29
819833,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1425000_m5000_confidence.tif,ad7131c88bfc3ec0b36fe533c9f049a7adbc6288de61d4166571f136892c6c95
33999,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1430000_m5000_class.tif,bd0bc9fecb1ef5945e0f2dca884fd26898be7c1a244712b7d9fafae8c7467372
837733,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1430000_m5000_confidence.tif,c7a72ce4d945caf5892336868b0642b3b4540ac4afad0b325ebbbe9f70565dd6
35551,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1435000_m5000_class.tif,c56a60a3935c479abde0f6ba7d899a45fa30e9c6c055e403d5f3a3f97dd1f55e
821003,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1435000_m5000_confidence.tif,fd263ae4f3fc3e7c98dda048d0bd8a99af0bec58c246c528bb6ce1914b790763
33941,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1440000_m5000_class.tif,0459ae3eda2696b0a4188fc55233af6e4b6cdcde45fe1f5ddd1989f869ae5927
827345,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1440000_m5000_confidence.tif,85fdcf6e715f0013fc22f352437eaf7b1787eea8b2831cf231a4be56a9af0d37
38301,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1445000_m5000_class.tif,d46acb26e4e10d61c257a7e948318c947409f42242b06a4f26653141c977ade8
828135,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1445000_m5000_confidence.tif,d8fa9eeabfc7f4d8581bcec4578dd412795cfd4e3fe4f769de47aebf69ffb3a0
25269,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1450000_m5000_class.tif,861193b9b5ff9279388d29ed91e77c60b61436f1727be0cd435ef66d2e33740f
537005,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e780000_n1450000_m5000_confidence.tif,a536bf8bf0551dff6d53cccf3132243f10d9727c36c4505a2761a869c16ee3b4
17503,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1420000_m5000_class.tif,eff69a0c5cddb86c7f9fd4a430be7a049e14c2decb17284b3cf39d81d0694fda
319975,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1420000_m5000_confidence.tif,8fea37de746b60b7757bd4e03c132b70c5d100e293d3881e2f1db90a887a55f3
34967,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1425000_m5000_class.tif,32f7f8a7a14404f3f62fad3e9f70b181dd4f5a9463bcdc8e6a604855539f39dd
830617,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1425000_m5000_confidence.tif,5f5ec921e0bf1f563071f136c85fb8ddbb80ee74131b6b467fd56d6f71a5681a
32887,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1430000_m5000_class.tif,cd3f8bf910c4607d162485c19ba7f6e80ca5f420ab6de1cf3e31a44a338e943b
826831,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1430000_m5000_confidence.tif,214ebac48ab72e1c7870eada66268b20e2a80720c22dcf0d76103b6cc7adb429
34087,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1435000_m5000_class.tif,95e28d2b00f3a4879accfef7cbe3bbc0663675de53fe53f8af37b806585cc1c0
835645,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1435000_m5000_confidence.tif,22fd026d15b68ac8eb249145b98b5451a46fd6b45dcf66ca6c90f5cd7b46ca89
36651,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1440000_m5000_class.tif,836d301fad4ed2eea76b0e4237a4ceca668b2e6f49a6baa0bb559acd96c10f78
834149,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1440000_m5000_confidence.tif,0e9784ac394007d0d4531cf1293eafbaeecce92120ba17729565161c083310b1
28087,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1445000_m5000_class.tif,e7efcc9f3004714d2a53e372a1a942a183f37d9a4884c581496fc8992c50bf7f
523153,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1445000_m5000_confidence.tif,d05eaa1d066acb27dd87331255a75a6da9e0c65f1b42df66ffb6252e9163b146
7663,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1450000_m5000_class.tif,cb923d16b534122d4c81a840e25ef8d997095a822b7bce405b826991bb2edb34
96469,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e785000_n1450000_m5000_confidence.tif,d810fcfb22ac7773fda5701c938192149ab66ae214d3f90103fb55c0946c6889
3595,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1420000_m5000_class.tif,1f1febac86380d684485add2ba35e2e2ce5247489410d851ca17381c17faf12a
17381,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1420000_m5000_confidence.tif,5f2751a99dc9cedc04cc4b9de74f013f2e7dd0e79e77291c7993197ae279fd83
18367,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1425000_m5000_class.tif,29ae10958f67901e575bb604a73baccc8b903773c9fe8309a9d09b2bfd0e8e45
341485,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1425000_m5000_confidence.tif,516fecf1f394510afd25f668c8e68831d32d3c1b2b8d039ffcc3334e29cf7ca1
37397,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1430000_m5000_class.tif,d4e6ebad1c1b23e0d9343296f71c8a1422faa277ba0374b7d5c433366306e6fe
835079,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1430000_m5000_confidence.tif,9045a3d18d8586dc7015a580482d8d0e836bdd185bf05bd39f269ec1b8e22917
37229,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1435000_m5000_class.tif,dffb5b6b93478e41a3d36a8eedbee391acac469332b31b0973c8f6f583a31f8d
841349,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1435000_m5000_confidence.tif,07659474d19959dafd1a7a6a625843269ea65ebe72c07fdaa7bc311f67d19de2
23055,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1440000_m5000_class.tif,0504e6d4b8c13659edbfc96a0469cd3360780002a3cad96094797495b5131197
456991,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1440000_m5000_confidence.tif,e614e0e19824b56da7b361c35844cc2205b622f7ff00341636ba2609b81ed6aa
3959,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1445000_m5000_class.tif,5af056dc88ef3c67cb98064be77a2bb3a673c0374e82295dfbc10661a483c5cb
25853,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e790000_n1445000_m5000_confidence.tif,6b6d714b54df28aa32a8718da0609735c7059d8224b976948b0cbbfa0fe63d06
6903,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1425000_m5000_class.tif,b2ea4f2fcc1e487fb8cbd1b3402a55d1cdd69493d5423d319bdda504cb23fb9d
89577,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1425000_m5000_confidence.tif,4a1f36b5d12117abf3cb9d425863c709c62b7ec807abd4d5c1eef85ef4d5c449
36223,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1430000_m5000_class.tif,be6f6847af98e1aa82ae8bacbaa0a5920d0d817d27accc10e10b36bc8d17df63
809113,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1430000_m5000_confidence.tif,6a7e5ed15762c64c912dc1e46f953b8e2c2373d0d08b03eece9e19326cc0aeb9
38785,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1435000_m5000_class.tif,3637608ec668bb075b83557d2de7558b8ec30721ee172357ec1b2e2f8d0ceae6
814907,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1435000_m5000_confidence.tif,43ecbbc3154427487d4c9ff682741771fd041c739018b0259073126c0fe01a96
7185,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1440000_m5000_class.tif,84aa796bc17143ea83fb0534317d1ec043103b9bf898bc86f00b57056c505577
82439,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e795000_n1440000_m5000_confidence.tif,67724b486169ac94154c52f7866f009c2a79adbfe3dfaba39d7eaf9ea36db34d
4913,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1430000_m5000_class.tif,420ac04f85897045b04560bc2e56ca658aa39a2c62368124364efc913594301d
31687,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1430000_m5000_confidence.tif,e1d951253a9d25e9381ec0db1e2c12b2f1bea067e3913e9e54016fb2d4692e7b
12795,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1435000_m5000_class.tif,af795a53e908fa430c489704d8bc16da2857e08ac6ec37e718fb4f15ff5cf5a6
206179,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1435000_m5000_confidence.tif,89686ac447765b5f8a528962897321f38d634123cc4d800abd87d52116eb8904
3447,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1440000_m5000_class.tif,48f7075ce3c02ece24a3d9e7507e812aa256fece965ab134f0b304ede15509bb
16037,data/interim/phase3/maps_7b9e16d6c2916129/2024_sentinel/e800000_n1440000_m5000_confidence.tif,f65af03e97d46a77507decf6e58ef0d40f1b3bc1446356f971fdc585486827ad
111200,data/interim/phase3/maps_7b9e16d6c2916129/manifest.json,a1f1e90ad9b99deef5668fd9b160788303d27da2e52fbe3621f8fb49269f4dc9
420249,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2019_11_100/alphaearth_rf/model.joblib,63860fbb14b381b1a0913444789a6d2bcd206ac1b0cdf96c919437526e7742a7
2934,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2019_11_100/alphaearth_rf/model.json,22cc634a669f4c143a0fe3a52e4db13d0e09961dec1eec748765b797e88102c7
511963,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2019_11_100/sentinel_rf/model.joblib,886c2c9a0999f30933ff065e5dc5584d76e68f9e16864b89cd0661b6b4bc83d6
2318,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2019_11_100/sentinel_rf/model.json,5c219f86f331a576d33fa2cddcc28e0091f0f3e4d0a6bcf97aba6c2dafce6fe3
430591,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2024_11_100/alphaearth_rf/model.joblib,bf5f5f93aa2141a3ab372dab5d63fe04cb97a79017eb3d7618b43f7d0b6bc7bd
2934,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2024_11_100/alphaearth_rf/model.json,90ec5930c3aacc6b9c0297eb8d74fb800d3ee24a4135f4b6ecab20f4f1e5fad3
499540,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2024_11_100/sentinel_rf/model.joblib,b78c213b1d30db23b45bc8cad396c2f83d404f858a2413634930019aea0b87e9
2317,data/interim/phase3/models_7bdfe76d409880ba/artifacts/exploratory/2024_11_100/sentinel_rf/model.json,ba8d059f0ebec85f90e66355ace38e563e27afe36d840297e807a5db3489bfbe
409395,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2019_11_100/alphaearth_rf/model.joblib,7f1a96f3c582fefeb18c5b2d9764866eaf6ae800ec0daa98ebfbeff8e7962252
2945,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2019_11_100/alphaearth_rf/model.json,4d09de90b1cbcb9fa2f7d9fbd5ad77066fc8be9a73cbe0c963413434ecaae7c8
499141,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2019_11_100/sentinel_rf/model.joblib,bfd7215dcd352695fa1d001b9daa7f8574314179975f7794210911c5fb2101e5
2327,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2019_11_100/sentinel_rf/model.json,546131604a01420da8bcbc31c0dffaeb3f184e918a8fa3768a83e79b15226f15
410006,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2024_11_100/alphaearth_rf/model.joblib,2d88766c7a52b6951611c9dd6b80f2dde305028e31016acffe812974b0e81caa
2945,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2024_11_100/alphaearth_rf/model.json,a7aa9dc5b437a09de9ebcdb80dc3bf5d38433759d8be522dd391c1b26cbc7de7
527613,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2024_11_100/sentinel_rf/model.joblib,45ef5495f5a880669ed5a69f8256711383af941766cb44fe564842eed507043a
2327,data/interim/phase3/models_7bdfe76d409880ba/artifacts/spectral_corroborated/2024_11_100/sentinel_rf/model.json,bd68a0037989965a0125f1d9e1728f1597b736799e5d835035cfb9dda383b8de
409395,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_11_100/alphaearth_rf/model.joblib,7f1a96f3c582fefeb18c5b2d9764866eaf6ae800ec0daa98ebfbeff8e7962252
2930,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_11_100/alphaearth_rf/model.json,ec7a45639898e927c777e334c3fa1e755ad86f5bc87c077702fbdecefbbb9d2f
499141,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_11_100/sentinel_rf/model.joblib,bfd7215dcd352695fa1d001b9daa7f8574314179975f7794210911c5fb2101e5
2315,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_11_100/sentinel_rf/model.json,77ab148d6ae3affc23b367d98134f9bf15066691ba75211a50050175752c22ee
428602,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_173_100/alphaearth_rf/model.joblib,ce1135b8d92b7a789a8b394ec706f029e785e2804b6dd495678db94270e807f3
2934,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_173_100/alphaearth_rf/model.json,5ede8895bb5333ab9d40648e2820ded1e439981d2bec403091c213550cfa8c32
531405,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_173_100/sentinel_rf/model.joblib,ded16674bd19359cd3d22fc7e2e4df0e3ffdd8d203e72f6674978709f18f4c40
2316,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_173_100/sentinel_rf/model.json,1af8b2b41bb518b2ba1f405492e113cf8457f4dfc739798f6efb79b640468060
417475,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_23_100/alphaearth_rf/model.joblib,9dee8e75af884ef4dce2241bfc6360c3998acd35721380ee7623f678e7a1d014
2932,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_23_100/alphaearth_rf/model.json,07f7b3ca5e355f99c9544fd89c41132058def4c164194c61ac2cff121f1a7ec4
524597,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_23_100/sentinel_rf/model.joblib,65cfa546d2ab219f1134b9d717f215bfc7dd296b0af3436f62cddbe17b9c14c2
2314,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2019_23_100/sentinel_rf/model.json,c17e0397371c7ef6e29ebcf799fb584e797f3559e8a6961bb8280112183ac7ba
422250,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_11_100/alphaearth_rf/model.joblib,0e1de8a4fa175c4466e9919e2c52505f10c807a9c3daef070a02e01022d780cd
2932,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_11_100/alphaearth_rf/model.json,0a68fecd90a697b371de1966f5b5f7816574d9cb5d347482503288e7dc735bcc
518050,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_11_100/sentinel_rf/model.joblib,9a54e38a246be1aa55cf2b0ddab57b5234e90b4138521b6992c7c02b28b610ef
2314,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_11_100/sentinel_rf/model.json,9aa809ff3bf54a00a5ab0104bc0e5b527a5c4c4e6002500b3c076ffb9388f9f6
403864,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_173_100/alphaearth_rf/model.joblib,7edae7f130f6541afba43f13f1d123bbfff70b8ed186901843d362043583831d
2934,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_173_100/alphaearth_rf/model.json,464eaaa200f52f42ba0a6783afe852ce877dc853272ba70eeac3fef82a0de8ea
522616,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_173_100/sentinel_rf/model.joblib,76fa5d2f74244f327a850eec5567d212c7573be5760a7f245b573d2b554a71a0
2316,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_173_100/sentinel_rf/model.json,dd6d35d8c2ad38fbbea002f4d901111d4a2cdf2cb4ac56fdafecb6844c633f87
405824,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_23_100/alphaearth_rf/model.joblib,5487cbcfd4ba1f91b47e3ecc81f8c137b37e3c9aff1c1f7c8d3821f7730197f9
2931,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_23_100/alphaearth_rf/model.json,7783aab2fca236440a9996acf963a132ce4c88a867969ef7a4814183fd6a626a
513604,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_23_100/sentinel_rf/model.joblib,045e5fd4cd2867025122044554e4854b41044b1a370de57806e3c72f5d44e309
2312,data/interim/phase3/models_7bdfe76d409880ba/artifacts/temporal/2024_23_100/sentinel_rf/model.json,ab45b711e19dc18db835fe1d186540f925b700361567a69c9a52f542299c99cc
806690,data/interim/phase3/models_7bdfe76d409880ba/manifest.json,1b5f274e1ba1adf00856014f7758ad54a1b5793ad83fe9ba28d6702c3b7e3c71
651015,data/interim/phase3/models_7bdfe76d409880ba/model_index.csv,5c28ef7fec298371f964a0d4d399d165733dd66aae92785473f448a9a9fb637c
6854,data/interim/phase3/mosaics_c37b12102a17a696/manifest.json,2adc33677d7f67512ee24026051b7631cb45f648ec761e26538307b738712832
8152,data/interim/phase3/report_0afe86ebd8dde38e/manifest.json,a848efc8c4666f920fcfaf5ae99a245d026c8c9f42b39b9e5d7e68c1025b3f97
2221,data/interim/phase3/seasonal_e72a4af017e30b4b/2019_jan_feb_disagreement.tif,cded7a10623ccc85fcfc4e0f1c67c45ee4950f241abf52fabf3e7ae78278f047
2185,data/interim/phase3/seasonal_e72a4af017e30b4b/2019_mar_apr_disagreement.tif,12d1b6df31f2dd8e22a606ddad96c819fe87decb3350955dd8a69f12537f5693
2103,data/interim/phase3/seasonal_e72a4af017e30b4b/2024_jan_feb_disagreement.tif,97355dbdaa5ce52dbf49e9f979dab7c595fcc1e8c81e561cbdf8e4bb4d414a8c
2029,data/interim/phase3/seasonal_e72a4af017e30b4b/2024_mar_apr_disagreement.tif,f998b25a7012784211757c202e03f9ec615f1d88845e482cae8744d1a969a163
7238,data/interim/phase3/seasonal_e72a4af017e30b4b/manifest.json,21f4b6b0907dcd020c5ade38e32ab2be2cffad45655242f6f7a07cfecc155c5c
1946,data/interim/phase4/change_35c398f9121d46fd/built_up.csv,3116c30979b74df0a09f9a5afd33b4e78a201e2cacd356c9d266065b6de03833
5493,data/interim/phase4/change_35c398f9121d46fd/class_area.csv,d4d36962bf03e4925b2182fadbf19d7dbfe470e8adc1a667c882ddfa0eacd4bf
5192,data/interim/phase4/change_35c398f9121d46fd/cross_model_classes.csv,bda50a422fa644b35ea6a064363bef6c608851dfd18057446c1673e6aee990b3
2472,data/interim/phase4/change_35c398f9121d46fd/gain_sources.csv,afa8e49d6c01ecaacfbb7fe361f25fda98c88f8eda952f7cd6d4818088b97f12
17492,data/interim/phase4/change_35c398f9121d46fd/manifest.json,0e74db624f34e98e8b1ab4d8f247954acad9fdccdaeacf3554d07c62c4cbe583
614,data/interim/phase4/change_35c398f9121d46fd/mask_exclusion_bits.csv,5df0addfb2a98354fcfcbf05103ebf33234dd81ecaa356d0b449421d1470d375
32218,data/interim/phase4/change_35c398f9121d46fd/score_transitions.csv,a9db49476ff4f436d28cad74590320def16bf9b83c4727b6f7f0f14644df9c51
558,data/interim/phase4/change_35c398f9121d46fd/temporal_masks.csv,87fc0b965979e77fdb0865e31337fb46b311e295f8057e7b3b37eee8f393d21d
2966,data/interim/phase4/change_35c398f9121d46fd/transition_differences.csv,936c7df8f394cc56f6f624637f833d2d3e32ce0eaaf27d58cbde542eff86a185
14694,data/interim/phase4/change_35c398f9121d46fd/transitions.csv,a8f12644c2f572eb1337544c4aa53badc9172eb2edd69c7cf9ab020e040972f1
1813,data/interim/phase4/dependency_52483a4aae81d52e/archived_seasonal_by_baseline_class.csv,d0d338f24168ecc4d627319ef476c3aa5e3237d16f4d783ad1a1f8748ba36418
314576,data/interim/phase4/dependency_52483a4aae81d52e/variant_block_sensitivity.csv,901e4fb059a0b3969181dca386a73462983da080ad2e4500a8910b841799f948
6997,data/interim/phase4/historical_00d6be8ac3148fd2/H12-1_2019.tif,433dee394c4a001215fc9540af91e1b3b42bed4d2068fc7b39a1fb349389f6e2
7001,data/interim/phase4/historical_00d6be8ac3148fd2/H12-1_2024.tif,7777038584b9bf5d30897b313655e279ecb04df0c06a55dfd5adfc3bcc8d00b5
7153,data/interim/phase4/historical_00d6be8ac3148fd2/H12-2_2019.tif,37ead5adf12f9c947e7b25355e58036c8daebbdd00ed4237e28f829d580ce397
7103,data/interim/phase4/historical_00d6be8ac3148fd2/H12-2_2024.tif,2d0e6031f091cd6cc18784b2edd75dea85f80165ff86814e772fea40d7afb9b4
7035,data/interim/phase4/historical_00d6be8ac3148fd2/H13-1_2019.tif,dee3481954c6e2786ef04e33acfdd45e49cae1700a71938c1bfd0bd18dd65f2d
7327,data/interim/phase4/historical_00d6be8ac3148fd2/H13-1_2024.tif,ccad8e949e4f10d25c07eb7a01d0fe7fdb517e41cac886ad3c0e3468b501e3b5
7041,data/interim/phase4/historical_00d6be8ac3148fd2/H13-2_2019.tif,61d9dc4242f5375fbf6f359ee43f2ffc1de2cdff74fc961ffc35c487fc5b9f78
6533,data/interim/phase4/historical_00d6be8ac3148fd2/H13-2_2024.tif,86bb01609b83b1265b310ffc1208d1becb1ae5a80eab60e0adf8380d46d251aa
7069,data/interim/phase4/historical_00d6be8ac3148fd2/H14-1_2019.tif,2e788e10770ace7d4aeec3b3a636ad68046c0f358b60bbdd81feaedefd85ea1f
7251,data/interim/phase4/historical_00d6be8ac3148fd2/H14-1_2024.tif,b7e4cbf18787f5fca01427da3664ff16693bc3191a52e3af138e0e74cdc1da1f
7025,data/interim/phase4/historical_00d6be8ac3148fd2/H14-2_2019.tif,15ff6bcb16bb8d6473d0243dcd6d4a2746a3ddad8bf86f6a47d79b0e7881f043
7245,data/interim/phase4/historical_00d6be8ac3148fd2/H14-2_2024.tif,1826da9c7744f7844fb9b938cc4dda70b61bdee4f82ddeb4ce2444f83c2231b7
6971,data/interim/phase4/historical_00d6be8ac3148fd2/H21-1_2019.tif,530d68362531c85b2c3219647a8e5ecd568ba50ec92ebc5c9d0d0219c21b5a5d
7205,data/interim/phase4/historical_00d6be8ac3148fd2/H21-1_2024.tif,4b5f281c20c67a8eb075d4f9ac39e0e9876edb890a954d9748dacea64ed4cead
7111,data/interim/phase4/historical_00d6be8ac3148fd2/H21-2_2019.tif,f118bb22f0603890dd48994be4a17d37a95d8473b34579ee94c83a5d107656a8
7057,data/interim/phase4/historical_00d6be8ac3148fd2/H21-2_2024.tif,08cda7275e28e96872f34995e13cdef429bd6091ad9dced52bf3545aa69f3e6c
7071,data/interim/phase4/historical_00d6be8ac3148fd2/H31-1_2019.tif,54096e1c72f7c9757901e3868a406534a0d02f9e12d9c4f62716d51c33c1126a
6995,data/interim/phase4/historical_00d6be8ac3148fd2/H31-1_2024.tif,b5ca3f1d61bdd821673cd664d899bcf40fa35883e3ecb6921a674cff862e9f77
7179,data/interim/phase4/historical_00d6be8ac3148fd2/H31-2_2019.tif,83bdce4d4e5e7bd65aaecc595c4f831cc7be1b0b5b2493e7d03f32bd2370a543
7233,data/interim/phase4/historical_00d6be8ac3148fd2/H31-2_2024.tif,302be6b34fc0aa274e637a28182b89976bf401ca5988e840fe90c42b852cbc55
7103,data/interim/phase4/historical_00d6be8ac3148fd2/H41-1_2019.tif,4309d47a3a34ae0b54b133ae49ebd49efd77d40b2437321aecfffe05c351048a
7127,data/interim/phase4/historical_00d6be8ac3148fd2/H41-1_2024.tif,f8bf178faefeca430efd68e27c11e84f44c32a792d6c1be7465905071bcf8057
7091,data/interim/phase4/historical_00d6be8ac3148fd2/H41-2_2019.tif,c2c34455389af34b6dc5b66bc59480052f423ea5d329e5d8c8a6747cbb9815bf
7127,data/interim/phase4/historical_00d6be8ac3148fd2/H41-2_2024.tif,822be3e8ff027487bce600df3c99aeb923aa2590a47b376d8e6746ed846cfe40
10610,data/interim/phase4/historical_00d6be8ac3148fd2/historical_context.csv,ceecf221f8ead6f0bdd443602e3081f403ea4f49a23d40aa6079513168c2d54e
10345,data/interim/phase4/historical_00d6be8ac3148fd2/manifest.json,4c7597feddf5b1258b9d1d54d42dff2f70f50a725ae19120f699f3d8232622a7
18953,data/interim/phase4/integrity_a705bc4327a47908/manifest.json,d729c74378e9c1fef1db37ad18d45805dd0b979f28f2fb0f896c44e88de91b25
363488,data/interim/phase4/robustness_e81192ed638fff75/alphaearth_minimum_mapping_unit.tif,36f28fac833b2daea057190aea78a84186d186acbbee8cd91c430e1a8c1d6da5
3493,data/interim/phase4/robustness_e81192ed638fff75/historical_sites.csv,7e460567cef39fa8e71a989e7b06342e68222dc9b2edd80c857c39f188a64adf
7113,data/interim/phase4/robustness_e81192ed638fff75/manifest.json,cf2253ec9126dda3478f3cd4388e0099ec6adf21b47b9c4e77b808739c4f4d71
1418,data/interim/phase4/robustness_e81192ed638fff75/mmu_sensitivity.csv,7c723334ca2c0f1b118d312df164da741300074902463f25763d2a8301a1ef36
13545,data/interim/phase4/robustness_e81192ed638fff75/mmu_sensitivity_by_transition.csv,deeface64acf2eb9efb4b7bdc44f097750a6718f781ee001629209b8044f03ad
15744,data/interim/phase4/robustness_e81192ed638fff75/patch_size.csv,aa306cee9f211b47a6aa3319876057895b52290b4c0b50e65051c93b79eba30d
5403,data/interim/phase4/robustness_e81192ed638fff75/seam_sensitivity.csv,9471d7efb59b8284c0c31692d10f047e35f8ee2afa66643bc917c3cd11444ff1
1003328,data/interim/phase4/robustness_e81192ed638fff75/sentinel_minimum_mapping_unit.tif,7aa85097941ccf072947c7c3c03ab6a7283e24e2cb72d8c27f504c25b7f56af1
3648,data/interim/phase4/robustness_e81192ed638fff75/transition_flags.csv,d50a121b172442755f4b61c0d99a5763cfcc494f683c303fdba04acf73f52e0c
12292,data/interim/phase4/spatial_db1f0b9f6867d185/directional_summary.csv,c68abbd1ff671facad22824872c29a5b2b5f47f310c3e45293495b3e0244243e
4035,data/interim/phase4/spatial_db1f0b9f6867d185/disagreement_diagnostics.csv,d9349447e5718dede82fcb042afce0b94eae1b3bce332508cd435e9eec6dd0f3
76871,data/interim/phase4/spatial_db1f0b9f6867d185/grid_2000m.csv,ec620db70de8636b253512bcab8dbcddc5a3e78ef78e6599c0ed6bf16994fe7a
878745,data/interim/phase4/spatial_db1f0b9f6867d185/grid_500m.csv,5639c6afe1379579538df67a6c7455002fab6487715e041a131f1835c338e296
2217,data/interim/phase4/spatial_db1f0b9f6867d185/hotspot_sensitivity.csv,9746b9090f2b887641bca118ae8ec1ead0dd41d88610e30963ccbeeee59ff9e1
6739,data/interim/phase4/spatial_db1f0b9f6867d185/manifest.json,74aa60879dbab18168a577314711fccf599e99adb76f1f0194c73373a9e99b21
1941504,data/interim/phase4/spatial_db1f0b9f6867d185/spatial_summary.gpkg,bbeea132f859b4357e96bf2aa6865dfe31d9acc73d29f72a4a3df18c6a5c336f
825292,data/interim/phase4/spatial_db1f0b9f6867d185/transition_by_block.csv,6c774b321b5f9897a986e8c3d331e4666414a836dff9434af8707c34e3883a5c
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/0b7d31a3d68cdc16ca.json,09cbdf2879b04561b1b24f6f786baba493e200d2340b90d3b688377cd80b0415
65700,data/interim/phase4/variants_3b749eb8ea9083c0/batches/0b7d31a3d68cdc16ca.parquet,e88310b89a255cce788df1514092c4f3ffe2571b2ebb569bd00cde0475e1d121
192,data/interim/phase4/variants_3b749eb8ea9083c0/batches/0d0c13a42ed409d3d0.json,18683053d6cbec3b0f28a41956003bdb6dda7ad64f08192fae93bc8e64c84aa3
66453,data/interim/phase4/variants_3b749eb8ea9083c0/batches/0d0c13a42ed409d3d0.parquet,ca32ef5f8a53c61770a4a9cb59635c0e32f1b539b0246064c3602283784cb005
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/1376b29bb493978230.json,f04573d22bc090ebf533e2384f167dab6943c01633d59fac0b80009ecc903998
67438,data/interim/phase4/variants_3b749eb8ea9083c0/batches/1376b29bb493978230.parquet,3d0f603210e3da47867a2a478cabf69c5da672c45b783a29e651785283d4b048
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/15fcdaf5ad93a4d901.json,bc33a6c1a693f10c77554db34fe5bb44076d02d700b81900b05c4adee682793d
67595,data/interim/phase4/variants_3b749eb8ea9083c0/batches/15fcdaf5ad93a4d901.parquet,91481a29fa5ed0f1d229d81467ba9d2a2e722234628312d915ed2117c8d047fc
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/19ddd722595bb90491.json,65d138c41085735ab0bc7ccd71ed972e3f54675181a40745899816ad20bd1237
68269,data/interim/phase4/variants_3b749eb8ea9083c0/batches/19ddd722595bb90491.parquet,bdec7ffb4f04897893fc51f1c33ee0bba1b414989bd0d41887c417bf06c1ae57
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/2024831ab26cc8d813.json,fc0115509f7711b98cfe8319d3b69c47e23cedd356d9511a9fbd7d5345fcb474
66349,data/interim/phase4/variants_3b749eb8ea9083c0/batches/2024831ab26cc8d813.parquet,7a6bbe8f5dcd819c2a69d6679eea75dbe4b47f25c9f676c9a19cdcdb3ae60d0d
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/26cfea9d60c31f3763.json,791a1f0f9e437cdc5f5a316c2e8fa9b4369ec74e2879982bf1f5d921ef92aeeb
68208,data/interim/phase4/variants_3b749eb8ea9083c0/batches/26cfea9d60c31f3763.parquet,fb246baaf1dd40e800207451118637840bdf5df6ce809c9ef829f1eb4b46ab09
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/2a62f9a52a76af765a.json,1edbe58c7f9ce354681b5f18a6a0afa586040064948f37e33f6085fb7359cf81
67110,data/interim/phase4/variants_3b749eb8ea9083c0/batches/2a62f9a52a76af765a.parquet,9ba0f1617976aa3ba696ee0954f65067abc2894ef2591fdda5d263a7da5083ad
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/33fb398fcca9deaf40.json,3c4992d595b12364030dcfb9807f738c2dd81661218f6a671427d08dd4851268
65909,data/interim/phase4/variants_3b749eb8ea9083c0/batches/33fb398fcca9deaf40.parquet,497004a02845b11476de231be7700afe122608c1ef5488683bde3794ce38d98b
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/4e34f3524f986de7f1.json,e35db533c9316239e62fb6e871d6c4b09c6ef3065199f59beea4fe6be30bc5d7
67613,data/interim/phase4/variants_3b749eb8ea9083c0/batches/4e34f3524f986de7f1.parquet,664f95f6e6a80d3765e4424d66b1d95a6006108fe640994e9159e0af668d3d63
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/50cce36d6893714ee8.json,a9ac2651ab1cac699766d63c9a19e3c40f5b75f21453e92eafe6758eb323d1f7
68070,data/interim/phase4/variants_3b749eb8ea9083c0/batches/50cce36d6893714ee8.parquet,1e6f8cc6c08128152d5c13f182abc52dd8aa60fb81881884da8d891067c4ca99
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/5b1ad5864c8b41ca61.json,da5b005b5e33236f022e24881dc58732edc9c542a75620cefbb13d72b284af9c
67761,data/interim/phase4/variants_3b749eb8ea9083c0/batches/5b1ad5864c8b41ca61.parquet,690e7687463f85d18e844fb0cfcdf22fcfd0d165ff0c83626b686e2c6285b70e
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/5fd5582bb70c6027d0.json,2115f8739bba929bb4cc010ca9a4afe27a1ad88f9d3a03e7d9885edf9fca833d
53583,data/interim/phase4/variants_3b749eb8ea9083c0/batches/5fd5582bb70c6027d0.parquet,dcd0b583aef58edb58232757be756b2cb5e449491d4d94a32c037ed5603ad8c3
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/612b8a9f2b3c876a43.json,e2107a122d227ebb715ddf64c263cdc7c84ff2cf9798fb34484b016eee61bcf8
68830,data/interim/phase4/variants_3b749eb8ea9083c0/batches/612b8a9f2b3c876a43.parquet,3618f6b2a3ac06acf7183fbb5523175fe35fc19cb5fb8eca32c67f7365bb45cb
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/67f6f083fd53872454.json,8ae5d126f50bc2fe26be446ca7886ba5faed563e314009a543c5932b3ae030f4
67465,data/interim/phase4/variants_3b749eb8ea9083c0/batches/67f6f083fd53872454.parquet,e680bdb4306e19f979ebf8b9c26c81c451735309693b249d0ab20d5990c96689
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/6ae32da69290a85277.json,c0968eea94817d6f5dd0e1a2fd38563bf640fddc161c8800bf9e8ea5a19e4a00
68948,data/interim/phase4/variants_3b749eb8ea9083c0/batches/6ae32da69290a85277.parquet,990908f1fe8878340797c4cebc45bfc0ac3a68e109cb75c96a1bba32747462dc
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/72ef5968ff2373fb0e.json,9910ffed455c341a462b76749c13bfebbf1b593ca638b0cdab7720c5bf875ae7
67293,data/interim/phase4/variants_3b749eb8ea9083c0/batches/72ef5968ff2373fb0e.parquet,0a6f8978c9067961e7fb279c227f04af8e29699ddd21bc86733fbb5387de0d69
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/787c59dc606e4d2643.json,a503d19e1fe8edfc1ec5c0d9d3a79aef092157921dc88e8f9d3f029cbc0f14cf
68107,data/interim/phase4/variants_3b749eb8ea9083c0/batches/787c59dc606e4d2643.parquet,8b1cbf9a1f2a52fb20058df05151cd709a345f80169f0788bb67f55604b04d3c
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/80b06d2146fadb4284.json,c73365935571785af57b736149a61a2b7d516cc9a357a081cc50cd8ad49efe56
67931,data/interim/phase4/variants_3b749eb8ea9083c0/batches/80b06d2146fadb4284.parquet,09e8232217b64bb6d0ed841c96584a19d41f27fec81ed7702d80eacaa2e1b355
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/8b4d36eb7bade00ebd.json,72533d6159f319da03f64a923616235c93d3711167738fb3471f7048c011aac0
68228,data/interim/phase4/variants_3b749eb8ea9083c0/batches/8b4d36eb7bade00ebd.parquet,d299fcdb174b5fc2e50b8f1a68a4ac7b6d163a259a775b31eeffc4038cf91c7b
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/93c9dbd94d4bcd4bb1.json,2dd0951e0cdd4bba10b283af6423b88c4633b2ec1ba9ce6beafb6153e031e0d2
68086,data/interim/phase4/variants_3b749eb8ea9083c0/batches/93c9dbd94d4bcd4bb1.parquet,0cc1774f81743052e97998fe90f1c0dbeab818e7ef1c4758c5da98fa1751ce2e
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/9c02755a8b3fdbcc83.json,05d2467644ac3985f00527d9aca153ae96c6e5aec24f693fbcb66aed7888ad27
68330,data/interim/phase4/variants_3b749eb8ea9083c0/batches/9c02755a8b3fdbcc83.parquet,8584391fae6b0948c9724d8279722b4f5bb8befa8638a01d058354d01907a582
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/9d53ef91eb39088966.json,a82cb3f95e7acb052d33665c3475bef2a15268eb01814011a46a89bb94c7d40e
68697,data/interim/phase4/variants_3b749eb8ea9083c0/batches/9d53ef91eb39088966.parquet,a84f25c1645cf9d571f4484224259e338ec19224d6f3ce199237f49b0f3d90b7
192,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a141868e7c17f50517.json,145dc48231f7fbb9ae96f0a6ab87e02be6730352da144e1998871d2474eac0ee
66523,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a141868e7c17f50517.parquet,ceddc5ca8107ef90519753c2318bbc8dea5b2de3cee9747d7f2f742b192c0a7b
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a6c248f1a85d643ea5.json,73f901f169d81115c04f9888875fb6584b143386449985bc2e1fa9fb9666430d
66943,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a6c248f1a85d643ea5.parquet,552434c0c26813f45b32d4653c87711295043839225b47f696e5efa58f0e947a
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a72f444f4fbc3b0db5.json,b43b64730215e548b512536f1224dccaa15603713e2b9e4809ad598bce9a37fe
53809,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a72f444f4fbc3b0db5.parquet,6eba3287a52140b2caa13e6421ec79df41ad1d047fe3e7aad3f1cb232b35f36f
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a9428bf0c662033e11.json,9b7c2e87036bfee8edb6ed8e2a67d3d9440b17e4556340831e911d1473cafa82
67281,data/interim/phase4/variants_3b749eb8ea9083c0/batches/a9428bf0c662033e11.parquet,eb17d2a2770988beedb518b04e6bb30d47d1cdda1802584cc56efb555ecdf909
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/aa8a2915da027e8659.json,c2c41b3ccc94fe6a2c024de696fa736bcc0067f2c0e5fbfd45e1b21143bdfb9c
67346,data/interim/phase4/variants_3b749eb8ea9083c0/batches/aa8a2915da027e8659.parquet,11b11efa8e6f83ae040049aa15e40c076e53e7fe4f96c70f3d8b8e760d18349a
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/bf78a6e2071cb9a73b.json,99c7ffb0a70172b9bc717730810bc4415eccf92b85fde3334b83f1d3264336e7
67784,data/interim/phase4/variants_3b749eb8ea9083c0/batches/bf78a6e2071cb9a73b.parquet,3adba0a4fd2c3b78709f6e542de0f78767f220fdaf72ea835e99d0abf80095ad
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/dd8eea071139aecde3.json,de6f6cabe635c11858f623200a32b2a49b94e851ae1146ec1c8f6010c3f7356f
67962,data/interim/phase4/variants_3b749eb8ea9083c0/batches/dd8eea071139aecde3.parquet,06cb472a3e418c2a3ce18ea8efea225c0dba4efdd9dfe84c9bd9641ee02b49c2
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e243815cbd8c739d05.json,f50252354e16a9a59d8680409feb43b734736aae3999c8d6de323ee736c4829c
67081,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e243815cbd8c739d05.parquet,21c2df88a490ab25ab355041e2de826f27ac12c552d3a86a0407cd07d2cb1c75
193,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e25d702847a5145a7e.json,848769054f07fd211653ff76927d915c2f876130854728bfe3414dfdc6046d5e
67069,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e25d702847a5145a7e.parquet,dfea76ced42086bfa75a83d31130a95db03454ccf4ddc05cabd99e5d08a9d23d
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e435a9a6c4c612e5d9.json,982eebf14a75aeb7b8cf02f53c7b4f7af77c4767d70bfe199a315b33e4698fa9
68773,data/interim/phase4/variants_3b749eb8ea9083c0/batches/e435a9a6c4c612e5d9.parquet,b2499bbb480b10943f23f304bb9715dd42c4b63d740faabd477fd1d1f59b9be7
194,data/interim/phase4/variants_3b749eb8ea9083c0/batches/efa23fb0672c2a4679.json,6c69be0d81809d395359aa8b50867086c4393abb33434555d45803f57e98e44e
66740,data/interim/phase4/variants_3b749eb8ea9083c0/batches/efa23fb0672c2a4679.parquet,d03a2636c02efe3c5bea24f39db7865e0c364b0093466a57d5d644bea0e6d8ba
31681,data/interim/phase4/variants_3b749eb8ea9083c0/manifest.json,c4af8795d0434b8019840f93ce78d8d9a75794ec419d577aeaee79057c750eb4
7838,data/interim/phase4/variants_3b749eb8ea9083c0/variant_metrics.csv,95793dff0497b6c1b81d8893e5d9482f5d6808513e520c86a593b01bf791e9ab
271380,data/interim/phase4/variants_3b749eb8ea9083c0/variant_samples.parquet,1e7137972c53ba803773a511aa34ed16715952e5745f3600cf2326b486b571bb
26709,data/interim/phase4/variants_3b749eb8ea9083c0/variant_transitions.csv,3f4e7017cf4224753082bb416093e032f012d624fba4d7991e7a108597cea181
57015,data/interim/phase4/verification_2ccc7458de815c62/pixel_audit_samples.csv,ab4172d2c51b0a3696a139fd58dda1c00e7102ed43707fede9d5a1981ec9f44c
574097,data/processed/phase1/c51479276746d3396470/2019/analysis/e782000_n1436000_m1000.tif,6a8f3a1507aef11509074ae88579209b1a47b5afdf8801367dc8e21fc7e84d51
572265,data/processed/phase1/c51479276746d3396470/2024/analysis/e782000_n1436000_m1000.tif,0e2823105149c1969b0a2adc74c27738cddf3e5e5239c9e9823a3061baff2efc
330114,outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_2019.png,ed5d9e9f834e3b3641763c7b7d4ba73e51c4a97cc51874a7cdd14dddc785ed6c
338594,outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_2024.png,090cbf7c7adbaf25308f925c49535caf75b9ed0e9847f6c97730ff0d702b5ff8
577256,outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_transitions.png,a4686b00c35d512b2e42e73a7d64020779dccff7d18cc89686e964a7e01ecddb
582961,outputs/figures/phase4/figures_d949463f0bd8c9b7/built_up_gains_losses.png,b6855f093a7fec0ad5bcda48b37907f3e05fc4dc7f80deecb1bd4e5cbee68ae6
740899,outputs/figures/phase4/figures_d949463f0bd8c9b7/change_agreement.png,8516c6b3f18cbb41d87a98e5168b7702c5a6cdd0215709b945ae707b6f7494c3
124637,outputs/figures/phase4/figures_d949463f0bd8c9b7/class_areas.png,ebdbd21bff4f10c5a2f2fb286f6fef53a062a13326fdbc97f28aaddd392843b0
389150,outputs/figures/phase4/figures_d949463f0bd8c9b7/directional_profile.png,0d384f6596cb3617b16199c573549b4263f9d597421e99bc2149a87aec1fd19a
3468,outputs/figures/phase4/figures_d949463f0bd8c9b7/figure_index.json,c5ea481a2953cfff74cb927405237cb612dd77422eef0db0553d9bec75ca53ad
163274,outputs/figures/phase4/figures_d949463f0bd8c9b7/historical_context.png,fa6ed612083bbb945306a951c4b9f59a9f35bbfdd19868153cedb4da81f2ad02
273171,outputs/figures/phase4/figures_d949463f0bd8c9b7/hotspots_500m.png,6f7dbc4cd1a631a6078e521811fbe810501ef053b86071bae59f13841904b311
899768,outputs/figures/phase4/figures_d949463f0bd8c9b7/sentinel_transitions.png,13ca1b86ef297979500a23bd0f29f774bea429960a9393708d40858cccfbf185
207295,outputs/figures/phase4/figures_d949463f0bd8c9b7/transition_matrices.png,34d63dcc5b0678724881f12d90a8d1897dc0348b9cb3dc157a5f66e7091bd338
355734,outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif,a65a448f04502851deba02021527bf34c57741a1b1911de30dd478f79637dc6a
22058581,outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_confidence.tif,f0b4829b40f1497993e332b50009b87df84d7d9c690db8c9fcb033ff8cbf7021
858833,outputs/maps/phase3/maps_7b9e16d6c2916129/2019_paired_disagreement.tif,a5ed9576ba31e348a70d2de1e25caaffde9a0d243a82d66b29c4b2bd930de0a5
932130,outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif,d10a33582685d0749addbd76cde3ab00ce71c248ad533b0759fb986b17ab3644
22617497,outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_confidence.tif,ba610bc7412b503428ffa5eb958073a65f796aebd4ab0da371acb0373b38f331
373056,outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif,ee7b26c2d6c57ec77303add2bdce8153577e88485252c613016ea6de42f50ff5
21736781,outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_confidence.tif,604e4b93848db755e74e7b031d1437ded9d9a7370b442587fd2d03968f8ca686
858691,outputs/maps/phase3/maps_7b9e16d6c2916129/2024_paired_disagreement.tif,9a31b94ec57b5b39f0a114d3205fee8799272c1bdaa09673f4acf5ecace79b62
929538,outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif,7cf0664c05b8b227a81ccdaa9a2e9a37b0de3dbf1aa7091c805d04cef768bb27
22955949,outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_confidence.tif,4b021f804c62ed12268c072f1f9edaf7a9aa633513c76fa9b6f2e80fc1c0bf2a
2486,outputs/maps/phase3/maps_7b9e16d6c2916129/layer_index.json,a1717f930828039bc1d4a182cdcaae9b20a96688741254b2f238ecf7c74a8336
418153,outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_change.tif,bbd4c2dd850be6683d1b175d281a96c3762e192571776cf1d10488cc1e9b382c
261143,outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_gain.tif,d9aa66dd225f4dbeba156fac4d70522cb1fa1d31497e6f5d86d63f0a4b6d6760
237697,outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_loss.tif,82e8dc6278bb5e12cf1174f260e4259faa31768107bc8e61e3bfbfe9b92947ff
595570,outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_transition.tif,30634a3c80015a70797e17d42532171b948af3a0f49c5c20a21250bf09462f2f
846698,outputs/maps/phase4/change_35c398f9121d46fd/class_disagreement_2019.tif,5c48931a3aef353223c7346631fcbe4f07ebc76e4bcce0ae53abf9b6331ce8bc
846555,outputs/maps/phase4/change_35c398f9121d46fd/class_disagreement_2024.tif,d4ee01e0363143c543cfc8dba040551f3758242507ff2b8a198060a585c40603
842209,outputs/maps/phase4/change_35c398f9121d46fd/gain_agreement.tif,36d19921f6cda98ba2909981da28eb29b7b4c06224ac0f1971225a6a0d38dec9
33407,outputs/maps/phase4/change_35c398f9121d46fd/invalid_footprint.tif,020ead5bdf367f73d053f740caafafbe4d9d74e9ec9de2ebd4fee2fc20d1b1ab
700745,outputs/maps/phase4/change_35c398f9121d46fd/loss_agreement.tif,d3a5618eb79dad45ca35bc6713a2ad2a9f55af59ca1c0bd3611d908c1f0829d4
32532,outputs/maps/phase4/change_35c398f9121d46fd/mask_A.tif,ad9bfbfad67d180a391eb2f3dfced3383739ea86838bbb66366cfb2d49b217d0
33349,outputs/maps/phase4/change_35c398f9121d46fd/mask_B.tif,e6ff67fb97f32cffb56d5efc2409c0948c38ee085842310efd4cfda9c59e3e9e
33349,outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif,8bf2aa30da0e499c5c4c1a82a259615e68724e267989ff56c692958fe0fe64f9
870355,outputs/maps/phase4/change_35c398f9121d46fd/sentinel_change.tif,5f73f5993ee388660256f1b343a6edb0ab13e35ad1a38d8fbbd6e56a2af463d2
654828,outputs/maps/phase4/change_35c398f9121d46fd/sentinel_gain.tif,a80daa01b5fa0827a48acc1bcf5ff676556145c0c6cb7210f4d8a81c06a5f9ce
532959,outputs/maps/phase4/change_35c398f9121d46fd/sentinel_loss.tif,aff544ef1202ea8651bb7b8038ccd2624f6dfca7ba0da400ef6c0fb6408270a8
1562088,outputs/maps/phase4/change_35c398f9121d46fd/sentinel_transition.tif,40a11946bfc74390b2ef4dcbb7d6703a30667d739cbf9b1089146a0fcf3ef32f
1531862,outputs/maps/phase4/change_35c398f9121d46fd/transition_agreement.tif,bf815b12b3fb1083e13a25b9397235025813f8938a04443007a9b2b4a0f36757
11021,outputs/maps/phase4/figures_d949463f0bd8c9b7/qgis_phase4_layer_index.json,401df41df117cbcd00f0d7e49362b0aa8cb3c092b0131442b13b29b127362daf
28674,outputs/provenance/phase1_full_8d5f4ff129b5394f04a7.json,089de1e2b11203e81149e5979e58c2c161acfce96219bc5a9fcf025ed78bf05a
9002,outputs/provenance/phase1_smoke_c51479276746d3396470.json,cd35c242631ece3078cf2f5c06297950db96c1307fddf12c8182bc56012408c5
20017,outputs/provenance/phase2_prepare_92cb8c621d93167e3e34.json,8006555e7275554d740b30fa9c42f43d62bf5dc307b126ea23815cf8f0e4e927
451,outputs/reports/phase4_software_verification_2026-11-25.txt,03d487f8526a6ed2aa4b9ccc2c3f1381b7c3c87d9bf423c67b1b7f46f5abb9ca
2323,scripts/phase4.py,faf167604aba4627783936b95a63e6f30754e7b951935055fea00cbe46088f7b
1294,scripts/phase4_software.ps1,9ff52acba58fcd72fb443423aada95d75ab8b1f503d3756c41c7eeed2a4b6580
80,src/bengaluru_gis/phase4/__init__.py,3ec0b4aa5b2622800d7c78161ee456dbc5d90c1170ef1c130a0e8e8a5cc8b83c
1828,src/bengaluru_gis/phase4/common.py,b19c4af87dafe33bbdc24d18f0e07d13839417727d458538e53b30cc2bc95e0d
19993,src/bengaluru_gis/phase4/core.py,82f48309cc2c7c23e4fbfe3d32b32fd7f8ac4dd1fa9d4f8c1e06c42366d25b45
16289,src/bengaluru_gis/phase4/figures.py,76d0574ad54211115498ac07e023b588e375b4c3ff21bf377a392b30624c550a
7735,src/bengaluru_gis/phase4/historical.py,b1bbd95a2afd1fb79c23ff7377581591cd948ee3afefdc193e96de103ad54072
17122,src/bengaluru_gis/phase4/integrity.py,9fa289694c3cabddeef2eb195b6406013405e6a2089308a759613cd996b058a5
47838,src/bengaluru_gis/phase4/reporting.py,666a08e4e39f45dd66874e238950514be25f3a79cf26e1def575badc53c4ee53
10522,src/bengaluru_gis/phase4/robustness.py,e27914b5d9cfc95742f43eb7b975433517fed8b2bc54703449ae0bcfd1543a5b
15039,src/bengaluru_gis/phase4/spatial.py,8d8b92f10da101c8bc5f7e52720e443315edcf809717f7214c595b1c4f1d8311
10697,src/bengaluru_gis/phase4/variants.py,8b59a31479f8f3c8bd694f0fc1fe7d06016c097b0ecb48ed29d8b0e8a039e2ac
24536,src/bengaluru_gis/phase4/verification.py,7444d19960af6b9c2a9ea5c744ada501bd079b05a7d5e2f022376acd5e06b95d
8475,tests/test_phase4.py,8d4f274e5db7bef0c4e420656ac19a2abe3013e9333c7e8e0a70eec4baf9b705
```

#### Published figures

| caption | path | sha256 |
| --- | --- | --- |
| Frozen 2019 AlphaEarth class mosaic. Class 0 is outside the supported area. | outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_2019.png | ed5d9e9f834e3b3641763c7b7d4ba73e51c4a97cc51874a7cdd14dddc785ed6c |
| Frozen 2024 AlphaEarth class mosaic. Class 0 is outside the supported area. | outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_2024.png | 090cbf7c7adbaf25308f925c49535caf75b9ed0e9847f6c97730ff0d702b5ff8 |
| All 16 predicted class transitions on A. C is used for numeric family comparisons. | outputs/figures/phase4/figures_d949463f0bd8c9b7/alphaearth_transitions.png | a4686b00c35d512b2e42e73a7d64020779dccff7d18cc89686e964a7e01ecddb |
| All 16 predicted class transitions on B. C is used for numeric family comparisons. | outputs/figures/phase4/figures_d949463f0bd8c9b7/sentinel_transitions.png | 13ca1b86ef297979500a23bd0f29f774bea429960a9393708d40858cccfbf185 |
| Blue denotes predicted gains. Orange denotes predicted losses. Panels use each family's temporal support. | outputs/figures/phase4/figures_d949463f0bd8c9b7/built_up_gains_losses.png | b6855f093a7fec0ad5bcda48b37907f3e05fc4dc7f80deecb1bd4e5cbee68ae6 |
| Six mutually exclusive agreement categories over the four-map intersection. | outputs/figures/phase4/figures_d949463f0bd8c9b7/change_agreement.png | 8516c6b3f18cbb41d87a98e5168b7702c5a6cdd0215709b945ae707b6f7494c3 |
| Threshold hotspots on the fixed grid. The figure displays descriptive concentrations and uses valid-area denominators. | outputs/figures/phase4/figures_d949463f0bd8c9b7/hotspots_500m.png | 6f7dbc4cd1a631a6078e521811fbe810501ef053b86071bae59f13841904b311 |
| Paired C matrices. Cell labels show km² and color uses a log-scaled display. | outputs/figures/phase4/figures_d949463f0bd8c9b7/transition_matrices.png | 34d63dcc5b0678724881f12d90a8d1897dc0348b9cb3dc157a5f66e7091bd338 |
| Predicted class areas for both families and years on Mask C. | outputs/figures/phase4/figures_d949463f0bd8c9b7/class_areas.png | ebdbd21bff4f10c5a2f2fb286f6fef53a062a13326fdbc97f28aaddd392843b0 |
| Clockwise UTM sectors from the polygon centroid, common support throughout. | outputs/figures/phase4/figures_d949463f0bd8c9b7/directional_profile.png | 0d384f6596cb3617b16199c573549b4263f9d597421e99bc2149a87aec1fd19a |
| Dated 210 m RGB windows from pinned Sentinel-2 scenes. Crosses identify the sampled 10 m centers. Dates and cloud metrics are retained in the source table. | outputs/figures/phase4/figures_d949463f0bd8c9b7/historical_context.png | fa6ed612083bbb945306a951c4b9f59a9f35bbfdd19868153cedb4da81f2ad02 |

## Decoded pixel audit sample

The deterministic sample includes common valid centers and excluded temporal support. All coordinates are frozen UTM meters. Values of −9999 are missing source scores. The standalone file has the integer matrix evidence and bounded raster rows. Full pixelwise verification requires the registered binary files.

```csv
row,col,x,y,ae19,ae24,s219,s224,ae19_score,ae24_score,s219_score,s224_score,mask_A,mask_B,mask_C,invalid_footprint,alphaearth_transition,alphaearth_gain,alphaearth_loss,alphaearth_change,sentinel_transition,sentinel_gain,sentinel_loss,sentinel_change,transition_agreement,gain_agreement,loss_agreement,class_disagreement_2019,class_disagreement_2024
317,1307,778075.0,1451825.0,2,1,2,2,0.68621426820755,0.6148595213890076,0.9444000124931335,0.6728706359863281,1,1,1,0,21,1,0,1,22,0,0,0,4,3,1,0,1
287,1474,779745.0,1452125.0,2,2,1,1,0.7635666728019714,0.487028568983078,0.8714666962623596,0.9818333387374878,1,1,1,0,22,0,0,0,11,0,0,0,6,1,1,1,1
333,1382,778825.0,1451665.0,2,2,2,2,0.9545999765396118,0.9789999723434448,0.9814000129699708,0.8986666798591614,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
459,1388,778885.0,1450405.0,1,1,1,1,0.9492619037628174,0.8794333338737488,0.9595666527748108,0.946228563785553,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
343,1590,780905.0,1451565.0,3,3,3,3,0.991333305835724,1.0,1.0,1.0,1,1,1,0,33,0,0,0,33,0,0,0,1,1,1,0,0
447,1666,781665.0,1450525.0,2,2,2,2,0.8896666765213013,0.8568547368049622,0.991100013256073,0.9993333220481871,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
212,1799,782995.0,1452875.0,2,2,2,2,0.8886666893959045,0.8158714175224304,0.8894333243370056,0.597083330154419,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
205,1789,782895.0,1452945.0,2,2,4,2,0.5394809246063232,0.8762238025665283,0.6169785857200623,0.7042666673660278,1,1,1,0,22,0,0,0,42,0,0,1,5,1,1,1,0
434,1527,780275.0,1450655.0,2,2,1,0,0.6263666749000549,0.6050999760627747,0.547252357006073,-9999.0,1,0,0,8,22,0,0,0,0,255,255,255,0,0,0,1,255
438,2069,785695.0,1450615.0,4,4,4,4,0.6737714409828186,0.5133333206176758,0.6918833255767822,0.4819428622722626,1,1,1,0,44,0,0,0,44,0,0,0,1,1,1,0,0
477,2112,786125.0,1450225.0,2,2,2,2,0.8453476428985596,0.8913190364837646,0.9782666563987732,0.943404734134674,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
396,2036,785365.0,1451035.0,1,4,1,4,0.5657095313072205,0.5322333574295044,0.8074333071708679,0.9246333241462708,1,1,1,0,14,0,1,1,14,0,1,1,2,1,2,0,0
459,2079,785795.0,1450405.0,2,2,2,2,0.9614333510398864,0.9860666394233704,0.6991000175476074,0.917900025844574,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
750,986,774865.0,1447495.0,2,4,1,2,0.3977976143360138,0.3693523705005646,0.5087190270423889,0.8672428727149963,1,1,1,0,24,0,0,1,12,0,1,1,3,1,4,1,1
981,643,771435.0,1445185.0,1,1,1,1,0.993333339691162,0.9238333106040956,0.7974143028259277,0.8253142833709717,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
842,834,773345.0,1446575.0,4,1,2,1,0.5782762169837952,0.4857166707515716,0.5401262044906616,0.6406381130218506,1,1,1,0,41,1,0,1,21,1,0,1,3,2,1,1,0
713,943,774435.0,1447865.0,2,4,2,1,0.8299000263214111,0.6384999752044678,0.8313999772071838,0.977733314037323,1,1,1,0,24,0,0,1,21,1,0,1,3,4,1,0,1
756,1360,778605.0,1447435.0,4,2,2,2,0.4788952469825744,0.7373095154762268,0.5917928814888,0.6826444268226624,1,1,1,0,42,0,0,1,22,0,0,0,4,1,1,1,0
905,1302,778025.0,1445945.0,2,3,2,3,0.8912333250045776,0.9877333045005798,0.6784666776657104,0.9959999918937684,1,1,1,0,23,0,0,1,23,0,0,1,2,1,1,0,0
796,1439,779395.0,1447035.0,2,2,2,2,0.7383999824523926,0.937833309173584,0.9533666372299194,0.9541333317756652,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
689,1216,777165.0,1448105.0,1,1,1,1,0.7627214193344116,0.9671666622161864,0.9556666612625122,0.7847809791564941,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
632,1213,777135.0,1448675.0,4,3,3,0,0.350561112165451,0.4411333203315735,0.5903666615486145,-9999.0,1,0,0,8,43,0,0,1,0,255,255,255,0,0,0,1,255
667,1948,784485.0,1448325.0,2,2,1,1,0.8407333493232727,0.4970166683197021,0.8150214552879333,0.5399468541145325,1,1,1,0,22,0,0,0,11,0,0,0,6,1,1,1,1
821,1767,782675.0,1446785.0,1,1,2,1,0.7354428768157959,0.7080000042915344,0.7819428443908691,0.4985238015651703,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
916,1769,782695.0,1445835.0,1,1,2,1,0.7766000032424927,0.8805333375930786,0.9107666611671448,0.7281333208084106,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
923,1786,782865.0,1445765.0,1,1,2,4,0.712152361869812,0.6780999898910522,0.7862333059310913,0.9588333368301392,1,1,1,0,11,0,0,0,24,0,0,1,5,1,1,1,1
509,1514,780145.0,1449905.0,1,1,2,0,0.5158761739730835,0.6298333406448364,0.8919761776924133,-9999.0,1,0,0,8,11,0,0,0,0,255,255,255,0,0,0,1,255
921,2363,788635.0,1445785.0,4,2,4,2,0.6933000087738037,0.8396333456039429,0.628173828125,0.6611047387123108,1,1,1,0,42,0,0,1,42,0,0,1,2,1,1,0,0
902,2282,787825.0,1445975.0,4,1,4,4,0.4891000092029571,0.7614333629608154,0.9993333220481871,0.7620975971221924,1,1,1,0,41,1,0,1,44,0,0,0,4,3,1,0,1
858,2008,785085.0,1446415.0,1,1,1,1,0.8440666794776917,0.989400029182434,0.9725333452224731,0.9587000012397766,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
778,2256,787565.0,1447215.0,2,2,2,2,0.50881427526474,0.876376211643219,0.548792839050293,0.847183346748352,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
978,2504,790045.0,1445215.0,2,2,2,2,0.5412476062774658,0.7733317613601685,0.4207499921321869,0.5052825212478638,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
926,2517,790175.0,1445735.0,1,1,1,1,0.856333315372467,0.9424333572387696,0.964299976825714,0.8817333579063416,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
933,2520,790205.0,1445665.0,1,1,1,2,0.8243969678878784,0.893833339214325,0.5530452132225037,0.7709166407585144,1,1,1,0,11,0,0,0,12,0,1,1,5,1,4,0,1
980,2505,790055.0,1445195.0,2,2,2,2,0.7463666796684265,0.8242428302764893,0.5451619029045105,0.4538706243038177,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1346,497,769975.0,1441535.0,1,1,1,1,0.951200008392334,0.979466676712036,0.970890462398529,0.9189666509628296,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1183,463,769635.0,1443165.0,4,2,4,1,0.5490261912345886,0.7799428701400757,0.494954764842987,0.7994809746742249,1,1,1,0,42,0,0,1,41,1,0,1,3,4,1,0,1
1351,465,769655.0,1441485.0,1,1,1,1,0.921500027179718,0.9835237860679626,0.8181333541870117,0.956433355808258,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1436,363,768635.0,1440635.0,2,1,2,1,0.9106666445732116,0.7133047580718994,0.5494475960731506,0.9126999974250792,1,1,1,0,21,1,0,1,21,1,0,1,2,2,1,0,0
1314,841,773415.0,1441855.0,1,1,2,1,0.8993650674819946,0.9606666564941406,0.7307857275009155,0.5805614590644836,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
1445,538,770385.0,1440545.0,1,1,1,4,0.9837999939918518,0.9581666588783264,0.5861762166023254,0.5207428336143494,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
1400,784,772845.0,1440995.0,1,1,1,1,0.7706000208854675,0.6313071250915527,0.4971309602260589,0.7483809590339661,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1240,999,774995.0,1442595.0,2,2,2,2,0.6929571628570557,0.8620285987854004,0.987766683101654,0.9752476215362548,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1287,1163,776635.0,1442125.0,2,2,2,2,0.8663333058357239,0.9631666541099548,0.9983333349227904,0.98580002784729,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1495,1467,779675.0,1440045.0,1,1,1,1,0.9854999780654908,0.9851666688919068,0.9112904667854308,0.6013000011444092,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1481,1144,776445.0,1440185.0,1,1,2,2,0.9293000102043152,0.9369094967842102,0.7921666502952576,0.527233362197876,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
1039,1425,779255.0,1444605.0,1,1,1,1,0.9824285507202148,0.943833351135254,0.9793333411216736,0.9823333621025084,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1372,1903,784035.0,1441275.0,1,1,4,1,0.917895257472992,0.8702380657196045,0.6904737949371338,0.5953428745269775,1,1,1,0,11,0,0,0,41,1,0,1,5,4,1,1,0
1130,1506,780065.0,1443695.0,2,2,2,2,0.9079999923706056,0.9973333477973938,0.9375,0.9497047662734984,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1336,1617,781175.0,1441635.0,1,1,1,1,0.7903698682785034,0.8848333358764648,0.9154571294784546,0.8338333368301392,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1399,1749,782495.0,1441005.0,2,2,2,2,0.5538904666900635,0.6998500227928162,0.994599997997284,0.9943000078201294,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1144,1593,780935.0,1443555.0,3,3,3,0,0.8743690252304077,0.986299991607666,0.9769999980926514,-9999.0,1,0,0,8,33,0,0,0,0,255,255,255,0,0,0,0,255
1076,2332,788325.0,1444235.0,2,2,2,2,0.9588666558265686,0.984000027179718,0.9791666865348816,0.9483333230018616,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1102,2497,789975.0,1443975.0,2,2,2,1,0.8499333262443542,0.9471619129180908,0.996999979019165,0.9459333419799804,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
1209,2306,788065.0,1442905.0,1,1,1,4,0.9137619137763976,0.9637666940689088,0.7076285481452942,0.4941476285457611,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
1417,2089,785895.0,1440825.0,1,1,1,1,1.0,0.9963333606719972,0.9050238132476808,0.8777190446853638,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1253,2348,788485.0,1442465.0,4,3,1,0,0.5620856881141663,0.6826666593551636,0.7074095010757446,-9999.0,1,0,0,8,43,0,0,1,0,255,255,255,0,0,0,1,255
1408,2726,792265.0,1440915.0,1,1,1,1,0.7884952425956726,0.746999979019165,0.92525714635849,0.9526666402816772,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1291,2699,791995.0,1442085.0,1,1,1,1,0.992799997329712,0.9761666655540466,0.9779000282287598,0.8671237826347351,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1306,2650,791505.0,1441935.0,1,1,1,2,0.8439666628837585,0.7624238133430481,0.8151285648345947,0.7447381019592285,1,1,1,0,11,0,0,0,12,0,1,1,5,1,4,0,1
1485,2685,791855.0,1440145.0,2,2,2,2,0.9423999786376952,0.962149977684021,0.995133340358734,0.9838666915893556,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1397,3060,795605.0,1441025.0,2,2,2,2,0.8947499990463257,0.9164651036262512,0.9702000021934508,0.6866976022720337,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1484,3086,795865.0,1440155.0,2,2,2,2,0.9320666790008544,0.699483335018158,0.7533000111579895,0.6055238246917725,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1391,3040,795405.0,1441085.0,4,1,4,1,0.5652238130569458,0.875,0.9898333549499512,0.7095500230789185,1,1,1,0,41,1,0,1,41,1,0,1,2,2,1,0,0
1291,3009,795095.0,1442085.0,1,1,1,1,0.7004802823066711,0.8303333520889282,0.6969904899597168,0.8766666650772095,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1496,3578,800785.0,1440035.0,2,2,1,1,0.6498476266860962,0.6692222356796265,0.5033904910087585,0.7429428696632385,1,1,1,0,22,0,0,0,11,0,0,0,6,1,1,1,1
1454,3557,800575.0,1440455.0,2,1,1,1,0.4762000143527984,0.6122738122940063,0.6480452418327332,0.8080333471298218,1,1,1,0,21,1,0,1,11,0,0,0,4,3,1,1,0
1455,3576,800765.0,1440445.0,2,2,2,1,0.8210809230804443,0.8658190369606018,0.5713381171226501,0.8934999704360962,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
1499,3570,800705.0,1440005.0,2,2,1,1,0.5956143140792847,0.4903984069824219,0.5265190601348877,0.6854801774024963,1,1,1,0,22,0,0,0,11,0,0,0,6,1,1,1,1
1614,485,769855.0,1438855.0,1,1,1,1,0.9723333120346068,0.99673330783844,0.8642476201057434,0.9603095054626464,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1535,338,768385.0,1439645.0,1,1,2,4,0.5621428489685059,0.7577666640281677,0.8287380933761597,0.6925380825996399,1,1,1,0,11,0,0,0,24,0,0,1,5,1,1,1,1
1521,360,768605.0,1439785.0,1,1,2,1,0.8081333041191101,0.9568333625793456,0.5410809516906738,0.8101666569709778,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
1689,443,769435.0,1438105.0,4,4,1,4,0.7948030233383179,0.821740448474884,0.5254999995231628,0.9919999837875366,1,1,1,0,44,0,0,0,14,0,1,1,5,1,4,1,0
1959,959,774595.0,1435405.0,1,1,1,1,0.7860698699951172,0.880299985408783,0.9653571248054504,0.800514280796051,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1737,742,772425.0,1437625.0,1,1,1,1,0.7923969626426697,0.7612333297729492,0.8303190469741821,0.9319000244140624,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1813,883,773835.0,1436865.0,1,1,1,1,0.968833327293396,0.9680333137512208,0.6103666424751282,0.9069333076477052,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1997,606,771065.0,1435025.0,1,1,1,1,0.8788333535194397,0.7803523540496826,0.9860000014305116,0.9651666879653932,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1978,822,773225.0,1435215.0,1,1,0,1,0.6951761841773987,0.8575714230537415,-9999.0,0.9627000093460084,1,0,0,4,11,0,0,0,0,255,255,255,0,0,0,255,0
1770,1428,779285.0,1437295.0,1,1,1,1,0.9783666729927064,0.9232000112533568,0.8997666835784912,0.978861927986145,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1723,1312,778125.0,1437765.0,1,1,1,1,0.8241888880729675,0.8991333246231079,0.8127920627593994,0.8460476398468018,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1974,1418,779185.0,1435255.0,1,1,1,1,0.8952333331108093,0.9646666646003724,0.5739619135856628,0.7829952239990234,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1802,1364,778645.0,1436975.0,1,1,1,1,0.7508841156959534,0.8982333540916443,0.5791524052619934,0.5302090644836426,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1526,1226,777265.0,1439735.0,1,1,1,0,0.4352428615093231,0.5594666600227356,0.474314272403717,-9999.0,1,0,0,8,11,0,0,0,0,255,255,255,0,0,0,0,255
1874,1786,782865.0,1436255.0,1,2,2,2,0.7105761766433716,0.5809785723686218,0.9674000144004822,0.9318666458129884,1,1,1,0,12,0,1,1,22,0,0,0,4,1,3,1,0
1875,1529,780295.0,1436245.0,1,1,2,1,0.8638666868209839,0.8136333227157593,0.6611047387123108,0.8198047876358032,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
1546,1547,780475.0,1439535.0,4,4,4,1,0.5250333547592163,0.7415523529052734,0.9959999918937684,0.5045801401138306,1,1,1,0,44,0,0,0,41,1,0,1,5,4,1,0,1
1913,1745,782455.0,1435865.0,1,1,1,1,0.8580222129821777,0.9531999826431274,0.9261000156402588,0.7289666533470154,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1847,1948,784485.0,1436525.0,2,4,0,1,0.3969071507453918,0.2800999879837036,-9999.0,0.8422999978065491,1,0,0,4,24,0,0,1,0,255,255,255,0,0,0,255,1
1680,2009,785095.0,1438195.0,1,1,1,1,0.9706000089645386,0.9900000095367432,0.7468777894973755,0.8398428559303284,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1653,2202,787025.0,1438465.0,2,2,2,2,0.9591666460037231,0.9950000047683716,0.93519526720047,0.9573337435722352,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1569,2423,789235.0,1439305.0,1,1,1,2,0.7731969952583313,0.5611428618431091,0.6646285653114319,0.93223375082016,1,1,1,0,11,0,0,0,12,0,1,1,5,1,4,0,1
1918,2214,787145.0,1435815.0,1,1,2,2,0.8854809403419495,0.9661666750907898,0.6916095018386841,0.5001909136772156,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
1710,2602,791025.0,1437895.0,1,1,2,1,0.9955333471298218,0.987666666507721,0.6391524076461792,0.9741666913032532,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
1567,2677,791775.0,1439325.0,2,2,2,2,0.962166666984558,0.9917666912078856,0.9415952563285828,0.9976666569709778,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
1646,2678,791785.0,1438535.0,1,1,1,1,0.6222142577171326,0.9903333187103271,0.7837666869163513,0.9051856994628906,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1514,2553,790535.0,1439855.0,1,1,1,1,0.9836952090263368,0.9244666695594788,0.9729999899864196,0.5503809452056885,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1614,2822,793225.0,1438855.0,3,3,3,0,0.980400025844574,0.967199981212616,0.996999979019165,-9999.0,1,0,0,8,33,0,0,0,0,255,255,255,0,0,0,0,255
1926,3069,795695.0,1435735.0,1,1,1,2,0.9218809604644777,0.8568666577339172,0.5301952362060547,0.6706857085227966,1,1,1,0,11,0,0,0,12,0,1,1,5,1,4,0,1
1518,3139,796395.0,1439815.0,1,1,4,1,0.7318333387374878,0.7860381007194519,0.5946238040924072,0.9134952425956726,1,1,1,0,11,0,0,0,41,1,0,1,5,4,1,1,0
1763,3216,797165.0,1437365.0,4,1,1,1,0.5765714049339294,0.6913333535194397,0.6528666615486145,0.9070523977279664,1,1,1,0,41,1,0,1,11,0,0,0,4,3,1,1,0
1868,3173,796735.0,1436315.0,1,1,1,4,0.865933358669281,0.9132999777793884,0.8225333094596863,0.5130000114440918,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
1652,3540,800405.0,1438475.0,2,2,2,1,0.8744333386421204,0.9330000281333924,0.8614000082015991,0.6292952299118042,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
1692,3513,800135.0,1438075.0,1,1,1,1,0.9436166882514954,0.964033305644989,0.9781333208084106,0.9874333143234252,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
1802,3527,800275.0,1436975.0,1,4,4,1,0.6335999965667725,0.6679690480232239,0.6567285656929016,0.5242428779602051,1,1,1,0,14,0,1,1,41,1,0,1,3,4,3,1,1
1987,3659,801595.0,1435125.0,2,2,2,2,0.9660000205039978,0.8746333122253418,0.9397618770599364,0.8382999897003174,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2267,495,769955.0,1432325.0,1,1,1,1,0.944166660308838,0.7979666590690613,0.8220238089561462,0.938880980014801,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2486,491,769915.0,1430135.0,1,1,1,1,0.9990000128746032,0.9765666723251344,0.8928142786026001,0.9222000241279602,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2028,455,769555.0,1434715.0,1,1,2,2,0.9336000084877014,0.9699000120162964,0.5374000072479248,0.8245166540145874,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
2067,337,768375.0,1434325.0,1,1,2,1,0.8183000087738037,0.9572666883468628,0.8948000073432922,0.8658000230789185,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
2382,791,772915.0,1431175.0,1,1,1,1,0.9693333506584167,0.9900000095367432,0.9886666536331176,0.9786333441734314,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2216,665,771655.0,1432835.0,2,2,2,2,0.9356833100318908,0.973200023174286,0.8752381205558777,0.9497623443603516,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2304,946,774465.0,1431955.0,1,1,4,4,0.7936636209487915,0.934333324432373,0.9141047596931458,0.6186761856079102,1,1,1,0,11,0,0,0,44,0,0,0,6,1,1,1,1
2448,919,774195.0,1430515.0,4,1,1,1,0.4982999861240387,0.5038118958473206,0.5674285888671875,0.9152523875236512,1,1,1,0,41,1,0,1,11,0,0,0,4,3,1,1,0
2323,858,773585.0,1431765.0,2,3,1,0,0.5820237994194031,0.9054666757583618,0.8638380765914917,-9999.0,1,0,0,8,23,0,0,1,0,255,255,255,0,0,0,1,255
2156,1478,779785.0,1433435.0,1,1,1,1,0.9184619188308716,0.9473094940185548,0.6229976415634155,0.7096047401428223,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2480,1349,778495.0,1430195.0,1,1,2,2,0.5638031959533691,0.7373999953269958,0.9976666569709778,0.9898333549499512,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
2337,1012,775125.0,1431625.0,1,1,1,1,0.9348000288009644,0.9591095447540284,0.9527238011360168,0.9601190686225892,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2147,1301,778015.0,1433525.0,1,1,1,1,0.8649333119392395,0.9441094994544984,0.8473666906356812,0.7437142729759216,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2384,1469,779695.0,1431155.0,2,2,0,2,0.4974190592765808,0.3785333335399627,-9999.0,0.6668523550033569,1,0,0,4,22,0,0,0,0,255,255,255,0,0,0,255,0
2304,1910,784105.0,1431955.0,1,1,1,4,0.9903809428215028,0.9659000039100648,0.5259190201759338,0.5362499952316284,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
2208,1521,780215.0,1432915.0,2,2,2,2,0.8687666654586792,0.8710428476333618,0.9971666932106018,0.9990000128746032,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2467,1539,780395.0,1430325.0,1,1,1,1,0.9707000255584716,0.9803000092506408,0.9053905010223388,0.823023796081543,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2063,1714,782145.0,1434365.0,1,1,2,2,0.4108571410179138,0.5783571600914001,0.4410619139671325,0.4364618957042694,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
2254,1532,780325.0,1432455.0,2,3,0,0,0.4224690496921539,0.4625333249568939,-9999.0,-9999.0,1,0,0,12,23,0,0,1,0,255,255,255,0,0,0,255,255
2499,2190,786905.0,1430005.0,3,3,3,0,0.8996999859809875,0.9757000207901,0.99099999666214,-9999.0,1,0,0,8,33,0,0,0,0,255,255,255,0,0,0,0,255
2293,2160,786605.0,1432065.0,2,2,2,2,0.9365333318710328,0.8978333473205566,0.9657999873161316,0.9884999990463256,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2336,2286,787865.0,1431635.0,2,2,2,2,0.9926666617393494,0.9801666736602784,0.9853333234786988,0.9568714499473572,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2497,2179,786795.0,1430025.0,3,3,3,3,0.9950000047683716,1.0,1.0,1.0,1,1,1,0,33,0,0,0,33,0,0,0,1,1,1,0,0
2499,2190,786905.0,1430005.0,3,3,3,0,0.8996999859809875,0.9757000207901,0.99099999666214,-9999.0,1,0,0,8,33,0,0,0,0,255,255,255,0,0,0,0,255
2256,2634,791345.0,1432435.0,2,2,2,1,0.9276999831199646,0.942033350467682,0.722599983215332,0.7086166739463806,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
2367,2536,790365.0,1431325.0,2,2,3,2,0.4295404851436615,0.8017023801803589,1.0,0.6237194538116455,1,1,1,0,22,0,0,0,32,0,0,1,5,1,1,1,0
2156,2725,792255.0,1433435.0,1,1,1,1,0.9934333562850952,0.8025237917900085,0.6968476176261902,0.6353238224983215,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2252,2843,793435.0,1432475.0,4,4,4,4,0.9780666828155518,0.3824785649776459,1.0,0.5433095097541809,1,1,1,0,44,0,0,0,44,0,0,0,1,1,1,0,0
2346,3289,797895.0,1431535.0,1,1,2,4,0.5969303250312805,0.7387666702270508,0.8479999899864197,0.6645333170890808,1,1,1,0,11,0,0,0,24,0,0,1,5,1,1,1,1
2269,3297,797975.0,1432305.0,1,1,1,4,0.965328574180603,0.9048333168029784,0.6648856997489929,0.6902381181716919,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
2148,3285,797855.0,1433515.0,2,4,2,4,0.9212904572486876,0.8121166825294495,0.6143666505813599,0.981333315372467,1,1,1,0,24,0,0,1,24,0,0,1,2,1,1,0,0
2186,3306,798065.0,1433135.0,2,1,2,1,0.6649333238601685,0.5211976170539856,0.8283761739730835,0.6614857316017151,1,1,1,0,21,1,0,1,21,1,0,1,2,2,1,0,0
2050,3541,800415.0,1434495.0,2,2,2,2,0.9726999998092652,0.98416668176651,0.8733833432197571,0.9034833312034608,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2369,3507,800075.0,1431305.0,1,2,2,2,0.3618761897087097,0.6342222094535828,0.7909333109855652,0.6523944735527039,1,1,1,0,12,0,1,1,22,0,0,0,4,1,3,1,0
2046,3540,800405.0,1434535.0,2,2,2,1,0.9490333199501038,0.9608333110809326,0.98253333568573,0.7440094947814941,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
2333,3500,800005.0,1431665.0,4,1,2,1,0.462071418762207,0.5217690467834473,0.5983523726463318,0.6502428650856018,1,1,1,0,41,1,0,1,21,1,0,1,3,2,1,1,0
2772,420,769205.0,1427275.0,2,1,2,1,0.7630952596664429,0.8080000281333923,0.9402666687965392,0.9438238143920898,1,1,1,0,21,1,0,1,21,1,0,1,2,2,1,0,0
2792,410,769105.0,1427075.0,2,2,2,2,0.9916666746139526,0.9415000081062316,0.9725666642189026,0.8347571492195129,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2710,315,768155.0,1427895.0,1,1,1,1,0.5413143038749695,0.5867523550987244,0.7991714477539062,0.789816677570343,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2622,469,769695.0,1428775.0,1,1,1,1,0.990666687488556,0.966866672039032,0.8580666780471802,0.7398666739463806,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2698,417,769175.0,1428015.0,2,2,2,0,0.7206904888153076,0.4930095374584198,0.9986666440963744,-9999.0,1,0,0,8,22,0,0,0,0,255,255,255,0,0,0,0,255
2907,853,773535.0,1425925.0,2,2,2,2,0.8552333116531372,0.8894333243370056,0.9736666679382324,0.8593666553497314,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2793,573,770735.0,1427065.0,1,1,1,1,0.6993333101272583,0.694100022315979,0.5021619200706482,0.8219976425170898,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2796,587,770875.0,1427035.0,1,1,4,1,0.732330322265625,0.945033311843872,0.5426904559135437,0.7835524082183838,1,1,1,0,11,0,0,0,41,1,0,1,5,4,1,1,0
2929,681,771815.0,1425705.0,2,2,1,2,0.5880380868911743,0.8624952435493469,0.7071428298950195,0.747780978679657,1,1,1,0,22,0,0,0,12,0,1,1,5,1,4,1,0
2895,1484,779845.0,1426045.0,1,1,1,1,0.91430002450943,0.831333339214325,0.9105666875839232,0.9724952578544616,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2952,1399,778995.0,1425475.0,1,1,1,1,0.985014259815216,0.9100666642189026,0.6621524095535278,0.6474142670631409,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2651,1282,777825.0,1428485.0,1,1,1,1,0.7267928719520569,0.6069856882095337,0.9959999918937684,0.61275714635849,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2687,1495,779955.0,1428125.0,1,1,1,1,0.9950000047683716,0.9900000095367432,0.6295976042747498,0.8299000263214111,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2783,1222,777225.0,1427165.0,2,3,0,2,0.4172238111495971,0.3303000032901764,-9999.0,0.6503409147262573,1,0,0,4,23,0,0,1,0,255,255,255,0,0,0,255,1
2736,1674,781745.0,1427635.0,1,1,2,2,0.8547809720039368,0.8033666610717773,0.756928563117981,0.508821427822113,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
2604,1979,784795.0,1428955.0,1,1,1,1,0.875333309173584,0.9649761915206908,0.9298333525657654,0.9730619192123412,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2797,1520,780205.0,1427025.0,1,1,4,4,0.954795241355896,0.9060999751091005,0.5839571356773376,0.50050950050354,1,1,1,0,11,0,0,0,44,0,0,0,6,1,1,1,1
2502,1715,782155.0,1429975.0,1,1,1,1,0.8261095285415649,0.7782666683197021,0.6653666496276855,0.7303476333618164,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2979,2219,787195.0,1425205.0,1,1,1,1,0.8387238383293152,0.8603333234786987,0.494780957698822,0.5696233510971069,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2865,2021,785215.0,1426345.0,1,1,1,1,0.8899952173233032,0.947933316230774,0.960433304309845,0.9771190285682678,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2772,2012,785125.0,1427275.0,1,1,4,4,0.8697222471237183,0.9163333177566528,0.6664738059043884,0.597519040107727,1,1,1,0,11,0,0,0,44,0,0,0,6,1,1,1,1
2698,2247,787475.0,1428015.0,1,1,4,1,0.8426952362060547,0.8271666765213013,0.5806761980056763,0.5354452133178711,1,1,1,0,11,0,0,0,41,1,0,1,5,4,1,1,0
2548,2419,789195.0,1429515.0,3,3,0,0,0.6706166863441467,0.7717999815940857,-9999.0,-9999.0,1,0,0,12,33,0,0,0,0,255,255,255,0,0,0,255,255
2556,2811,793115.0,1429435.0,2,2,2,2,0.9883999824523926,0.9937333464622498,0.8849999904632568,0.8874333500862122,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2606,2606,791065.0,1428935.0,1,1,1,1,0.984666645526886,0.9700999855995178,0.880390465259552,0.9328238368034364,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2664,2567,790675.0,1428355.0,1,1,1,1,0.9796666502952576,0.984666645526886,0.8758381009101868,0.8644857406616211,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2650,2576,790765.0,1428495.0,1,1,1,1,0.996999979019165,0.9815000295639038,0.9588666558265686,0.9760000109672546,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
2767,2500,790005.0,1427325.0,1,1,2,0,0.5229493379592896,0.628166675567627,0.4595952332019806,-9999.0,1,0,0,8,11,0,0,0,0,255,255,255,0,0,0,1,255
2534,3039,795395.0,1429655.0,2,2,2,1,0.9890000224113464,0.9154666662216188,0.990666687488556,0.8098999857902527,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
2583,3020,795205.0,1429165.0,2,3,2,3,0.6493380665779114,0.9983333349227904,0.5940428376197815,1.0,1,1,1,0,23,0,0,1,23,0,0,1,2,1,1,0,0
2529,3179,796795.0,1429705.0,1,1,1,2,0.859000027179718,0.7508714199066162,0.4968666732311249,0.4684610962867737,1,1,1,0,11,0,0,0,12,0,1,1,5,1,4,0,1
2527,3234,797345.0,1429725.0,2,2,2,2,0.9916666746139526,0.9621428847312928,0.9850000143051147,0.5662333369255066,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
2574,3030,795305.0,1429255.0,2,3,2,0,0.8565333485603333,0.61439049243927,0.9667666554450988,-9999.0,1,0,0,8,23,0,0,1,0,255,255,255,0,0,0,0,255
3062,458,769585.0,1424375.0,2,2,2,3,0.5817738175392151,0.4488666653633117,0.5368333458900452,0.6340000033378601,1,1,1,0,22,0,0,0,23,0,0,1,5,1,1,0,1
3007,492,769925.0,1424925.0,2,1,2,2,0.915000021457672,0.5526690483093262,0.9919999837875366,0.8481623530387878,1,1,1,0,21,1,0,1,22,0,0,0,4,3,1,0,1
3045,442,769425.0,1424545.0,2,2,1,1,0.883821427822113,0.7524619102478027,0.5572428703308105,0.8104000091552734,1,1,1,0,22,0,0,0,11,0,0,0,6,1,1,1,1
3045,499,769995.0,1424545.0,2,2,2,2,0.815847635269165,0.934599995613098,0.7302428483963013,0.6851523518562317,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
3005,870,773705.0,1424945.0,2,2,2,2,0.915499985218048,0.8780166506767273,0.9909762144088744,0.9496714472770692,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
3019,561,770615.0,1424805.0,2,2,2,1,0.7871000170707703,0.7231285572052002,0.5321833491325378,0.9473809599876404,1,1,1,0,22,0,0,0,21,1,0,1,5,4,1,0,1
3055,985,774855.0,1424445.0,1,1,1,1,0.9940999746322632,0.9831904768943788,0.8635904788970947,0.9125666618347168,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3031,534,770345.0,1424685.0,4,2,1,4,0.5928333401679993,0.4788095355033874,0.5097619295120239,0.5096428394317627,1,1,1,0,42,0,0,1,14,0,1,1,3,1,4,1,1
3245,1224,777245.0,1422545.0,2,2,2,2,0.9866666793823242,0.4678285717964172,0.9941666722297668,0.823104739189148,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
3085,1042,775425.0,1424145.0,1,1,1,1,0.9853333234786988,0.9858333468437196,0.896133303642273,0.5194143056869507,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3322,1446,779465.0,1421775.0,2,2,2,2,0.5166333317756653,0.6201833486557007,0.854033350944519,0.813619077205658,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
3030,1399,778995.0,1424695.0,1,1,1,1,0.9589666724205016,0.9559999704360962,0.9943333268165588,0.9592809677124025,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3355,1311,778115.0,1421445.0,3,2,0,4,0.824316680431366,0.3982222080230713,-9999.0,0.6552666425704956,1,0,0,4,32,0,0,1,0,255,255,255,0,0,0,255,1
3045,1687,781875.0,1424545.0,2,1,2,2,0.5184000134468079,0.5524190664291382,0.8652999997138977,0.8597928285598755,1,1,1,0,21,1,0,1,22,0,0,0,4,3,1,0,1
3017,1799,782995.0,1424825.0,1,1,1,4,0.8762333393096924,0.6388499736785889,0.9574333429336548,0.5908428430557251,1,1,1,0,11,0,0,0,14,0,1,1,5,1,4,0,1
3093,1667,781675.0,1424065.0,1,1,2,2,0.5450666546821594,0.7854571342468262,0.9683333039283752,0.8967928290367126,1,1,1,0,11,0,0,0,22,0,0,0,6,1,1,1,1
3349,1508,780085.0,1421505.0,1,1,2,1,0.8745999932289124,0.9695333242416382,0.6042666435241699,0.7480000257492065,1,1,1,0,11,0,0,0,21,1,0,1,5,4,1,1,0
3260,1634,781345.0,1422395.0,2,1,2,0,0.5166095495223999,0.3494261801242828,0.8664000034332275,-9999.0,1,0,0,8,21,1,0,1,0,255,255,255,0,0,0,0,255
3081,2244,787445.0,1424185.0,2,2,2,2,0.928333342075348,0.9699000120162964,0.9587952494621276,0.9028333425521852,1,1,1,0,22,0,0,0,22,0,0,0,1,1,1,0,0
3017,2143,786435.0,1424825.0,1,1,1,1,0.9829333424568176,0.9890000224113464,0.9630666375160216,0.9957333207130432,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3004,2417,789175.0,1424955.0,2,4,2,4,0.4278999865055084,0.7074095010757446,0.9291666746139526,0.968666672706604,1,1,1,0,24,0,0,1,24,0,0,1,2,1,1,0,0
3040,2142,786425.0,1424595.0,1,1,1,1,0.8441388607025146,0.9235000014305116,0.9050047397613524,0.6843095421791077,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3084,2260,787605.0,1424155.0,2,3,1,0,0.7707047462463379,0.9506999850273132,0.9288833141326904,-9999.0,1,0,0,8,23,0,0,1,0,255,255,255,0,0,0,1,255
3038,2520,790205.0,1424615.0,1,1,1,1,0.5817999839782715,0.5667333602905273,0.8568285703659058,0.706680953502655,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3080,2503,790035.0,1424195.0,2,1,1,1,0.5682333111763,0.6429333090782166,0.7636380791664124,0.9360238313674928,1,1,1,0,21,1,0,1,11,0,0,0,4,3,1,1,0
3087,2506,790065.0,1424125.0,1,1,1,1,0.5534666776657104,0.5190356969833374,0.8579047322273254,0.8507142663002014,1,1,1,0,11,0,0,0,11,0,0,0,1,1,1,0,0
3016,2505,790055.0,1424835.0,2,1,1,2,0.4660333395004272,0.4711571335792541,0.4315190613269806,0.6253666877746582,1,1,1,0,21,1,0,1,12,0,1,1,3,3,4,1,1
```

## Algorithm excerpts

```python
def populations(values):
    a0, a1, s0, s1 = values
    a = (a0 > 0) & (a1 > 0)
    b = (s0 > 0) & (s1 > 0)
    return {"A": a, "B": b, "C": a & b}
```

```python
def encode(old, new, mask):
    return np.where(mask, 10 * old + new, 0).astype("uint8")
```

```python
def histogram(codes):
    return np.bincount(codes.ravel(), minlength=45)[list(CODES)].reshape(4, 4).astype("int64")
```

```python
def joint_categories(left, right, mask):
    l_change = left // 10 != left % 10
    r_change = right // 10 != right % 10
    same = left == right
    code = np.select(
        [
            ~l_change & ~r_change & same,
            l_change & r_change & same,
            l_change & r_change & ~same,
            l_change & ~r_change,
            ~l_change & r_change,
            ~l_change & ~r_change & ~same,
        ],
        [1, 2, 3, 4, 5, 6],
        default=0,
    )
    if not np.all(code[mask] > 0):
        raise ValueError("Incomplete joint transition state")
    return np.where(mask, code, 0).astype("uint8")
```

```python
def overlap(counts):
    both = int(counts[2])
    a = int(counts[3])
    b = int(counts[4])
    union = both + a + b
    return {
        "intersection": both,
        "union": union,
        "alphaearth_only": a,
        "sentinel_only": b,
        "neither": int(counts[1]),
        "iou": both / union if union else None,
        "dice": 2 * both / (2 * both + a + b) if union else None,
    }
```

```python
def sector(x, y, cx, cy):
    azimuth = np.degrees(np.arctan2(x - cx, y - cy))
    return (np.floor((azimuth + 22.5) / 45).astype("int32") % 8).astype("uint8")
```

```python
def components(mask):
    labels, n = label(mask, structure=generate_binary_structure(2, 1), output=np.int32)
    counts = np.bincount(labels.ravel(), minlength=n + 1)
    counts[0] = 0
    return labels, counts
```

```python
def reference_counts(old, new, allowed):
    """Explicit bounded scalar counts, separate from raster histogram logic."""
    counts = [[0] * 4 for _ in range(4)]
    for a, b, use in zip(old, new, allowed, strict=True):
        if use and 1 <= a <= 4 and 1 <= b <= 4:
            counts[a - 1][b - 1] += 1
    return counts
```

```python
def reference_pixel(a, b, c, d, inside):
    """Scalar truth table, including unsupported epochs and six categorical states."""
    result = {}
    a_ok = a in (1, 2, 3, 4) and b in (1, 2, 3, 4)
    b_ok = c in (1, 2, 3, 4) and d in (1, 2, 3, 4)
    pair = a_ok and b_ok
    result.update(
        mask_A=int(a_ok) if inside else 255,
        mask_B=int(b_ok) if inside else 255,
        mask_C=int(pair) if inside else 255,
        invalid_footprint=sum(
            weight for x, weight in zip((a, b, c, d), (1, 2, 4, 8), strict=True) if x == 0
        )
        if inside
        else 255,
    )
    for f, x, y, supported in (("alphaearth", a, b, a_ok), ("sentinel", c, d, b_ok)):
        result[f + "_transition"] = int(str(x) + str(y)) if supported else 0
        result[f + "_gain"] = int(x > 1 and y == 1) if supported else 255
        result[f + "_loss"] = int(x == 1 and y > 1) if supported else 255
        result[f + "_change"] = int(x != y) if supported else 255
    category = 0
    if pair:
        if a == b and c == d:
            category = 1 if a == c else 6
        elif a != b and c != d:
            category = 2 if a == c and b == d else 3
        else:
            category = 4 if a != b else 5
    result["transition_agreement"] = category
    for event in ("gain", "loss"):
        selected = (result["alphaearth_" + event], result["sentinel_" + event])
        result[event + "_agreement"] = (
            {(0, 0): 1, (1, 1): 2, (1, 0): 3, (0, 1): 4}[selected] if pair else 0
        )
    result["class_disagreement_2019"] = int(a != c) if a and c else 255
    result["class_disagreement_2024"] = int(b != d) if b and d else 255
    return result
```

## Regression-test evidence

```text
.\.venv\Scripts\python.exe -m pytest -q
........................................................................ [ 67%]
..................................                                       [100%]
106 passed in 12.82s
Exit code: 0

.\.venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
Exit code: 0

.\.venv\Scripts\python.exe -m ruff format --check src tests scripts
100 files already formatted
Exit code: 0
```

## Deviations and corrections

The preliminary local spatial runner needed an explicit project root. The first figure run wrote provisional PNGs but stopped at an unregistered layer-index filename. The corrected renderer generates the index directly from verified raster specifications and registered paths. The first consolidated writer run caught a variable name collision before publication. The final manifest includes only the successful figure run. These corrections left the frozen Phase 3 maps and models intact. Publication plots use the already installed base Python Matplotlib with the project environment’s numeric/GIS libraries. Other methodological choices are versioned in the frozen Phase 4 configuration. No additional seasonal imagery was used to construct a fresh citywide change estimate.

#### Paired score strata and transitions

```csv
family,population,stratum,source_code,destination_code,pixels
alphaearth,own,low,1,1,154987
alphaearth,own,low,1,2,49794
alphaearth,own,low,1,3,223
alphaearth,own,low,1,4,39914
alphaearth,own,low,2,1,99367
alphaearth,own,low,2,2,132324
alphaearth,own,low,2,3,14071
alphaearth,own,low,2,4,45590
alphaearth,own,low,3,1,221
alphaearth,own,low,3,2,6310
alphaearth,own,low,3,3,8750
alphaearth,own,low,3,4,875
alphaearth,own,low,4,1,52158
alphaearth,own,low,4,2,35398
alphaearth,own,low,4,3,3693
alphaearth,own,low,4,4,46136
alphaearth,common,low,1,1,154930
alphaearth,common,low,1,2,49758
alphaearth,common,low,1,3,207
alphaearth,common,low,1,4,39910
alphaearth,common,low,2,1,99280
alphaearth,common,low,2,2,132066
alphaearth,common,low,2,3,13816
alphaearth,common,low,2,4,45565
alphaearth,common,low,3,1,201
alphaearth,common,low,3,2,6293
alphaearth,common,low,3,3,8579
alphaearth,common,low,3,4,867
alphaearth,common,low,4,1,52153
alphaearth,common,low,4,2,35386
alphaearth,common,low,4,3,3630
alphaearth,common,low,4,4,46113
alphaearth,own,intermediate,1,1,812667
alphaearth,own,intermediate,1,2,76298
alphaearth,own,intermediate,1,3,12
alphaearth,own,intermediate,1,4,83281
alphaearth,own,intermediate,2,1,147662
alphaearth,own,intermediate,2,2,374503
alphaearth,own,intermediate,2,3,6647
alphaearth,own,intermediate,2,4,44760
alphaearth,own,intermediate,3,1,6
alphaearth,own,intermediate,3,2,4486
alphaearth,own,intermediate,3,3,7293
alphaearth,own,intermediate,3,4,28
alphaearth,own,intermediate,4,1,48004
alphaearth,own,intermediate,4,2,27940
alphaearth,own,intermediate,4,3,6032
alphaearth,own,intermediate,4,4,69410
alphaearth,common,intermediate,1,1,812628
alphaearth,common,intermediate,1,2,76295
alphaearth,common,intermediate,1,3,11
alphaearth,common,intermediate,1,4,83279
alphaearth,common,intermediate,2,1,147641
alphaearth,common,intermediate,2,2,374287
alphaearth,common,intermediate,2,3,6510
alphaearth,common,intermediate,2,4,44760
alphaearth,common,intermediate,3,1,0
alphaearth,common,intermediate,3,2,4484
alphaearth,common,intermediate,3,3,7111
alphaearth,common,intermediate,3,4,19
alphaearth,common,intermediate,4,1,48004
alphaearth,common,intermediate,4,2,27939
alphaearth,common,intermediate,4,3,6004
alphaearth,common,intermediate,4,4,69402
alphaearth,own,high,1,1,3668606
alphaearth,own,high,1,2,5189
alphaearth,own,high,1,3,0
alphaearth,own,high,1,4,3295
alphaearth,own,high,2,1,27521
alphaearth,own,high,2,2,895368
alphaearth,own,high,2,3,6767
alphaearth,own,high,2,4,17112
alphaearth,own,high,3,1,0
alphaearth,own,high,3,2,3130
alphaearth,own,high,3,3,46409
alphaearth,own,high,3,4,12
alphaearth,own,high,4,1,5885
alphaearth,own,high,4,2,8557
alphaearth,own,high,4,3,1449
alphaearth,own,high,4,4,27843
alphaearth,common,high,1,1,3668604
alphaearth,common,high,1,2,5189
alphaearth,common,high,1,3,0
alphaearth,common,high,1,4,3295
alphaearth,common,high,2,1,27521
alphaearth,common,high,2,2,895260
alphaearth,common,high,2,3,6665
alphaearth,common,high,2,4,17112
alphaearth,common,high,3,1,0
alphaearth,common,high,3,2,3130
alphaearth,common,high,3,3,46034
alphaearth,common,high,3,4,12
alphaearth,common,high,4,1,5885
alphaearth,common,high,4,2,8557
alphaearth,common,high,4,3,1436
alphaearth,common,high,4,4,27843
sentinel,own,low,1,1,72609
sentinel,own,low,1,2,26219
sentinel,own,low,1,3,3767
sentinel,own,low,1,4,23636
sentinel,own,low,2,1,49450
sentinel,own,low,2,2,54533
sentinel,own,low,2,3,2984
sentinel,own,low,2,4,22601
sentinel,own,low,3,1,4380
sentinel,own,low,3,2,2294
sentinel,own,low,3,3,4294
sentinel,own,low,3,4,226
sentinel,own,low,4,1,33766
sentinel,own,low,4,2,18556
sentinel,own,low,4,3,694
sentinel,own,low,4,4,23608
sentinel,common,low,1,1,72609
sentinel,common,low,1,2,26219
sentinel,common,low,1,3,3767
sentinel,common,low,1,4,23636
sentinel,common,low,2,1,49450
sentinel,common,low,2,2,54533
sentinel,common,low,2,3,2984
sentinel,common,low,2,4,22601
sentinel,common,low,3,1,4380
sentinel,common,low,3,2,2294
sentinel,common,low,3,3,4294
sentinel,common,low,3,4,226
sentinel,common,low,4,1,33766
sentinel,common,low,4,2,18556
sentinel,common,low,4,3,694
sentinel,common,low,4,4,23608
sentinel,own,intermediate,1,1,1040115
sentinel,own,intermediate,1,2,204397
sentinel,own,intermediate,1,3,6475
sentinel,own,intermediate,1,4,196378
sentinel,own,intermediate,2,1,302660
sentinel,own,intermediate,2,2,484308
sentinel,own,intermediate,2,3,6218
sentinel,own,intermediate,2,4,53182
sentinel,own,intermediate,3,1,2198
sentinel,own,intermediate,3,2,2610
sentinel,own,intermediate,3,3,6551
sentinel,own,intermediate,3,4,539
sentinel,own,intermediate,4,1,214046
sentinel,own,intermediate,4,2,25047
sentinel,own,intermediate,4,3,1818
sentinel,own,intermediate,4,4,155226
sentinel,common,intermediate,1,1,1040115
sentinel,common,intermediate,1,2,204397
sentinel,common,intermediate,1,3,6475
sentinel,common,intermediate,1,4,196378
sentinel,common,intermediate,2,1,302660
sentinel,common,intermediate,2,2,484308
sentinel,common,intermediate,2,3,6218
sentinel,common,intermediate,2,4,53182
sentinel,common,intermediate,3,1,2198
sentinel,common,intermediate,3,2,2610
sentinel,common,intermediate,3,3,6551
sentinel,common,intermediate,3,4,539
sentinel,common,intermediate,4,1,214046
sentinel,common,intermediate,4,2,25047
sentinel,common,intermediate,4,3,1818
sentinel,common,intermediate,4,4,155226
sentinel,own,high,1,1,2252414
sentinel,own,high,1,2,46984
sentinel,own,high,1,3,5194
sentinel,own,high,1,4,43377
sentinel,own,high,2,1,184246
sentinel,own,high,2,2,1269399
sentinel,own,high,2,3,8274
sentinel,own,high,2,4,45263
sentinel,own,high,3,1,1827
sentinel,own,high,3,2,8458
sentinel,own,high,3,3,54498
sentinel,own,high,3,4,301
sentinel,own,high,4,1,40378
sentinel,own,high,4,2,10286
sentinel,own,high,4,3,1487
sentinel,own,high,4,4,95900
sentinel,common,high,1,1,2252414
sentinel,common,high,1,2,46984
sentinel,common,high,1,3,5194
sentinel,common,high,1,4,43377
sentinel,common,high,2,1,184246
sentinel,common,high,2,2,1269399
sentinel,common,high,2,3,8274
sentinel,common,high,2,4,45263
sentinel,common,high,3,1,1827
sentinel,common,high,3,2,8458
sentinel,common,high,3,3,54498
sentinel,common,high,3,4,301
sentinel,common,high,4,1,40378
sentinel,common,high,4,2,10286
sentinel,common,high,4,3,1487
sentinel,common,high,4,4,95900
```

#### Spatial MMU patch-size bins

```csv
family,transition,minimum_pixels,maximum_pixels_inclusive,patches,pixels
alphaearth,12,1,3.0,13450,20869
alphaearth,12,4,8.0,3942,21053
alphaearth,12,9,24.0,2259,31719
alphaearth,12,25,,1061,57601
alphaearth,13,1,3.0,49,70
alphaearth,13,4,8.0,12,63
alphaearth,13,9,24.0,6,85
alphaearth,13,25,,0,0
alphaearth,14,1,3.0,8345,12970
alphaearth,14,4,8.0,2967,16076
alphaearth,14,9,24.0,2037,29093
alphaearth,14,25,,1125,68345
alphaearth,21,1,3.0,14619,22679
alphaearth,21,4,8.0,4551,24413
alphaearth,21,9,24.0,2776,40093
alphaearth,21,25,,2179,187257
alphaearth,23,1,3.0,1066,1540
alphaearth,23,4,8.0,203,1062
alphaearth,23,9,24.0,110,1558
alphaearth,23,25,,105,22831
alphaearth,24,1,3.0,2830,4291
alphaearth,24,4,8.0,862,4663
alphaearth,24,9,24.0,735,10824
alphaearth,24,25,,799,87659
alphaearth,31,1,3.0,61,92
alphaearth,31,4,8.0,12,56
alphaearth,31,9,24.0,5,53
alphaearth,31,25,,0,0
alphaearth,32,1,3.0,221,299
alphaearth,32,4,8.0,27,146
alphaearth,32,9,24.0,26,380
alphaearth,32,25,,26,13082
alphaearth,34,1,3.0,78,126
alphaearth,34,4,8.0,21,113
alphaearth,34,9,24.0,5,53
alphaearth,34,25,,9,606
alphaearth,41,1,3.0,7060,10880
alphaearth,41,4,8.0,2292,12439
alphaearth,41,9,24.0,1445,20331
alphaearth,41,25,,851,62392
alphaearth,42,1,3.0,2919,4414
alphaearth,42,4,8.0,922,4959
alphaearth,42,9,24.0,719,10618
alphaearth,42,25,,585,51891
alphaearth,43,1,3.0,265,403
alphaearth,43,4,8.0,53,280
alphaearth,43,9,24.0,29,417
alphaearth,43,25,,40,9970
sentinel,12,1,3.0,98613,133567
sentinel,12,4,8.0,11304,59154
sentinel,12,9,24.0,3437,45334
sentinel,12,25,,776,39545
sentinel,13,1,3.0,1178,1612
sentinel,13,4,8.0,195,1050
sentinel,13,9,24.0,88,1214
sentinel,13,25,,71,11560
sentinel,14,1,3.0,59872,83732
sentinel,14,4,8.0,9486,50862
sentinel,14,9,24.0,4662,63764
sentinel,14,25,,1320,65033
sentinel,21,1,3.0,117476,164518
sentinel,21,4,8.0,18230,97082
sentinel,21,9,24.0,7977,108815
sentinel,21,25,,2725,165941
sentinel,23,1,3.0,1529,2092
sentinel,23,4,8.0,215,1176
sentinel,23,9,24.0,120,1668
sentinel,23,25,,72,12540
sentinel,24,1,3.0,10229,14869
sentinel,24,4,8.0,2169,11717
sentinel,24,9,24.0,1338,19031
sentinel,24,25,,897,75429
sentinel,31,1,3.0,1017,1383
sentinel,31,4,8.0,174,933
sentinel,31,9,24.0,114,1584
sentinel,31,25,,56,4505
sentinel,32,1,3.0,1123,1522
sentinel,32,4,8.0,131,682
sentinel,32,9,24.0,57,772
sentinel,32,25,,38,10386
sentinel,34,1,3.0,54,80
sentinel,34,4,8.0,20,101
sentinel,34,9,24.0,17,250
sentinel,34,25,,10,635
sentinel,41,1,3.0,66923,92694
sentinel,41,4,8.0,9814,52044
sentinel,41,9,24.0,4163,56679
sentinel,41,25,,1435,86773
sentinel,42,1,3.0,6748,9592
sentinel,42,4,8.0,1286,6963
sentinel,42,9,24.0,829,11692
sentinel,42,25,,398,25642
sentinel,43,1,3.0,244,331
sentinel,43,4,8.0,47,272
sentinel,43,9,24.0,23,315
sentinel,43,25,,23,3081
```

#### Transition-specific MMU sensitivity

```csv
family,transition,minimum_pixels,raw_changed_pixels_transition,all_raw_changed_pixels,removed_patches,removed_pixels,retained_pixels,removed_gain,removed_loss
alphaearth,12,4,131242,870814,13450,20869,110373,0,20869
alphaearth,12,9,131242,870814,17392,41922,89320,0,41922
alphaearth,12,25,131242,870814,19651,73641,57601,0,73641
alphaearth,13,4,218,870814,49,70,148,0,70
alphaearth,13,9,218,870814,61,133,85,0,133
alphaearth,13,25,218,870814,67,218,0,0,218
alphaearth,14,4,126484,870814,8345,12970,113514,0,12970
alphaearth,14,9,126484,870814,11312,29046,97438,0,29046
alphaearth,14,25,126484,870814,13349,58139,68345,0,58139
alphaearth,21,4,274442,870814,14619,22679,251763,22679,0
alphaearth,21,9,274442,870814,19170,47092,227350,47092,0
alphaearth,21,25,274442,870814,21946,87185,187257,87185,0
alphaearth,23,4,26991,870814,1066,1540,25451,0,0
alphaearth,23,9,26991,870814,1269,2602,24389,0,0
alphaearth,23,25,26991,870814,1379,4160,22831,0,0
alphaearth,24,4,107437,870814,2830,4291,103146,0,0
alphaearth,24,9,107437,870814,3692,8954,98483,0,0
alphaearth,24,25,107437,870814,4427,19778,87659,0,0
alphaearth,31,4,201,870814,61,92,109,92,0
alphaearth,31,9,201,870814,73,148,53,148,0
alphaearth,31,25,201,870814,78,201,0,201,0
alphaearth,32,4,13907,870814,221,299,13608,0,0
alphaearth,32,9,13907,870814,248,445,13462,0,0
alphaearth,32,25,13907,870814,274,825,13082,0,0
alphaearth,34,4,898,870814,78,126,772,0,0
alphaearth,34,9,898,870814,99,239,659,0,0
alphaearth,34,25,898,870814,104,292,606,0,0
alphaearth,41,4,106042,870814,7060,10880,95162,10880,0
alphaearth,41,9,106042,870814,9352,23319,82723,23319,0
alphaearth,41,25,106042,870814,10797,43650,62392,43650,0
alphaearth,42,4,71882,870814,2919,4414,67468,0,0
alphaearth,42,9,71882,870814,3841,9373,62509,0,0
alphaearth,42,25,71882,870814,4560,19991,51891,0,0
alphaearth,43,4,11070,870814,265,403,10667,0,0
alphaearth,43,9,11070,870814,318,683,10387,0,0
alphaearth,43,25,11070,870814,347,1100,9970,0,0
sentinel,12,4,277600,1600216,98613,133567,144033,0,133567
sentinel,12,9,277600,1600216,109917,192721,84879,0,192721
sentinel,12,25,277600,1600216,113354,238055,39545,0,238055
sentinel,13,4,15436,1600216,1178,1612,13824,0,1612
sentinel,13,9,15436,1600216,1373,2662,12774,0,2662
sentinel,13,25,15436,1600216,1461,3876,11560,0,3876
sentinel,14,4,263391,1600216,59872,83732,179659,0,83732
sentinel,14,9,263391,1600216,69358,134594,128797,0,134594
sentinel,14,25,263391,1600216,74020,198358,65033,0,198358
sentinel,21,4,536356,1600216,117476,164518,371838,164518,0
sentinel,21,9,536356,1600216,135706,261600,274756,261600,0
sentinel,21,25,536356,1600216,143683,370415,165941,370415,0
sentinel,23,4,17476,1600216,1529,2092,15384,0,0
sentinel,23,9,17476,1600216,1744,3268,14208,0,0
sentinel,23,25,17476,1600216,1864,4936,12540,0,0
sentinel,24,4,121046,1600216,10229,14869,106177,0,0
sentinel,24,9,121046,1600216,12398,26586,94460,0,0
sentinel,24,25,121046,1600216,13736,45617,75429,0,0
sentinel,31,4,8405,1600216,1017,1383,7022,1383,0
sentinel,31,9,8405,1600216,1191,2316,6089,2316,0
sentinel,31,25,8405,1600216,1305,3900,4505,3900,0
sentinel,32,4,13362,1600216,1123,1522,11840,0,0
sentinel,32,9,13362,1600216,1254,2204,11158,0,0
sentinel,32,25,13362,1600216,1311,2976,10386,0,0
sentinel,34,4,1066,1600216,54,80,986,0,0
sentinel,34,9,1066,1600216,74,181,885,0,0
sentinel,34,25,1066,1600216,91,431,635,0,0
sentinel,41,4,288190,1600216,66923,92694,195496,92694,0
sentinel,41,9,288190,1600216,76737,144738,143452,144738,0
sentinel,41,25,288190,1600216,80900,201417,86773,201417,0
sentinel,42,4,53889,1600216,6748,9592,44297,0,0
sentinel,42,9,53889,1600216,8034,16555,37334,0,0
sentinel,42,25,53889,1600216,8863,28247,25642,0,0
sentinel,43,4,3999,1600216,244,331,3668,0,0
sentinel,43,9,3999,1600216,291,603,3396,0,0
sentinel,43,25,3999,1600216,314,918,3081,0,0
```

#### Seam exclusions by transition

```csv
family,transition,common_pixels,quarantined_overlap,unique_quarantined_centers,common_quarantined_centers
alphaearth,11,4636162,291,474,474
alphaearth,12,131242,18,474,474
alphaearth,13,218,0,474,474
alphaearth,14,126484,0,474,474
alphaearth,21,274442,19,474,474
alphaearth,22,1401613,101,474,474
alphaearth,23,26991,0,474,474
alphaearth,24,107437,2,474,474
alphaearth,31,201,0,474,474
alphaearth,32,13907,0,474,474
alphaearth,33,61724,0,474,474
alphaearth,34,898,0,474,474
alphaearth,41,106042,15,474,474
alphaearth,42,71882,28,474,474
alphaearth,43,11070,0,474,474
alphaearth,44,143358,0,474,474
sentinel,11,3365138,219,474,474
sentinel,12,277600,31,474,474
sentinel,13,15436,0,474,474
sentinel,14,263391,26,474,474
sentinel,21,536356,34,474,474
sentinel,22,1808240,90,474,474
sentinel,23,17476,0,474,474
sentinel,24,121046,21,474,474
sentinel,31,8405,0,474,474
sentinel,32,13362,0,474,474
sentinel,33,65343,0,474,474
sentinel,34,1066,0,474,474
sentinel,41,288190,28,474,474
sentinel,42,53889,13,474,474
sentinel,43,3999,0,474,474
sentinel,44,274734,12,474,474
```

#### Alternative model IDs and results

```csv
family,strategy,seed,group,model_2019,model_2024,sites,exact_transition_differences,stable_vs_change_differences,baseline_gain,variant_gain,baseline_loss,variant_loss,baseline_net,variant_net
alphaearth,temporal,11,all,ecf9c105f7b1f6c08f091964,2cea528b0316e87c36c84348,4280,0,0,278,278,166,166,112,112
alphaearth,temporal,11,either_bare,ecf9c105f7b1f6c08f091964,2cea528b0316e87c36c84348,422,0,0,65,65,99,99,-34,-34
alphaearth,temporal,11,neither_bare,ecf9c105f7b1f6c08f091964,2cea528b0316e87c36c84348,3858,0,0,213,213,67,67,146,146
alphaearth,temporal,23,all,62603731e50807b69882a370,2dd4638bf68ae5ec92ddf941,4280,290,239,278,240,166,193,112,47
alphaearth,temporal,23,either_bare,62603731e50807b69882a370,2dd4638bf68ae5ec92ddf941,499,166,122,88,56,100,108,-12,-52
alphaearth,temporal,23,neither_bare,62603731e50807b69882a370,2dd4638bf68ae5ec92ddf941,3781,124,117,190,184,66,85,124,99
alphaearth,temporal,173,all,772b1c8736a51b4cdfc8bcef,f9e27011074bf176b4aea1bb,4280,306,249,278,275,166,136,112,139
alphaearth,temporal,173,either_bare,772b1c8736a51b4cdfc8bcef,f9e27011074bf176b4aea1bb,469,163,117,82,77,99,62,-17,15
alphaearth,temporal,173,neither_bare,772b1c8736a51b4cdfc8bcef,f9e27011074bf176b4aea1bb,3811,143,132,196,198,67,74,129,124
alphaearth,exploratory,11,all,56e30c8999676c7d75601fae,cb042fe40ce4773cf7a42b70,4280,153,132,278,264,166,190,112,74
alphaearth,exploratory,11,either_bare,56e30c8999676c7d75601fae,cb042fe40ce4773cf7a42b70,463,91,74,69,67,100,118,-31,-51
alphaearth,exploratory,11,neither_bare,56e30c8999676c7d75601fae,cb042fe40ce4773cf7a42b70,3817,62,58,209,197,66,72,143,125
alphaearth,spectral_corroborated,11,all,2150fd9463f50c253fa80006,37078dd35f5507ec3309778b,4280,91,80,278,284,166,161,112,123
alphaearth,spectral_corroborated,11,either_bare,2150fd9463f50c253fa80006,37078dd35f5507ec3309778b,437,61,50,66,82,99,88,-33,-6
alphaearth,spectral_corroborated,11,neither_bare,2150fd9463f50c253fa80006,37078dd35f5507ec3309778b,3843,30,30,212,202,67,73,145,129
sentinel,temporal,11,all,01181eb1c449dcba1374c8cc,805ebc416a1a254bc555b571,4280,0,0,535,535,353,353,182,182
sentinel,temporal,11,either_bare,01181eb1c449dcba1374c8cc,805ebc416a1a254bc555b571,601,0,0,148,148,165,165,-17,-17
sentinel,temporal,11,neither_bare,01181eb1c449dcba1374c8cc,805ebc416a1a254bc555b571,3679,0,0,387,387,188,188,199,199
sentinel,temporal,23,all,ad5b6394a0ccd80f49634910,a329f0243c0262abe068e1cd,4280,791,668,535,435,353,471,182,-36
sentinel,temporal,23,either_bare,ad5b6394a0ccd80f49634910,a329f0243c0262abe068e1cd,698,318,237,173,82,168,245,5,-163
sentinel,temporal,23,neither_bare,ad5b6394a0ccd80f49634910,a329f0243c0262abe068e1cd,3582,473,431,362,353,185,226,177,127
sentinel,temporal,173,all,e76a086004ff01452643f7f8,8e5c76f16a8b0f79736e25eb,4280,689,582,535,472,353,400,182,72
sentinel,temporal,173,either_bare,e76a086004ff01452643f7f8,8e5c76f16a8b0f79736e25eb,690,324,253,156,209,171,122,-15,87
sentinel,temporal,173,neither_bare,e76a086004ff01452643f7f8,8e5c76f16a8b0f79736e25eb,3590,365,329,379,263,182,278,197,-15
sentinel,exploratory,11,all,18e5fd1bd5a7063cff17eef8,25152d39d80577215bfeb93d,4280,254,218,535,551,353,365,182,186
sentinel,exploratory,11,either_bare,18e5fd1bd5a7063cff17eef8,25152d39d80577215bfeb93d,693,204,168,153,185,171,177,-18,8
sentinel,exploratory,11,neither_bare,18e5fd1bd5a7063cff17eef8,25152d39d80577215bfeb93d,3587,50,50,382,366,182,188,200,178
sentinel,spectral_corroborated,11,all,cedc19c476e7080f0d13b41a,0944a57224a1f6061c6b07ed,4280,131,124,535,527,353,372,182,155
sentinel,spectral_corroborated,11,either_bare,cedc19c476e7080f0d13b41a,0944a57224a1f6061c6b07ed,648,103,96,150,152,165,180,-15,-28
sentinel,spectral_corroborated,11,neither_bare,cedc19c476e7080f0d13b41a,0944a57224a1f6061c6b07ed,3632,28,28,385,375,188,192,197,183
```

#### Alternative matrices

```csv
family,strategy,seed,transition,pixels
alphaearth,temporal,11,11,2573
alphaearth,temporal,11,12,67
alphaearth,temporal,11,13,0
alphaearth,temporal,11,14,99
alphaearth,temporal,11,21,213
alphaearth,temporal,11,22,946
alphaearth,temporal,11,23,22
alphaearth,temporal,11,24,92
alphaearth,temporal,11,31,0
alphaearth,temporal,11,32,9
alphaearth,temporal,11,33,28
alphaearth,temporal,11,34,0
alphaearth,temporal,11,41,65
alphaearth,temporal,11,42,55
alphaearth,temporal,11,43,7
alphaearth,temporal,11,44,104
alphaearth,temporal,23,11,2521
alphaearth,temporal,23,12,86
alphaearth,temporal,23,13,0
alphaearth,temporal,23,14,107
alphaearth,temporal,23,21,188
alphaearth,temporal,23,22,962
alphaearth,temporal,23,23,20
alphaearth,temporal,23,24,123
alphaearth,temporal,23,31,0
alphaearth,temporal,23,32,9
alphaearth,temporal,23,33,28
alphaearth,temporal,23,34,0
alphaearth,temporal,23,41,52
alphaearth,temporal,23,42,53
alphaearth,temporal,23,43,6
alphaearth,temporal,23,44,125
alphaearth,temporal,173,11,2527
alphaearth,temporal,173,12,75
alphaearth,temporal,173,13,0
alphaearth,temporal,173,14,61
alphaearth,temporal,173,21,207
alphaearth,temporal,173,22,1006
alphaearth,temporal,173,23,23
alphaearth,temporal,173,24,117
alphaearth,temporal,173,31,0
alphaearth,temporal,173,32,12
alphaearth,temporal,173,33,28
alphaearth,temporal,173,34,0
alphaearth,temporal,173,41,68
alphaearth,temporal,173,42,42
alphaearth,temporal,173,43,7
alphaearth,temporal,173,44,107
alphaearth,exploratory,11,11,2565
alphaearth,exploratory,11,12,76
alphaearth,exploratory,11,13,0
alphaearth,exploratory,11,14,114
alphaearth,exploratory,11,21,199
alphaearth,exploratory,11,22,953
alphaearth,exploratory,11,23,21
alphaearth,exploratory,11,24,87
alphaearth,exploratory,11,31,0
alphaearth,exploratory,11,32,6
alphaearth,exploratory,11,33,29
alphaearth,exploratory,11,34,1
alphaearth,exploratory,11,41,65
alphaearth,exploratory,11,42,64
alphaearth,exploratory,11,43,8
alphaearth,exploratory,11,44,92
alphaearth,spectral_corroborated,11,11,2578
alphaearth,spectral_corroborated,11,12,73
alphaearth,spectral_corroborated,11,13,0
alphaearth,spectral_corroborated,11,14,88
alphaearth,spectral_corroborated,11,21,209
alphaearth,spectral_corroborated,11,22,958
alphaearth,spectral_corroborated,11,23,24
alphaearth,spectral_corroborated,11,24,82
alphaearth,spectral_corroborated,11,31,0
alphaearth,spectral_corroborated,11,32,8
alphaearth,spectral_corroborated,11,33,29
alphaearth,spectral_corroborated,11,34,0
alphaearth,spectral_corroborated,11,41,75
alphaearth,spectral_corroborated,11,42,53
alphaearth,spectral_corroborated,11,43,7
alphaearth,spectral_corroborated,11,44,96
sentinel,temporal,11,11,1878
sentinel,temporal,11,12,179
sentinel,temporal,11,13,9
sentinel,temporal,11,14,165
sentinel,temporal,11,21,380
sentinel,temporal,11,22,1168
sentinel,temporal,11,23,13
sentinel,temporal,11,24,106
sentinel,temporal,11,31,7
sentinel,temporal,11,32,8
sentinel,temporal,11,33,37
sentinel,temporal,11,34,1
sentinel,temporal,11,41,148
sentinel,temporal,11,42,34
sentinel,temporal,11,43,3
sentinel,temporal,11,44,144
sentinel,temporal,23,11,2071
sentinel,temporal,23,12,217
sentinel,temporal,23,13,12
sentinel,temporal,23,14,242
sentinel,temporal,23,21,354
sentinel,temporal,23,22,969
sentinel,temporal,23,23,9
sentinel,temporal,23,24,117
sentinel,temporal,23,31,4
sentinel,temporal,23,32,7
sentinel,temporal,23,33,34
sentinel,temporal,23,34,1
sentinel,temporal,23,41,77
sentinel,temporal,23,42,26
sentinel,temporal,23,43,3
sentinel,temporal,23,44,137
sentinel,temporal,173,11,1978
sentinel,temporal,173,12,271
sentinel,temporal,173,13,9
sentinel,temporal,173,14,120
sentinel,temporal,173,21,273
sentinel,temporal,173,22,1132
sentinel,temporal,173,23,11
sentinel,temporal,173,24,88
sentinel,temporal,173,31,6
sentinel,temporal,173,32,9
sentinel,temporal,173,33,35
sentinel,temporal,173,34,1
sentinel,temporal,173,41,193
sentinel,temporal,173,42,31
sentinel,temporal,173,43,3
sentinel,temporal,173,44,120
sentinel,exploratory,11,11,1859
sentinel,exploratory,11,12,181
sentinel,exploratory,11,13,9
sentinel,exploratory,11,14,175
sentinel,exploratory,11,21,362
sentinel,exploratory,11,22,1163
sentinel,exploratory,11,23,13
sentinel,exploratory,11,24,91
sentinel,exploratory,11,31,7
sentinel,exploratory,11,32,8
sentinel,exploratory,11,33,37
sentinel,exploratory,11,34,1
sentinel,exploratory,11,41,182
sentinel,exploratory,11,42,48
sentinel,exploratory,11,43,4
sentinel,exploratory,11,44,140
sentinel,spectral_corroborated,11,11,1859
sentinel,spectral_corroborated,11,12,183
sentinel,spectral_corroborated,11,13,10
sentinel,spectral_corroborated,11,14,179
sentinel,spectral_corroborated,11,21,371
sentinel,spectral_corroborated,11,22,1178
sentinel,spectral_corroborated,11,23,13
sentinel,spectral_corroborated,11,24,105
sentinel,spectral_corroborated,11,31,7
sentinel,spectral_corroborated,11,32,8
sentinel,spectral_corroborated,11,33,37
sentinel,spectral_corroborated,11,34,1
sentinel,spectral_corroborated,11,41,149
sentinel,spectral_corroborated,11,42,36
sentinel,spectral_corroborated,11,43,3
sentinel,spectral_corroborated,11,44,141
```

#### Historical site coordinates, labels and paired scores

```csv
site_id,selected_family,target_transition,row,col,x,y,grid_col_2km,grid_north_2km,alphaearth_transition,sentinel_transition,alphaearth_score_2019,alphaearth_score_2024,sentinel_score_2019,sentinel_score_2024
H12-1,alphaearth,12,1033,1236,777365.0,1444665.0,388,722,12,22,0.517633318901062,0.6350142955780029,0.9301999807357788,0.7940214276313782
H12-2,sentinel,12,1477,2986,794865.0,1440225.0,397,720,11,12,0.9560523629188538,0.9719904661178588,0.553771436214447,0.6904547810554504
H13-1,alphaearth,13,1014,2517,790175.0,1444855.0,395,722,13,43,0.4035666584968567,0.396699994802475,0.524238109588623,0.3740000128746032
H13-2,sentinel,13,927,1314,778145.0,1445725.0,389,722,43,13,0.5065857172012329,0.9829000234603882,0.5845285654067993,0.9959999918937684
H14-1,alphaearth,14,1750,3072,795725.0,1437495.0,397,718,14,14,0.9581666588783264,0.501466691493988,0.9505666494369508,0.8730047345161438
H14-2,sentinel,14,2496,1563,780635.0,1430035.0,390,715,11,14,0.9574285745620728,0.7567333579063416,0.9442762136459352,0.5061190724372864
H21-1,alphaearth,21,208,1652,781525.0,1452915.0,390,726,21,22,0.7690666913986206,0.598966658115387,0.6798999905586243,0.6018166542053223
H21-2,sentinel,21,1129,2062,785625.0,1443705.0,392,721,11,21,0.7980999946594238,0.8159999847412109,0.5714285969734192,0.59846431016922
H31-1,alphaearth,31,2388,1450,779505.0,1431115.0,389,715,31,33,0.367900013923645,0.3097571432590484,0.9157000184059144,0.7480000257492065
H31-2,sentinel,31,1012,1627,781275.0,1444875.0,390,722,11,31,0.7615476250648499,0.962166666984558,0.3737666606903076,0.7488142848014832
H41-1,alphaearth,41,655,1859,783595.0,1448445.0,391,724,41,11,0.4329952299594879,0.5698214173316956,0.7092714309692383,0.7694476246833801
H41-2,sentinel,41,1030,545,770455.0,1444695.0,385,722,11,41,0.9831666946411132,0.9983333349227904,0.6718237996101379,0.8879238367080688
```

#### Historical scene IDs and cloud evidence

```csv
site_id,year,target_transition,selected_family,x,y,acquired,sentinel_asset,cloud_asset,center_scl,center_cs_cdf,center_clear,valid_centers,clear_centers,neighborhood_centers,clear_fraction_of_observed,assessment,file
H12-1,2019,12,alphaearth,777365.0,1444665.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,4,0.91372549533844,True,441,441,441,1.0,unresolved model-predicted transition,H12-1_2019.tif
H12-1,2024,12,alphaearth,777365.0,1444665.0,2024-02-12,COPERNICUS/S2_SR_HARMONIZED/20240212T050939_20240212T051719_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240212T050939_20240212T051719_T43PGQ,5,0.9058823585510254,True,441,441,441,1.0,unresolved model-predicted transition,H12-1_2024.tif
H12-2,2019,12,sentinel,794865.0,1440225.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,5,0.9098039269447328,True,441,441,441,1.0,unresolved model-predicted transition,H12-2_2019.tif
H12-2,2024,12,sentinel,794865.0,1440225.0,2024-02-07,COPERNICUS/S2_SR_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H12-2_2024.tif
H13-1,2019,13,alphaearth,790175.0,1444855.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,5,0.8980392217636108,True,441,441,441,1.0,unresolved model-predicted transition,H13-1_2019.tif
H13-1,2024,13,alphaearth,790175.0,1444855.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H13-1_2024.tif
H13-2,2019,13,sentinel,778145.0,1445725.0,2019-02-23,COPERNICUS/S2_SR_HARMONIZED/20190223T050811_20190223T051829_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190223T050811_20190223T051829_T43PGQ,5,0.8980392217636108,True,441,441,441,1.0,unresolved model-predicted transition,H13-2_2019.tif
H13-2,2024,13,sentinel,778145.0,1445725.0,2024-02-12,COPERNICUS/S2_SR_HARMONIZED/20240212T050939_20240212T051719_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240212T050939_20240212T051719_T43PGQ,6,0.8901960849761963,True,441,441,441,1.0,unresolved model-predicted transition,H13-2_2024.tif
H14-1,2019,14,alphaearth,795725.0,1437495.0,2019-02-23,COPERNICUS/S2_SR_HARMONIZED/20190223T050811_20190223T051829_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190223T050811_20190223T051829_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H14-1_2019.tif
H14-1,2024,14,alphaearth,795725.0,1437495.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.8901960849761963,True,441,441,441,1.0,unresolved model-predicted transition,H14-1_2024.tif
H14-2,2019,14,sentinel,780635.0,1430035.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,5,0.9098039269447328,True,441,441,441,1.0,unresolved model-predicted transition,H14-2_2019.tif
H14-2,2024,14,sentinel,780635.0,1430035.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.8980392217636108,True,441,441,441,1.0,unresolved model-predicted transition,H14-2_2024.tif
H21-1,2019,21,alphaearth,781525.0,1452915.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,5,0.9058823585510254,True,441,441,441,1.0,unresolved model-predicted transition,H21-1_2019.tif
H21-1,2024,21,alphaearth,781525.0,1452915.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.8941176533699036,True,441,441,441,1.0,unresolved model-predicted transition,H21-1_2024.tif
H21-2,2019,21,sentinel,785625.0,1443705.0,2019-01-19,COPERNICUS/S2_SR_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H21-2_2019.tif
H21-2,2024,21,sentinel,785625.0,1443705.0,2024-02-07,COPERNICUS/S2_SR_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H21-2_2024.tif
H31-1,2019,31,alphaearth,779505.0,1431115.0,2019-01-19,COPERNICUS/S2_SR_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,5,0.9058823585510254,True,441,409,441,0.927437641723356,unresolved model-predicted transition,H31-1_2019.tif
H31-1,2024,31,alphaearth,779505.0,1431115.0,2024-02-07,COPERNICUS/S2_SR_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,5,0.901960790157318,True,441,381,441,0.8639455782312925,unresolved model-predicted transition,H31-1_2024.tif
H31-2,2019,31,sentinel,781275.0,1444875.0,2019-01-19,COPERNICUS/S2_SR_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,5,0.9058823585510254,True,441,441,441,1.0,unresolved model-predicted transition,H31-2_2019.tif
H31-2,2024,31,sentinel,781275.0,1444875.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H31-2_2024.tif
H41-1,2019,41,alphaearth,783595.0,1448445.0,2019-01-19,COPERNICUS/S2_SR_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190119T051129_20190119T051337_T43PGQ,5,0.8980392217636108,True,441,441,441,1.0,unresolved model-predicted transition,H41-1_2019.tif
H41-1,2024,41,alphaearth,783595.0,1448445.0,2024-04-27,COPERNICUS/S2_SR_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240427T050651_20240427T051439_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H41-1_2024.tif
H41-2,2019,41,sentinel,770455.0,1444695.0,2019-01-04,COPERNICUS/S2_SR_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20190104T051211_20190104T052230_T43PGQ,5,0.9058823585510254,True,441,441,441,1.0,unresolved model-predicted transition,H41-2_2019.tif
H41-2,2024,41,sentinel,770455.0,1444695.0,2024-02-07,COPERNICUS/S2_SR_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED/20240207T051001_20240207T052026_T43PGQ,5,0.901960790157318,True,441,441,441,1.0,unresolved model-predicted transition,H41-2_2024.tif
```

#### Bounded variant sensitivity by spatial block

```csv
family,strategy,seed,block_id,sites,different,bare_sites,bare_different,fraction_different
alphaearth,exploratory,11,b383_713,20,1,3,1,0.05
alphaearth,exploratory,11,b383_714,20,1,4,1,0.05
alphaearth,exploratory,11,b383_718,20,1,6,1,0.05
alphaearth,exploratory,11,b383_719,20,0,0,0,0.0
alphaearth,exploratory,11,b384_712,20,1,4,0,0.05
alphaearth,exploratory,11,b384_713,20,0,0,0,0.0
alphaearth,exploratory,11,b384_714,20,0,1,0,0.0
alphaearth,exploratory,11,b384_715,20,0,0,0,0.0
alphaearth,exploratory,11,b384_716,20,1,0,0,0.05
alphaearth,exploratory,11,b384_717,20,1,2,0,0.05
alphaearth,exploratory,11,b384_718,20,0,0,0,0.0
alphaearth,exploratory,11,b384_719,20,2,1,1,0.1
alphaearth,exploratory,11,b384_720,20,2,2,1,0.1
alphaearth,exploratory,11,b384_721,20,1,3,1,0.05
alphaearth,exploratory,11,b385_712,20,2,3,2,0.1
alphaearth,exploratory,11,b385_713,20,0,0,0,0.0
alphaearth,exploratory,11,b385_714,20,0,0,0,0.0
alphaearth,exploratory,11,b385_715,20,0,4,0,0.0
alphaearth,exploratory,11,b385_716,20,1,1,1,0.05
alphaearth,exploratory,11,b385_717,20,0,0,0,0.0
alphaearth,exploratory,11,b385_718,20,0,2,0,0.0
alphaearth,exploratory,11,b385_719,20,1,3,1,0.05
alphaearth,exploratory,11,b385_720,20,1,1,1,0.05
alphaearth,exploratory,11,b385_721,20,0,2,0,0.0
alphaearth,exploratory,11,b385_722,20,1,0,0,0.05
alphaearth,exploratory,11,b385_723,20,3,6,2,0.15
alphaearth,exploratory,11,b386_712,20,1,2,0,0.05
alphaearth,exploratory,11,b386_713,20,0,0,0,0.0
alphaearth,exploratory,11,b386_714,20,0,0,0,0.0
alphaearth,exploratory,11,b386_715,20,1,1,1,0.05
alphaearth,exploratory,11,b386_716,20,0,0,0,0.0
alphaearth,exploratory,11,b386_717,20,0,1,0,0.0
alphaearth,exploratory,11,b386_718,20,0,1,0,0.0
alphaearth,exploratory,11,b386_719,20,0,0,0,0.0
alphaearth,exploratory,11,b386_720,20,0,2,0,0.0
alphaearth,exploratory,11,b386_721,20,0,1,0,0.0
alphaearth,exploratory,11,b386_722,20,1,2,0,0.05
alphaearth,exploratory,11,b386_723,20,1,1,0,0.05
alphaearth,exploratory,11,b386_724,20,0,11,0,0.0
alphaearth,exploratory,11,b387_711,20,1,2,0,0.05
alphaearth,exploratory,11,b387_712,20,0,0,0,0.0
alphaearth,exploratory,11,b387_713,20,1,2,1,0.05
alphaearth,exploratory,11,b387_714,20,1,2,1,0.05
alphaearth,exploratory,11,b387_715,20,1,3,1,0.05
alphaearth,exploratory,11,b387_716,20,1,1,0,0.05
alphaearth,exploratory,11,b387_717,20,0,0,0,0.0
alphaearth,exploratory,11,b387_718,20,0,0,0,0.0
alphaearth,exploratory,11,b387_719,20,0,2,0,0.0
alphaearth,exploratory,11,b387_720,20,1,3,1,0.05
alphaearth,exploratory,11,b387_721,20,2,1,0,0.1
alphaearth,exploratory,11,b387_722,20,1,1,0,0.05
alphaearth,exploratory,11,b387_723,20,0,1,0,0.0
alphaearth,exploratory,11,b387_724,20,1,5,1,0.05
alphaearth,exploratory,11,b388_710,20,2,7,2,0.1
alphaearth,exploratory,11,b388_711,20,0,0,0,0.0
alphaearth,exploratory,11,b388_712,20,0,0,0,0.0
alphaearth,exploratory,11,b388_713,20,0,0,0,0.0
alphaearth,exploratory,11,b388_714,20,0,0,0,0.0
alphaearth,exploratory,11,b388_715,20,0,0,0,0.0
alphaearth,exploratory,11,b388_716,20,0,0,0,0.0
alphaearth,exploratory,11,b388_717,20,1,2,1,0.05
alphaearth,exploratory,11,b388_718,20,0,0,0,0.0
alphaearth,exploratory,11,b388_719,20,1,0,0,0.05
alphaearth,exploratory,11,b388_720,20,0,1,0,0.0
alphaearth,exploratory,11,b388_721,20,1,1,1,0.05
alphaearth,exploratory,11,b388_722,20,0,2,0,0.0
alphaearth,exploratory,11,b388_723,20,0,0,0,0.0
alphaearth,exploratory,11,b388_724,20,0,2,0,0.0
alphaearth,exploratory,11,b388_725,20,1,5,1,0.05
alphaearth,exploratory,11,b388_726,20,1,5,0,0.05
alphaearth,exploratory,11,b389_710,20,3,6,3,0.15
alphaearth,exploratory,11,b389_711,20,1,3,1,0.05
alphaearth,exploratory,11,b389_712,20,0,1,0,0.0
alphaearth,exploratory,11,b389_713,20,1,2,1,0.05
alphaearth,exploratory,11,b389_714,20,0,2,0,0.0
alphaearth,exploratory,11,b389_715,20,1,1,0,0.05
alphaearth,exploratory,11,b389_716,20,0,0,0,0.0
alphaearth,exploratory,11,b389_717,20,0,1,0,0.0
alphaearth,exploratory,11,b389_718,20,2,3,2,0.1
alphaearth,exploratory,11,b389_719,20,1,1,1,0.05
alphaearth,exploratory,11,b389_720,20,0,0,0,0.0
alphaearth,exploratory,11,b389_721,20,0,0,0,0.0
alphaearth,exploratory,11,b389_722,20,1,2,1,0.05
alphaearth,exploratory,11,b389_723,20,1,0,0,0.05
alphaearth,exploratory,11,b389_724,20,2,1,0,0.1
alphaearth,exploratory,11,b389_725,20,2,2,1,0.1
alphaearth,exploratory,11,b389_726,20,0,3,0,0.0
alphaearth,exploratory,11,b389_727,20,2,3,1,0.1
alphaearth,exploratory,11,b390_710,20,0,0,0,0.0
alphaearth,exploratory,11,b390_711,20,1,3,0,0.05
alphaearth,exploratory,11,b390_712,20,0,1,0,0.0
alphaearth,exploratory,11,b390_713,20,0,0,0,0.0
alphaearth,exploratory,11,b390_714,20,0,0,0,0.0
alphaearth,exploratory,11,b390_715,20,1,2,1,0.05
alphaearth,exploratory,11,b390_716,20,0,1,0,0.0
alphaearth,exploratory,11,b390_717,20,0,0,0,0.0
alphaearth,exploratory,11,b390_718,20,0,2,0,0.0
alphaearth,exploratory,11,b390_719,20,0,1,0,0.0
alphaearth,exploratory,11,b390_720,20,0,0,0,0.0
alphaearth,exploratory,11,b390_721,20,1,3,1,0.05
alphaearth,exploratory,11,b390_722,20,0,1,0,0.0
alphaearth,exploratory,11,b390_723,20,1,4,1,0.05
alphaearth,exploratory,11,b390_724,20,0,3,0,0.0
alphaearth,exploratory,11,b390_725,20,1,3,1,0.05
alphaearth,exploratory,11,b390_726,20,1,9,1,0.05
alphaearth,exploratory,11,b391_710,20,1,2,0,0.05
alphaearth,exploratory,11,b391_711,20,0,4,0,0.0
alphaearth,exploratory,11,b391_712,20,1,1,0,0.05
alphaearth,exploratory,11,b391_713,20,1,1,0,0.05
alphaearth,exploratory,11,b391_714,20,1,0,0,0.05
alphaearth,exploratory,11,b391_715,20,0,0,0,0.0
alphaearth,exploratory,11,b391_716,20,2,1,0,0.1
alphaearth,exploratory,11,b391_717,20,2,0,0,0.1
alphaearth,exploratory,11,b391_718,20,1,0,0,0.05
alphaearth,exploratory,11,b391_719,20,0,1,0,0.0
alphaearth,exploratory,11,b391_720,20,1,1,1,0.05
alphaearth,exploratory,11,b391_721,20,0,1,0,0.0
alphaearth,exploratory,11,b391_722,20,0,1,0,0.0
alphaearth,exploratory,11,b391_723,20,0,2,0,0.0
alphaearth,exploratory,11,b391_724,20,1,3,1,0.05
alphaearth,exploratory,11,b391_725,20,2,2,0,0.1
alphaearth,exploratory,11,b391_726,20,0,4,0,0.0
alphaearth,exploratory,11,b392_711,20,0,1,0,0.0
alphaearth,exploratory,11,b392_712,20,1,7,1,0.05
alphaearth,exploratory,11,b392_713,20,0,1,0,0.0
alphaearth,exploratory,11,b392_714,20,0,0,0,0.0
alphaearth,exploratory,11,b392_715,20,2,6,2,0.1
alphaearth,exploratory,11,b392_716,20,1,1,1,0.05
alphaearth,exploratory,11,b392_717,20,0,0,0,0.0
alphaearth,exploratory,11,b392_718,20,1,3,1,0.05
alphaearth,exploratory,11,b392_719,20,2,2,1,0.1
alphaearth,exploratory,11,b392_720,20,0,0,0,0.0
alphaearth,exploratory,11,b392_721,20,0,1,0,0.0
alphaearth,exploratory,11,b392_722,20,0,1,0,0.0
alphaearth,exploratory,11,b392_723,20,0,1,0,0.0
alphaearth,exploratory,11,b392_724,20,1,5,1,0.05
alphaearth,exploratory,11,b392_725,20,1,3,1,0.05
alphaearth,exploratory,11,b392_726,20,1,4,0,0.05
alphaearth,exploratory,11,b393_711,20,1,2,1,0.05
alphaearth,exploratory,11,b393_712,20,0,1,0,0.0
alphaearth,exploratory,11,b393_713,20,1,1,1,0.05
alphaearth,exploratory,11,b393_714,20,0,0,0,0.0
alphaearth,exploratory,11,b393_715,20,0,0,0,0.0
alphaearth,exploratory,11,b393_716,20,0,1,0,0.0
alphaearth,exploratory,11,b393_717,20,1,1,0,0.05
alphaearth,exploratory,11,b393_718,20,0,2,0,0.0
alphaearth,exploratory,11,b393_719,20,2,2,2,0.1
alphaearth,exploratory,11,b393_720,20,0,0,0,0.0
alphaearth,exploratory,11,b393_721,20,0,1,0,0.0
alphaearth,exploratory,11,b393_722,20,0,1,0,0.0
alphaearth,exploratory,11,b393_723,20,1,1,0,0.05
alphaearth,exploratory,11,b393_724,20,1,5,1,0.05
alphaearth,exploratory,11,b393_725,20,1,7,1,0.05
alphaearth,exploratory,11,b394_711,20,4,4,3,0.2
alphaearth,exploratory,11,b394_712,20,3,3,3,0.15
alphaearth,exploratory,11,b394_713,20,0,1,0,0.0
alphaearth,exploratory,11,b394_714,20,1,1,1,0.05
alphaearth,exploratory,11,b394_715,20,0,1,0,0.0
alphaearth,exploratory,11,b394_716,20,2,11,2,0.1
alphaearth,exploratory,11,b394_717,20,3,1,1,0.15
alphaearth,exploratory,11,b394_718,20,1,5,0,0.05
alphaearth,exploratory,11,b394_719,20,2,4,1,0.1
alphaearth,exploratory,11,b394_720,20,0,4,0,0.0
alphaearth,exploratory,11,b394_721,20,0,2,0,0.0
alphaearth,exploratory,11,b394_722,20,2,4,1,0.1
alphaearth,exploratory,11,b394_723,20,1,3,1,0.05
alphaearth,exploratory,11,b395_712,20,1,3,1,0.05
alphaearth,exploratory,11,b395_713,20,0,1,0,0.0
alphaearth,exploratory,11,b395_714,20,1,2,0,0.05
alphaearth,exploratory,11,b395_715,20,2,5,0,0.1
alphaearth,exploratory,11,b395_716,20,2,6,0,0.1
alphaearth,exploratory,11,b395_717,20,0,2,0,0.0
alphaearth,exploratory,11,b395_718,20,0,3,0,0.0
alphaearth,exploratory,11,b395_719,20,0,2,0,0.0
alphaearth,exploratory,11,b395_720,20,0,2,0,0.0
alphaearth,exploratory,11,b395_721,20,0,4,0,0.0
alphaearth,exploratory,11,b395_722,20,0,4,0,0.0
alphaearth,exploratory,11,b395_723,20,2,0,0,0.1
alphaearth,exploratory,11,b396_714,20,0,0,0,0.0
alphaearth,exploratory,11,b396_715,20,0,0,0,0.0
alphaearth,exploratory,11,b396_716,20,1,5,1,0.05
alphaearth,exploratory,11,b396_717,20,0,5,0,0.0
alphaearth,exploratory,11,b396_718,20,0,2,0,0.0
alphaearth,exploratory,11,b396_719,20,0,3,0,0.0
alphaearth,exploratory,11,b396_720,20,0,0,0,0.0
alphaearth,exploratory,11,b396_721,20,0,0,0,0.0
alphaearth,exploratory,11,b397_714,20,0,5,0,0.0
alphaearth,exploratory,11,b397_715,20,0,7,0,0.0
alphaearth,exploratory,11,b397_716,20,1,4,1,0.05
alphaearth,exploratory,11,b397_717,20,1,0,0,0.05
alphaearth,exploratory,11,b397_718,20,1,2,1,0.05
alphaearth,exploratory,11,b397_719,20,0,3,0,0.0
alphaearth,exploratory,11,b397_720,20,1,3,0,0.05
alphaearth,exploratory,11,b397_721,20,1,3,1,0.05
alphaearth,exploratory,11,b398_714,20,1,5,0,0.05
alphaearth,exploratory,11,b398_715,20,1,9,1,0.05
alphaearth,exploratory,11,b398_716,20,1,1,0,0.05
alphaearth,exploratory,11,b398_717,20,2,4,2,0.1
alphaearth,exploratory,11,b398_718,20,0,2,0,0.0
alphaearth,exploratory,11,b398_719,20,3,3,2,0.15
alphaearth,exploratory,11,b398_720,20,1,2,0,0.05
alphaearth,exploratory,11,b399_714,20,0,0,0,0.0
alphaearth,exploratory,11,b399_715,20,1,6,1,0.05
alphaearth,exploratory,11,b399_716,20,2,1,1,0.1
alphaearth,exploratory,11,b399_717,20,0,1,0,0.0
alphaearth,exploratory,11,b399_718,20,3,5,2,0.15
alphaearth,exploratory,11,b399_719,20,0,1,0,0.0
alphaearth,exploratory,11,b400_715,20,4,15,4,0.2
alphaearth,exploratory,11,b400_716,20,1,6,1,0.05
alphaearth,exploratory,11,b400_717,20,0,3,0,0.0
alphaearth,exploratory,11,b400_718,20,1,3,0,0.05
alphaearth,exploratory,11,b400_719,20,1,3,1,0.05
alphaearth,exploratory,11,b400_720,20,3,6,2,0.15
alphaearth,exploratory,11,b401_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b383_713,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b383_714,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b383_718,20,1,6,1,0.05
alphaearth,spectral_corroborated,11,b383_719,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b384_712,20,1,4,0,0.05
alphaearth,spectral_corroborated,11,b384_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b384_714,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b384_715,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b384_716,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b384_717,20,1,2,0,0.05
alphaearth,spectral_corroborated,11,b384_718,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b384_719,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b384_720,20,1,2,0,0.05
alphaearth,spectral_corroborated,11,b384_721,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b385_712,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b385_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b385_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b385_715,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b385_716,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b385_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b385_718,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b385_719,20,2,3,2,0.1
alphaearth,spectral_corroborated,11,b385_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b385_721,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b385_722,20,2,0,0,0.1
alphaearth,spectral_corroborated,11,b385_723,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b386_712,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b386_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b386_714,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b386_715,20,1,1,0,0.05
alphaearth,spectral_corroborated,11,b386_716,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b386_717,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b386_718,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b386_719,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b386_720,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b386_721,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b386_722,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b386_723,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b386_724,20,2,11,2,0.1
alphaearth,spectral_corroborated,11,b387_711,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b387_712,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b387_713,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b387_714,20,1,1,0,0.05
alphaearth,spectral_corroborated,11,b387_715,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b387_716,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b387_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b387_718,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b387_719,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b387_720,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b387_721,20,2,1,0,0.1
alphaearth,spectral_corroborated,11,b387_722,20,3,2,1,0.15
alphaearth,spectral_corroborated,11,b387_723,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b387_724,20,1,5,1,0.05
alphaearth,spectral_corroborated,11,b388_710,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b388_711,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_712,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_715,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_716,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_717,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b388_718,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_719,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b388_720,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b388_721,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b388_722,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b388_723,20,1,0,0,0.05
alphaearth,spectral_corroborated,11,b388_724,20,1,2,0,0.05
alphaearth,spectral_corroborated,11,b388_725,20,2,5,1,0.1
alphaearth,spectral_corroborated,11,b388_726,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b389_710,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b389_711,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b389_712,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b389_713,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b389_714,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b389_715,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b389_716,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b389_717,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b389_718,20,2,3,2,0.1
alphaearth,spectral_corroborated,11,b389_719,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b389_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b389_721,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b389_722,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b389_723,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b389_724,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b389_725,20,2,2,1,0.1
alphaearth,spectral_corroborated,11,b389_726,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b389_727,20,2,3,1,0.1
alphaearth,spectral_corroborated,11,b390_710,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b390_711,20,1,3,0,0.05
alphaearth,spectral_corroborated,11,b390_712,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b390_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b390_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b390_715,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b390_716,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b390_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b390_718,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b390_719,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b390_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b390_721,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b390_722,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b390_723,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b390_724,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b390_725,20,2,4,2,0.1
alphaearth,spectral_corroborated,11,b390_726,20,0,8,0,0.0
alphaearth,spectral_corroborated,11,b391_710,20,1,2,0,0.05
alphaearth,spectral_corroborated,11,b391_711,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b391_712,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b391_713,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b391_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b391_715,20,1,0,0,0.05
alphaearth,spectral_corroborated,11,b391_716,20,2,1,1,0.1
alphaearth,spectral_corroborated,11,b391_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b391_718,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b391_719,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b391_720,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b391_721,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b391_722,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b391_723,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b391_724,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b391_725,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b391_726,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b392_711,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b392_712,20,0,7,0,0.0
alphaearth,spectral_corroborated,11,b392_713,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b392_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b392_715,20,1,6,1,0.05
alphaearth,spectral_corroborated,11,b392_716,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b392_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b392_718,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b392_719,20,2,2,1,0.1
alphaearth,spectral_corroborated,11,b392_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b392_721,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b392_722,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b392_723,20,2,1,1,0.1
alphaearth,spectral_corroborated,11,b392_724,20,3,5,3,0.15
alphaearth,spectral_corroborated,11,b392_725,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b392_726,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b393_711,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_712,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_713,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b393_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b393_715,20,1,0,0,0.05
alphaearth,spectral_corroborated,11,b393_716,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_717,20,1,1,0,0.05
alphaearth,spectral_corroborated,11,b393_718,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b393_719,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b393_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b393_721,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_722,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_723,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b393_724,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b393_725,20,0,6,0,0.0
alphaearth,spectral_corroborated,11,b394_711,20,1,2,1,0.05
alphaearth,spectral_corroborated,11,b394_712,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b394_713,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b394_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b394_715,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b394_716,20,0,10,0,0.0
alphaearth,spectral_corroborated,11,b394_717,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b394_718,20,1,5,1,0.05
alphaearth,spectral_corroborated,11,b394_719,20,2,4,1,0.1
alphaearth,spectral_corroborated,11,b394_720,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b394_721,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b394_722,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b394_723,20,2,3,2,0.1
alphaearth,spectral_corroborated,11,b395_712,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b395_713,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b395_714,20,1,2,0,0.05
alphaearth,spectral_corroborated,11,b395_715,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b395_716,20,1,6,1,0.05
alphaearth,spectral_corroborated,11,b395_717,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b395_718,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b395_719,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b395_720,20,2,2,2,0.1
alphaearth,spectral_corroborated,11,b395_721,20,1,4,1,0.05
alphaearth,spectral_corroborated,11,b395_722,20,0,4,0,0.0
alphaearth,spectral_corroborated,11,b395_723,20,1,0,0,0.05
alphaearth,spectral_corroborated,11,b396_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b396_715,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b396_716,20,1,4,1,0.05
alphaearth,spectral_corroborated,11,b396_717,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b396_718,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b396_719,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b396_720,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b396_721,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b397_714,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b397_715,20,0,7,0,0.0
alphaearth,spectral_corroborated,11,b397_716,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b397_717,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b397_718,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b397_719,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b397_720,20,2,3,1,0.1
alphaearth,spectral_corroborated,11,b397_721,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b398_714,20,3,5,2,0.15
alphaearth,spectral_corroborated,11,b398_715,20,0,8,0,0.0
alphaearth,spectral_corroborated,11,b398_716,20,1,1,1,0.05
alphaearth,spectral_corroborated,11,b398_717,20,3,3,3,0.15
alphaearth,spectral_corroborated,11,b398_718,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b398_719,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b398_720,20,0,2,0,0.0
alphaearth,spectral_corroborated,11,b399_714,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b399_715,20,0,5,0,0.0
alphaearth,spectral_corroborated,11,b399_716,20,0,0,0,0.0
alphaearth,spectral_corroborated,11,b399_717,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b399_718,20,3,5,2,0.15
alphaearth,spectral_corroborated,11,b399_719,20,0,1,0,0.0
alphaearth,spectral_corroborated,11,b400_715,20,0,11,0,0.0
alphaearth,spectral_corroborated,11,b400_716,20,1,6,1,0.05
alphaearth,spectral_corroborated,11,b400_717,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b400_718,20,0,3,0,0.0
alphaearth,spectral_corroborated,11,b400_719,20,1,3,1,0.05
alphaearth,spectral_corroborated,11,b400_720,20,1,6,1,0.05
alphaearth,spectral_corroborated,11,b401_717,20,0,0,0,0.0
alphaearth,temporal,23,b383_713,20,2,3,1,0.1
alphaearth,temporal,23,b383_714,20,2,4,1,0.1
alphaearth,temporal,23,b383_718,20,3,9,3,0.15
alphaearth,temporal,23,b383_719,20,0,0,0,0.0
alphaearth,temporal,23,b384_712,20,2,5,1,0.1
alphaearth,temporal,23,b384_713,20,0,0,0,0.0
alphaearth,temporal,23,b384_714,20,1,1,0,0.05
alphaearth,temporal,23,b384_715,20,0,0,0,0.0
alphaearth,temporal,23,b384_716,20,1,0,0,0.05
alphaearth,temporal,23,b384_717,20,3,3,1,0.15
alphaearth,temporal,23,b384_718,20,0,0,0,0.0
alphaearth,temporal,23,b384_719,20,2,2,2,0.1
alphaearth,temporal,23,b384_720,20,6,3,3,0.3
alphaearth,temporal,23,b384_721,20,1,3,0,0.05
alphaearth,temporal,23,b385_712,20,1,2,0,0.05
alphaearth,temporal,23,b385_713,20,1,1,1,0.05
alphaearth,temporal,23,b385_714,20,1,0,0,0.05
alphaearth,temporal,23,b385_715,20,4,5,3,0.2
alphaearth,temporal,23,b385_716,20,0,1,0,0.0
alphaearth,temporal,23,b385_717,20,0,0,0,0.0
alphaearth,temporal,23,b385_718,20,0,2,0,0.0
alphaearth,temporal,23,b385_719,20,2,3,2,0.1
alphaearth,temporal,23,b385_720,20,1,1,1,0.05
alphaearth,temporal,23,b385_721,20,1,2,1,0.05
alphaearth,temporal,23,b385_722,20,1,0,0,0.05
alphaearth,temporal,23,b385_723,20,2,5,1,0.1
alphaearth,temporal,23,b386_712,20,2,2,0,0.1
alphaearth,temporal,23,b386_713,20,1,0,0,0.05
alphaearth,temporal,23,b386_714,20,1,0,0,0.05
alphaearth,temporal,23,b386_715,20,0,1,0,0.0
alphaearth,temporal,23,b386_716,20,0,0,0,0.0
alphaearth,temporal,23,b386_717,20,1,1,0,0.05
alphaearth,temporal,23,b386_718,20,1,2,1,0.05
alphaearth,temporal,23,b386_719,20,0,0,0,0.0
alphaearth,temporal,23,b386_720,20,1,2,1,0.05
alphaearth,temporal,23,b386_721,20,1,1,1,0.05
alphaearth,temporal,23,b386_722,20,3,2,1,0.15
alphaearth,temporal,23,b386_723,20,2,3,2,0.1
alphaearth,temporal,23,b386_724,20,3,14,3,0.15
alphaearth,temporal,23,b387_711,20,2,2,0,0.1
alphaearth,temporal,23,b387_712,20,0,0,0,0.0
alphaearth,temporal,23,b387_713,20,2,2,1,0.1
alphaearth,temporal,23,b387_714,20,3,3,2,0.15
alphaearth,temporal,23,b387_715,20,0,3,0,0.0
alphaearth,temporal,23,b387_716,20,1,1,0,0.05
alphaearth,temporal,23,b387_717,20,0,0,0,0.0
alphaearth,temporal,23,b387_718,20,1,0,0,0.05
alphaearth,temporal,23,b387_719,20,2,2,1,0.1
alphaearth,temporal,23,b387_720,20,1,2,1,0.05
alphaearth,temporal,23,b387_721,20,3,2,1,0.15
alphaearth,temporal,23,b387_722,20,5,2,1,0.25
alphaearth,temporal,23,b387_723,20,0,1,0,0.0
alphaearth,temporal,23,b387_724,20,0,5,0,0.0
alphaearth,temporal,23,b388_710,20,5,8,5,0.25
alphaearth,temporal,23,b388_711,20,0,0,0,0.0
alphaearth,temporal,23,b388_712,20,2,0,0,0.1
alphaearth,temporal,23,b388_713,20,0,0,0,0.0
alphaearth,temporal,23,b388_714,20,0,0,0,0.0
alphaearth,temporal,23,b388_715,20,0,0,0,0.0
alphaearth,temporal,23,b388_716,20,0,0,0,0.0
alphaearth,temporal,23,b388_717,20,1,2,1,0.05
alphaearth,temporal,23,b388_718,20,0,0,0,0.0
alphaearth,temporal,23,b388_719,20,1,0,0,0.05
alphaearth,temporal,23,b388_720,20,0,1,0,0.0
alphaearth,temporal,23,b388_721,20,2,2,2,0.1
alphaearth,temporal,23,b388_722,20,1,2,1,0.05
alphaearth,temporal,23,b388_723,20,0,0,0,0.0
alphaearth,temporal,23,b388_724,20,3,3,1,0.15
alphaearth,temporal,23,b388_725,20,3,7,3,0.15
alphaearth,temporal,23,b388_726,20,1,5,1,0.05
alphaearth,temporal,23,b389_710,20,2,6,2,0.1
alphaearth,temporal,23,b389_711,20,3,3,1,0.15
alphaearth,temporal,23,b389_712,20,1,2,1,0.05
alphaearth,temporal,23,b389_713,20,3,2,2,0.15
alphaearth,temporal,23,b389_714,20,1,2,1,0.05
alphaearth,temporal,23,b389_715,20,1,1,0,0.05
alphaearth,temporal,23,b389_716,20,0,0,0,0.0
alphaearth,temporal,23,b389_717,20,0,1,0,0.0
alphaearth,temporal,23,b389_718,20,1,2,1,0.05
alphaearth,temporal,23,b389_719,20,2,1,1,0.1
alphaearth,temporal,23,b389_720,20,2,0,0,0.1
alphaearth,temporal,23,b389_721,20,0,0,0,0.0
alphaearth,temporal,23,b389_722,20,0,2,0,0.0
alphaearth,temporal,23,b389_723,20,0,0,0,0.0
alphaearth,temporal,23,b389_724,20,1,1,0,0.05
alphaearth,temporal,23,b389_725,20,5,2,2,0.25
alphaearth,temporal,23,b389_726,20,2,3,1,0.1
alphaearth,temporal,23,b389_727,20,3,4,2,0.15
alphaearth,temporal,23,b390_710,20,0,0,0,0.0
alphaearth,temporal,23,b390_711,20,3,3,1,0.15
alphaearth,temporal,23,b390_712,20,2,1,0,0.1
alphaearth,temporal,23,b390_713,20,0,0,0,0.0
alphaearth,temporal,23,b390_714,20,1,1,1,0.05
alphaearth,temporal,23,b390_715,20,0,2,0,0.0
alphaearth,temporal,23,b390_716,20,0,1,0,0.0
alphaearth,temporal,23,b390_717,20,0,0,0,0.0
alphaearth,temporal,23,b390_718,20,2,2,1,0.1
alphaearth,temporal,23,b390_719,20,1,1,0,0.05
alphaearth,temporal,23,b390_720,20,0,0,0,0.0
alphaearth,temporal,23,b390_721,20,1,2,0,0.05
alphaearth,temporal,23,b390_722,20,0,1,0,0.0
alphaearth,temporal,23,b390_723,20,0,3,0,0.0
alphaearth,temporal,23,b390_724,20,2,4,1,0.1
alphaearth,temporal,23,b390_725,20,3,2,1,0.15
alphaearth,temporal,23,b390_726,20,0,8,0,0.0
alphaearth,temporal,23,b391_710,20,4,3,2,0.2
alphaearth,temporal,23,b391_711,20,2,4,1,0.1
alphaearth,temporal,23,b391_712,20,0,1,0,0.0
alphaearth,temporal,23,b391_713,20,2,1,1,0.1
alphaearth,temporal,23,b391_714,20,0,0,0,0.0
alphaearth,temporal,23,b391_715,20,0,0,0,0.0
alphaearth,temporal,23,b391_716,20,3,1,1,0.15
alphaearth,temporal,23,b391_717,20,3,0,0,0.15
alphaearth,temporal,23,b391_718,20,2,0,0,0.1
alphaearth,temporal,23,b391_719,20,1,1,1,0.05
alphaearth,temporal,23,b391_720,20,0,0,0,0.0
alphaearth,temporal,23,b391_721,20,0,1,0,0.0
alphaearth,temporal,23,b391_722,20,2,3,2,0.1
alphaearth,temporal,23,b391_723,20,0,2,0,0.0
alphaearth,temporal,23,b391_724,20,2,3,1,0.1
alphaearth,temporal,23,b391_725,20,2,2,0,0.1
alphaearth,temporal,23,b391_726,20,1,4,1,0.05
alphaearth,temporal,23,b392_711,20,2,2,2,0.1
alphaearth,temporal,23,b392_712,20,1,8,1,0.05
alphaearth,temporal,23,b392_713,20,0,1,0,0.0
alphaearth,temporal,23,b392_714,20,0,0,0,0.0
alphaearth,temporal,23,b392_715,20,1,5,1,0.05
alphaearth,temporal,23,b392_716,20,2,1,0,0.1
alphaearth,temporal,23,b392_717,20,2,0,0,0.1
alphaearth,temporal,23,b392_718,20,3,3,1,0.15
alphaearth,temporal,23,b392_719,20,3,2,1,0.15
alphaearth,temporal,23,b392_720,20,0,0,0,0.0
alphaearth,temporal,23,b392_721,20,1,1,1,0.05
alphaearth,temporal,23,b392_722,20,0,1,0,0.0
alphaearth,temporal,23,b392_723,20,0,1,0,0.0
alphaearth,temporal,23,b392_724,20,3,5,2,0.15
alphaearth,temporal,23,b392_725,20,1,3,1,0.05
alphaearth,temporal,23,b392_726,20,2,4,1,0.1
alphaearth,temporal,23,b393_711,20,1,2,1,0.05
alphaearth,temporal,23,b393_712,20,0,1,0,0.0
alphaearth,temporal,23,b393_713,20,1,1,1,0.05
alphaearth,temporal,23,b393_714,20,0,0,0,0.0
alphaearth,temporal,23,b393_715,20,0,0,0,0.0
alphaearth,temporal,23,b393_716,20,0,1,0,0.0
alphaearth,temporal,23,b393_717,20,3,1,1,0.15
alphaearth,temporal,23,b393_718,20,0,2,0,0.0
alphaearth,temporal,23,b393_719,20,2,2,2,0.1
alphaearth,temporal,23,b393_720,20,0,0,0,0.0
alphaearth,temporal,23,b393_721,20,1,1,0,0.05
alphaearth,temporal,23,b393_722,20,1,1,0,0.05
alphaearth,temporal,23,b393_723,20,3,2,1,0.15
alphaearth,temporal,23,b393_724,20,0,5,0,0.0
alphaearth,temporal,23,b393_725,20,0,6,0,0.0
alphaearth,temporal,23,b394_711,20,2,3,2,0.1
alphaearth,temporal,23,b394_712,20,3,3,3,0.15
alphaearth,temporal,23,b394_713,20,0,1,0,0.0
alphaearth,temporal,23,b394_714,20,1,1,1,0.05
alphaearth,temporal,23,b394_715,20,0,1,0,0.0
alphaearth,temporal,23,b394_716,20,3,10,3,0.15
alphaearth,temporal,23,b394_717,20,3,1,1,0.15
alphaearth,temporal,23,b394_718,20,3,5,2,0.15
alphaearth,temporal,23,b394_719,20,2,4,1,0.1
alphaearth,temporal,23,b394_720,20,0,4,0,0.0
alphaearth,temporal,23,b394_721,20,3,3,1,0.15
alphaearth,temporal,23,b394_722,20,1,4,0,0.05
alphaearth,temporal,23,b394_723,20,3,4,2,0.15
alphaearth,temporal,23,b395_712,20,3,4,3,0.15
alphaearth,temporal,23,b395_713,20,2,2,1,0.1
alphaearth,temporal,23,b395_714,20,1,2,0,0.05
alphaearth,temporal,23,b395_715,20,2,5,0,0.1
alphaearth,temporal,23,b395_716,20,0,6,0,0.0
alphaearth,temporal,23,b395_717,20,1,2,1,0.05
alphaearth,temporal,23,b395_718,20,1,3,0,0.05
alphaearth,temporal,23,b395_719,20,2,2,1,0.1
alphaearth,temporal,23,b395_720,20,1,2,1,0.05
alphaearth,temporal,23,b395_721,20,2,5,1,0.1
alphaearth,temporal,23,b395_722,20,2,6,2,0.1
alphaearth,temporal,23,b395_723,20,2,0,0,0.1
alphaearth,temporal,23,b396_714,20,2,2,2,0.1
alphaearth,temporal,23,b396_715,20,1,1,1,0.05
alphaearth,temporal,23,b396_716,20,0,4,0,0.0
alphaearth,temporal,23,b396_717,20,1,6,1,0.05
alphaearth,temporal,23,b396_718,20,3,3,3,0.15
alphaearth,temporal,23,b396_719,20,1,3,1,0.05
alphaearth,temporal,23,b396_720,20,1,1,1,0.05
alphaearth,temporal,23,b396_721,20,0,0,0,0.0
alphaearth,temporal,23,b397_714,20,1,6,1,0.05
alphaearth,temporal,23,b397_715,20,2,8,2,0.1
alphaearth,temporal,23,b397_716,20,1,3,1,0.05
alphaearth,temporal,23,b397_717,20,2,1,1,0.1
alphaearth,temporal,23,b397_718,20,1,2,1,0.05
alphaearth,temporal,23,b397_719,20,0,3,0,0.0
alphaearth,temporal,23,b397_720,20,1,4,1,0.05
alphaearth,temporal,23,b397_721,20,3,5,3,0.15
alphaearth,temporal,23,b398_714,20,1,5,0,0.05
alphaearth,temporal,23,b398_715,20,1,9,1,0.05
alphaearth,temporal,23,b398_716,20,0,1,0,0.0
alphaearth,temporal,23,b398_717,20,1,3,1,0.05
alphaearth,temporal,23,b398_718,20,4,4,3,0.2
alphaearth,temporal,23,b398_719,20,4,4,2,0.2
alphaearth,temporal,23,b398_720,20,4,2,2,0.2
alphaearth,temporal,23,b399_714,20,1,1,1,0.05
alphaearth,temporal,23,b399_715,20,0,5,0,0.0
alphaearth,temporal,23,b399_716,20,2,0,0,0.1
alphaearth,temporal,23,b399_717,20,0,1,0,0.0
alphaearth,temporal,23,b399_718,20,3,5,2,0.15
alphaearth,temporal,23,b399_719,20,0,1,0,0.0
alphaearth,temporal,23,b400_715,20,6,11,5,0.3
alphaearth,temporal,23,b400_716,20,2,7,1,0.1
alphaearth,temporal,23,b400_717,20,0,3,0,0.0
alphaearth,temporal,23,b400_718,20,2,3,2,0.1
alphaearth,temporal,23,b400_719,20,1,3,1,0.05
alphaearth,temporal,23,b400_720,20,4,7,3,0.2
alphaearth,temporal,23,b401_717,20,0,0,0,0.0
alphaearth,temporal,173,b383_713,20,2,3,1,0.1
alphaearth,temporal,173,b383_714,20,2,4,1,0.1
alphaearth,temporal,173,b383_718,20,0,6,0,0.0
alphaearth,temporal,173,b383_719,20,0,0,0,0.0
alphaearth,temporal,173,b384_712,20,5,6,3,0.25
alphaearth,temporal,173,b384_713,20,1,0,0,0.05
alphaearth,temporal,173,b384_714,20,0,1,0,0.0
alphaearth,temporal,173,b384_715,20,0,0,0,0.0
alphaearth,temporal,173,b384_716,20,1,0,0,0.05
alphaearth,temporal,173,b384_717,20,2,3,1,0.1
alphaearth,temporal,173,b384_718,20,0,0,0,0.0
alphaearth,temporal,173,b384_719,20,1,1,1,0.05
alphaearth,temporal,173,b384_720,20,4,2,2,0.2
alphaearth,temporal,173,b384_721,20,2,3,1,0.1
alphaearth,temporal,173,b385_712,20,1,3,1,0.05
alphaearth,temporal,173,b385_713,20,0,0,0,0.0
alphaearth,temporal,173,b385_714,20,2,0,0,0.1
alphaearth,temporal,173,b385_715,20,1,4,1,0.05
alphaearth,temporal,173,b385_716,20,1,1,1,0.05
alphaearth,temporal,173,b385_717,20,0,0,0,0.0
alphaearth,temporal,173,b385_718,20,0,2,0,0.0
alphaearth,temporal,173,b385_719,20,3,4,3,0.15
alphaearth,temporal,173,b385_720,20,1,1,1,0.05
alphaearth,temporal,173,b385_721,20,1,2,1,0.05
alphaearth,temporal,173,b385_722,20,1,0,0,0.05
alphaearth,temporal,173,b385_723,20,4,6,4,0.2
alphaearth,temporal,173,b386_712,20,2,2,0,0.1
alphaearth,temporal,173,b386_713,20,2,0,0,0.1
alphaearth,temporal,173,b386_714,20,1,0,0,0.05
alphaearth,temporal,173,b386_715,20,0,1,0,0.0
alphaearth,temporal,173,b386_716,20,1,0,0,0.05
alphaearth,temporal,173,b386_717,20,0,1,0,0.0
alphaearth,temporal,173,b386_718,20,1,1,1,0.05
alphaearth,temporal,173,b386_719,20,0,0,0,0.0
alphaearth,temporal,173,b386_720,20,1,2,1,0.05
alphaearth,temporal,173,b386_721,20,0,1,0,0.0
alphaearth,temporal,173,b386_722,20,2,2,1,0.1
alphaearth,temporal,173,b386_723,20,2,2,1,0.1
alphaearth,temporal,173,b386_724,20,2,12,2,0.1
alphaearth,temporal,173,b387_711,20,2,3,1,0.1
alphaearth,temporal,173,b387_712,20,0,0,0,0.0
alphaearth,temporal,173,b387_713,20,2,2,1,0.1
alphaearth,temporal,173,b387_714,20,3,2,1,0.15
alphaearth,temporal,173,b387_715,20,1,3,1,0.05
alphaearth,temporal,173,b387_716,20,0,1,0,0.0
alphaearth,temporal,173,b387_717,20,0,0,0,0.0
alphaearth,temporal,173,b387_718,20,1,0,0,0.05
alphaearth,temporal,173,b387_719,20,3,2,2,0.15
alphaearth,temporal,173,b387_720,20,1,2,1,0.05
alphaearth,temporal,173,b387_721,20,1,1,0,0.05
alphaearth,temporal,173,b387_722,20,6,2,1,0.3
alphaearth,temporal,173,b387_723,20,1,1,0,0.05
alphaearth,temporal,173,b387_724,20,0,5,0,0.0
alphaearth,temporal,173,b388_710,20,1,5,0,0.05
alphaearth,temporal,173,b388_711,20,0,0,0,0.0
alphaearth,temporal,173,b388_712,20,1,0,0,0.05
alphaearth,temporal,173,b388_713,20,1,0,0,0.05
alphaearth,temporal,173,b388_714,20,0,0,0,0.0
alphaearth,temporal,173,b388_715,20,0,0,0,0.0
alphaearth,temporal,173,b388_716,20,0,0,0,0.0
alphaearth,temporal,173,b388_717,20,1,2,1,0.05
alphaearth,temporal,173,b388_718,20,0,0,0,0.0
alphaearth,temporal,173,b388_719,20,0,0,0,0.0
alphaearth,temporal,173,b388_720,20,2,2,1,0.1
alphaearth,temporal,173,b388_721,20,2,1,1,0.1
alphaearth,temporal,173,b388_722,20,1,2,0,0.05
alphaearth,temporal,173,b388_723,20,0,0,0,0.0
alphaearth,temporal,173,b388_724,20,1,2,0,0.05
alphaearth,temporal,173,b388_725,20,3,6,2,0.15
alphaearth,temporal,173,b388_726,20,2,5,1,0.1
alphaearth,temporal,173,b389_710,20,1,5,1,0.05
alphaearth,temporal,173,b389_711,20,2,3,1,0.1
alphaearth,temporal,173,b389_712,20,1,2,1,0.05
alphaearth,temporal,173,b389_713,20,3,2,2,0.15
alphaearth,temporal,173,b389_714,20,0,2,0,0.0
alphaearth,temporal,173,b389_715,20,0,1,0,0.0
alphaearth,temporal,173,b389_716,20,0,0,0,0.0
alphaearth,temporal,173,b389_717,20,0,1,0,0.0
alphaearth,temporal,173,b389_718,20,0,2,0,0.0
alphaearth,temporal,173,b389_719,20,1,1,0,0.05
alphaearth,temporal,173,b389_720,20,0,0,0,0.0
alphaearth,temporal,173,b389_721,20,0,0,0,0.0
alphaearth,temporal,173,b389_722,20,1,2,1,0.05
alphaearth,temporal,173,b389_723,20,0,0,0,0.0
alphaearth,temporal,173,b389_724,20,4,2,1,0.2
alphaearth,temporal,173,b389_725,20,2,2,0,0.1
alphaearth,temporal,173,b389_726,20,1,3,0,0.05
alphaearth,temporal,173,b389_727,20,2,3,1,0.1
alphaearth,temporal,173,b390_710,20,1,1,1,0.05
alphaearth,temporal,173,b390_711,20,3,3,1,0.15
alphaearth,temporal,173,b390_712,20,1,1,0,0.05
alphaearth,temporal,173,b390_713,20,0,0,0,0.0
alphaearth,temporal,173,b390_714,20,0,0,0,0.0
alphaearth,temporal,173,b390_715,20,1,2,0,0.05
alphaearth,temporal,173,b390_716,20,2,1,1,0.1
alphaearth,temporal,173,b390_717,20,0,0,0,0.0
alphaearth,temporal,173,b390_718,20,2,2,1,0.1
alphaearth,temporal,173,b390_719,20,3,1,1,0.15
alphaearth,temporal,173,b390_720,20,0,0,0,0.0
alphaearth,temporal,173,b390_721,20,1,2,1,0.05
alphaearth,temporal,173,b390_722,20,1,1,1,0.05
alphaearth,temporal,173,b390_723,20,1,3,1,0.05
alphaearth,temporal,173,b390_724,20,3,3,1,0.15
alphaearth,temporal,173,b390_725,20,2,3,1,0.1
alphaearth,temporal,173,b390_726,20,1,8,1,0.05
alphaearth,temporal,173,b391_710,20,4,3,3,0.2
alphaearth,temporal,173,b391_711,20,4,4,3,0.2
alphaearth,temporal,173,b391_712,20,0,1,0,0.0
alphaearth,temporal,173,b391_713,20,2,1,1,0.1
alphaearth,temporal,173,b391_714,20,0,0,0,0.0
alphaearth,temporal,173,b391_715,20,0,0,0,0.0
alphaearth,temporal,173,b391_716,20,3,1,1,0.15
alphaearth,temporal,173,b391_717,20,3,0,0,0.15
alphaearth,temporal,173,b391_718,20,4,0,0,0.2
alphaearth,temporal,173,b391_719,20,1,1,1,0.05
alphaearth,temporal,173,b391_720,20,1,0,0,0.05
alphaearth,temporal,173,b391_721,20,1,1,1,0.05
alphaearth,temporal,173,b391_722,20,1,1,0,0.05
alphaearth,temporal,173,b391_723,20,2,2,1,0.1
alphaearth,temporal,173,b391_724,20,2,3,1,0.1
alphaearth,temporal,173,b391_725,20,3,3,1,0.15
alphaearth,temporal,173,b391_726,20,0,4,0,0.0
alphaearth,temporal,173,b392_711,20,2,2,2,0.1
alphaearth,temporal,173,b392_712,20,1,7,1,0.05
alphaearth,temporal,173,b392_713,20,1,1,1,0.05
alphaearth,temporal,173,b392_714,20,0,0,0,0.0
alphaearth,temporal,173,b392_715,20,3,6,3,0.15
alphaearth,temporal,173,b392_716,20,1,1,0,0.05
alphaearth,temporal,173,b392_717,20,2,0,0,0.1
alphaearth,temporal,173,b392_718,20,2,3,1,0.1
alphaearth,temporal,173,b392_719,20,1,2,0,0.05
alphaearth,temporal,173,b392_720,20,0,0,0,0.0
alphaearth,temporal,173,b392_721,20,1,1,1,0.05
alphaearth,temporal,173,b392_722,20,0,1,0,0.0
alphaearth,temporal,173,b392_723,20,1,1,1,0.05
alphaearth,temporal,173,b392_724,20,4,5,3,0.2
alphaearth,temporal,173,b392_725,20,1,3,1,0.05
alphaearth,temporal,173,b392_726,20,1,4,0,0.05
alphaearth,temporal,173,b393_711,20,0,1,0,0.0
alphaearth,temporal,173,b393_712,20,1,1,0,0.05
alphaearth,temporal,173,b393_713,20,0,0,0,0.0
alphaearth,temporal,173,b393_714,20,1,0,0,0.05
alphaearth,temporal,173,b393_715,20,0,0,0,0.0
alphaearth,temporal,173,b393_716,20,1,1,0,0.05
alphaearth,temporal,173,b393_717,20,4,1,1,0.2
alphaearth,temporal,173,b393_718,20,0,2,0,0.0
alphaearth,temporal,173,b393_719,20,3,2,1,0.15
alphaearth,temporal,173,b393_720,20,0,0,0,0.0
alphaearth,temporal,173,b393_721,20,2,2,1,0.1
alphaearth,temporal,173,b393_722,20,1,1,0,0.05
alphaearth,temporal,173,b393_723,20,2,2,1,0.1
alphaearth,temporal,173,b393_724,20,3,5,2,0.15
alphaearth,temporal,173,b393_725,20,2,6,1,0.1
alphaearth,temporal,173,b394_711,20,2,2,2,0.1
alphaearth,temporal,173,b394_712,20,0,2,0,0.0
alphaearth,temporal,173,b394_713,20,0,1,0,0.0
alphaearth,temporal,173,b394_714,20,1,1,1,0.05
alphaearth,temporal,173,b394_715,20,0,1,0,0.0
alphaearth,temporal,173,b394_716,20,3,10,3,0.15
alphaearth,temporal,173,b394_717,20,4,2,2,0.2
alphaearth,temporal,173,b394_718,20,4,5,2,0.2
alphaearth,temporal,173,b394_719,20,3,4,2,0.15
alphaearth,temporal,173,b394_720,20,0,4,0,0.0
alphaearth,temporal,173,b394_721,20,2,3,1,0.1
alphaearth,temporal,173,b394_722,20,1,4,0,0.05
alphaearth,temporal,173,b394_723,20,4,3,1,0.2
alphaearth,temporal,173,b395_712,20,3,4,3,0.15
alphaearth,temporal,173,b395_713,20,1,1,0,0.05
alphaearth,temporal,173,b395_714,20,2,2,0,0.1
alphaearth,temporal,173,b395_715,20,3,5,0,0.15
alphaearth,temporal,173,b395_716,20,2,6,1,0.1
alphaearth,temporal,173,b395_717,20,1,2,1,0.05
alphaearth,temporal,173,b395_718,20,1,3,1,0.05
alphaearth,temporal,173,b395_719,20,3,3,2,0.15
alphaearth,temporal,173,b395_720,20,1,2,1,0.05
alphaearth,temporal,173,b395_721,20,2,4,1,0.1
alphaearth,temporal,173,b395_722,20,3,4,2,0.15
alphaearth,temporal,173,b395_723,20,4,0,0,0.2
alphaearth,temporal,173,b396_714,20,0,0,0,0.0
alphaearth,temporal,173,b396_715,20,0,0,0,0.0
alphaearth,temporal,173,b396_716,20,1,4,1,0.05
alphaearth,temporal,173,b396_717,20,2,5,2,0.1
alphaearth,temporal,173,b396_718,20,3,4,3,0.15
alphaearth,temporal,173,b396_719,20,1,3,1,0.05
alphaearth,temporal,173,b396_720,20,0,0,0,0.0
alphaearth,temporal,173,b396_721,20,0,0,0,0.0
alphaearth,temporal,173,b397_714,20,2,6,1,0.1
alphaearth,temporal,173,b397_715,20,3,8,3,0.15
alphaearth,temporal,173,b397_716,20,2,3,2,0.1
alphaearth,temporal,173,b397_717,20,1,0,0,0.05
alphaearth,temporal,173,b397_718,20,3,2,2,0.15
alphaearth,temporal,173,b397_719,20,0,3,0,0.0
alphaearth,temporal,173,b397_720,20,2,4,2,0.1
alphaearth,temporal,173,b397_721,20,2,4,2,0.1
alphaearth,temporal,173,b398_714,20,2,5,1,0.1
alphaearth,temporal,173,b398_715,20,1,9,1,0.05
alphaearth,temporal,173,b398_716,20,3,2,1,0.15
alphaearth,temporal,173,b398_717,20,3,3,3,0.15
alphaearth,temporal,173,b398_718,20,3,3,1,0.15
alphaearth,temporal,173,b398_719,20,2,2,0,0.1
alphaearth,temporal,173,b398_720,20,3,2,1,0.15
alphaearth,temporal,173,b399_714,20,1,1,1,0.05
alphaearth,temporal,173,b399_715,20,1,5,1,0.05
alphaearth,temporal,173,b399_716,20,1,0,0,0.05
alphaearth,temporal,173,b399_717,20,0,1,0,0.0
alphaearth,temporal,173,b399_718,20,4,5,2,0.2
alphaearth,temporal,173,b399_719,20,0,1,0,0.0
alphaearth,temporal,173,b400_715,20,7,11,7,0.35
alphaearth,temporal,173,b400_716,20,1,6,0,0.05
alphaearth,temporal,173,b400_717,20,0,3,0,0.0
alphaearth,temporal,173,b400_718,20,1,3,1,0.05
alphaearth,temporal,173,b400_719,20,1,3,1,0.05
alphaearth,temporal,173,b400_720,20,3,7,2,0.15
alphaearth,temporal,173,b401_717,20,0,0,0,0.0
sentinel,exploratory,11,b383_713,20,1,3,1,0.05
sentinel,exploratory,11,b383_714,20,2,4,2,0.1
sentinel,exploratory,11,b383_718,20,0,5,0,0.0
sentinel,exploratory,11,b383_719,20,2,4,1,0.1
sentinel,exploratory,11,b384_712,20,0,2,0,0.0
sentinel,exploratory,11,b384_713,20,0,0,0,0.0
sentinel,exploratory,11,b384_714,20,1,2,1,0.05
sentinel,exploratory,11,b384_715,20,1,1,0,0.05
sentinel,exploratory,11,b384_716,20,0,1,0,0.0
sentinel,exploratory,11,b384_717,20,3,4,3,0.15
sentinel,exploratory,11,b384_718,20,2,2,1,0.1
sentinel,exploratory,11,b384_719,20,1,2,1,0.05
sentinel,exploratory,11,b384_720,20,1,2,1,0.05
sentinel,exploratory,11,b384_721,20,0,2,0,0.0
sentinel,exploratory,11,b385_712,20,1,2,0,0.05
sentinel,exploratory,11,b385_713,20,1,1,1,0.05
sentinel,exploratory,11,b385_714,20,0,0,0,0.0
sentinel,exploratory,11,b385_715,20,1,5,0,0.05
sentinel,exploratory,11,b385_716,20,0,0,0,0.0
sentinel,exploratory,11,b385_717,20,1,1,1,0.05
sentinel,exploratory,11,b385_718,20,4,5,3,0.2
sentinel,exploratory,11,b385_719,20,1,6,1,0.05
sentinel,exploratory,11,b385_720,20,3,2,2,0.15
sentinel,exploratory,11,b385_721,20,0,0,0,0.0
sentinel,exploratory,11,b385_722,20,1,1,1,0.05
sentinel,exploratory,11,b385_723,20,0,4,0,0.0
sentinel,exploratory,11,b386_712,20,1,3,0,0.05
sentinel,exploratory,11,b386_713,20,2,1,0,0.1
sentinel,exploratory,11,b386_714,20,0,0,0,0.0
sentinel,exploratory,11,b386_715,20,0,1,0,0.0
sentinel,exploratory,11,b386_716,20,0,1,0,0.0
sentinel,exploratory,11,b386_717,20,0,2,0,0.0
sentinel,exploratory,11,b386_718,20,2,4,2,0.1
sentinel,exploratory,11,b386_719,20,1,3,0,0.05
sentinel,exploratory,11,b386_720,20,0,2,0,0.0
sentinel,exploratory,11,b386_721,20,1,2,1,0.05
sentinel,exploratory,11,b386_722,20,1,3,1,0.05
sentinel,exploratory,11,b386_723,20,2,3,2,0.1
sentinel,exploratory,11,b386_724,20,2,14,2,0.1
sentinel,exploratory,11,b387_711,20,0,4,0,0.0
sentinel,exploratory,11,b387_712,20,0,2,0,0.0
sentinel,exploratory,11,b387_713,20,2,3,0,0.1
sentinel,exploratory,11,b387_714,20,2,1,0,0.1
sentinel,exploratory,11,b387_715,20,1,3,1,0.05
sentinel,exploratory,11,b387_716,20,2,2,1,0.1
sentinel,exploratory,11,b387_717,20,0,1,0,0.0
sentinel,exploratory,11,b387_718,20,2,2,2,0.1
sentinel,exploratory,11,b387_719,20,1,1,1,0.05
sentinel,exploratory,11,b387_720,20,0,1,0,0.0
sentinel,exploratory,11,b387_721,20,1,2,1,0.05
sentinel,exploratory,11,b387_722,20,1,2,1,0.05
sentinel,exploratory,11,b387_723,20,0,1,0,0.0
sentinel,exploratory,11,b387_724,20,0,7,0,0.0
sentinel,exploratory,11,b388_710,20,1,7,1,0.05
sentinel,exploratory,11,b388_711,20,0,0,0,0.0
sentinel,exploratory,11,b388_712,20,0,1,0,0.0
sentinel,exploratory,11,b388_713,20,1,2,1,0.05
sentinel,exploratory,11,b388_714,20,1,1,1,0.05
sentinel,exploratory,11,b388_715,20,0,0,0,0.0
sentinel,exploratory,11,b388_716,20,1,2,1,0.05
sentinel,exploratory,11,b388_717,20,2,3,2,0.1
sentinel,exploratory,11,b388_718,20,0,0,0,0.0
sentinel,exploratory,11,b388_719,20,2,2,2,0.1
sentinel,exploratory,11,b388_720,20,2,2,2,0.1
sentinel,exploratory,11,b388_721,20,1,1,1,0.05
sentinel,exploratory,11,b388_722,20,1,2,1,0.05
sentinel,exploratory,11,b388_723,20,0,1,0,0.0
sentinel,exploratory,11,b388_724,20,1,4,1,0.05
sentinel,exploratory,11,b388_725,20,0,3,0,0.0
sentinel,exploratory,11,b388_726,20,2,5,2,0.1
sentinel,exploratory,11,b389_710,20,1,6,0,0.05
sentinel,exploratory,11,b389_711,20,1,3,1,0.05
sentinel,exploratory,11,b389_712,20,2,4,2,0.1
sentinel,exploratory,11,b389_713,20,0,2,0,0.0
sentinel,exploratory,11,b389_714,20,0,2,0,0.0
sentinel,exploratory,11,b389_715,20,0,1,0,0.0
sentinel,exploratory,11,b389_716,20,1,2,1,0.05
sentinel,exploratory,11,b389_717,20,2,5,2,0.1
sentinel,exploratory,11,b389_718,20,1,1,1,0.05
sentinel,exploratory,11,b389_719,20,0,0,0,0.0
sentinel,exploratory,11,b389_720,20,0,1,0,0.0
sentinel,exploratory,11,b389_721,20,1,1,1,0.05
sentinel,exploratory,11,b389_722,20,2,2,1,0.1
sentinel,exploratory,11,b389_723,20,0,1,0,0.0
sentinel,exploratory,11,b389_724,20,1,3,1,0.05
sentinel,exploratory,11,b389_725,20,2,3,2,0.1
sentinel,exploratory,11,b389_726,20,1,3,1,0.05
sentinel,exploratory,11,b389_727,20,1,3,0,0.05
sentinel,exploratory,11,b390_710,20,0,0,0,0.0
sentinel,exploratory,11,b390_711,20,2,3,1,0.1
sentinel,exploratory,11,b390_712,20,2,2,2,0.1
sentinel,exploratory,11,b390_713,20,3,4,3,0.15
sentinel,exploratory,11,b390_714,20,0,1,0,0.0
sentinel,exploratory,11,b390_715,20,0,3,0,0.0
sentinel,exploratory,11,b390_716,20,2,4,2,0.1
sentinel,exploratory,11,b390_717,20,2,1,1,0.1
sentinel,exploratory,11,b390_718,20,1,1,1,0.05
sentinel,exploratory,11,b390_719,20,0,1,0,0.0
sentinel,exploratory,11,b390_720,20,0,0,0,0.0
sentinel,exploratory,11,b390_721,20,2,3,2,0.1
sentinel,exploratory,11,b390_722,20,0,3,0,0.0
sentinel,exploratory,11,b390_723,20,2,5,2,0.1
sentinel,exploratory,11,b390_724,20,0,3,0,0.0
sentinel,exploratory,11,b390_725,20,0,0,0,0.0
sentinel,exploratory,11,b390_726,20,4,10,4,0.2
sentinel,exploratory,11,b391_710,20,1,3,1,0.05
sentinel,exploratory,11,b391_711,20,2,7,2,0.1
sentinel,exploratory,11,b391_712,20,2,4,2,0.1
sentinel,exploratory,11,b391_713,20,0,2,0,0.0
sentinel,exploratory,11,b391_714,20,1,1,1,0.05
sentinel,exploratory,11,b391_715,20,3,3,3,0.15
sentinel,exploratory,11,b391_716,20,1,3,1,0.05
sentinel,exploratory,11,b391_717,20,2,3,2,0.1
sentinel,exploratory,11,b391_718,20,1,3,1,0.05
sentinel,exploratory,11,b391_719,20,4,4,3,0.2
sentinel,exploratory,11,b391_720,20,1,4,1,0.05
sentinel,exploratory,11,b391_721,20,2,5,2,0.1
sentinel,exploratory,11,b391_722,20,0,4,0,0.0
sentinel,exploratory,11,b391_723,20,0,2,0,0.0
sentinel,exploratory,11,b391_724,20,1,1,0,0.05
sentinel,exploratory,11,b391_725,20,0,4,0,0.0
sentinel,exploratory,11,b391_726,20,1,1,0,0.05
sentinel,exploratory,11,b392_711,20,0,2,0,0.0
sentinel,exploratory,11,b392_712,20,1,8,1,0.05
sentinel,exploratory,11,b392_713,20,5,10,5,0.25
sentinel,exploratory,11,b392_714,20,0,2,0,0.0
sentinel,exploratory,11,b392_715,20,3,1,0,0.15
sentinel,exploratory,11,b392_716,20,2,1,0,0.1
sentinel,exploratory,11,b392_717,20,1,0,0,0.05
sentinel,exploratory,11,b392_718,20,1,3,1,0.05
sentinel,exploratory,11,b392_719,20,1,4,1,0.05
sentinel,exploratory,11,b392_720,20,3,4,2,0.15
sentinel,exploratory,11,b392_721,20,1,5,1,0.05
sentinel,exploratory,11,b392_722,20,1,5,1,0.05
sentinel,exploratory,11,b392_723,20,1,2,1,0.05
sentinel,exploratory,11,b392_724,20,1,7,1,0.05
sentinel,exploratory,11,b392_725,20,0,3,0,0.0
sentinel,exploratory,11,b392_726,20,2,3,1,0.1
sentinel,exploratory,11,b393_711,20,0,2,0,0.0
sentinel,exploratory,11,b393_712,20,1,3,1,0.05
sentinel,exploratory,11,b393_713,20,2,7,2,0.1
sentinel,exploratory,11,b393_714,20,1,1,0,0.05
sentinel,exploratory,11,b393_715,20,0,0,0,0.0
sentinel,exploratory,11,b393_716,20,0,1,0,0.0
sentinel,exploratory,11,b393_717,20,0,1,0,0.0
sentinel,exploratory,11,b393_718,20,1,3,1,0.05
sentinel,exploratory,11,b393_719,20,2,3,2,0.1
sentinel,exploratory,11,b393_720,20,1,1,0,0.05
sentinel,exploratory,11,b393_721,20,1,6,1,0.05
sentinel,exploratory,11,b393_722,20,0,2,0,0.0
sentinel,exploratory,11,b393_723,20,0,4,0,0.0
sentinel,exploratory,11,b393_724,20,0,4,0,0.0
sentinel,exploratory,11,b393_725,20,5,6,4,0.25
sentinel,exploratory,11,b394_711,20,5,9,5,0.25
sentinel,exploratory,11,b394_712,20,2,6,2,0.1
sentinel,exploratory,11,b394_713,20,0,1,0,0.0
sentinel,exploratory,11,b394_714,20,0,2,0,0.0
sentinel,exploratory,11,b394_715,20,0,0,0,0.0
sentinel,exploratory,11,b394_716,20,1,4,0,0.05
sentinel,exploratory,11,b394_717,20,1,3,1,0.05
sentinel,exploratory,11,b394_718,20,1,4,1,0.05
sentinel,exploratory,11,b394_719,20,0,3,0,0.0
sentinel,exploratory,11,b394_720,20,2,5,2,0.1
sentinel,exploratory,11,b394_721,20,1,5,0,0.05
sentinel,exploratory,11,b394_722,20,1,4,1,0.05
sentinel,exploratory,11,b394_723,20,1,4,1,0.05
sentinel,exploratory,11,b395_712,20,2,5,1,0.1
sentinel,exploratory,11,b395_713,20,1,2,0,0.05
sentinel,exploratory,11,b395_714,20,0,3,0,0.0
sentinel,exploratory,11,b395_715,20,1,5,1,0.05
sentinel,exploratory,11,b395_716,20,2,4,2,0.1
sentinel,exploratory,11,b395_717,20,4,4,3,0.2
sentinel,exploratory,11,b395_718,20,2,6,2,0.1
sentinel,exploratory,11,b395_719,20,2,5,2,0.1
sentinel,exploratory,11,b395_720,20,2,6,2,0.1
sentinel,exploratory,11,b395_721,20,1,7,1,0.05
sentinel,exploratory,11,b395_722,20,2,7,1,0.1
sentinel,exploratory,11,b395_723,20,1,0,0,0.05
sentinel,exploratory,11,b396_714,20,0,2,0,0.0
sentinel,exploratory,11,b396_715,20,1,3,1,0.05
sentinel,exploratory,11,b396_716,20,1,9,1,0.05
sentinel,exploratory,11,b396_717,20,3,7,3,0.15
sentinel,exploratory,11,b396_718,20,2,5,2,0.1
sentinel,exploratory,11,b396_719,20,5,7,4,0.25
sentinel,exploratory,11,b396_720,20,2,2,1,0.1
sentinel,exploratory,11,b396_721,20,6,11,6,0.3
sentinel,exploratory,11,b397_714,20,0,7,0,0.0
sentinel,exploratory,11,b397_715,20,1,11,1,0.05
sentinel,exploratory,11,b397_716,20,1,5,1,0.05
sentinel,exploratory,11,b397_717,20,1,3,1,0.05
sentinel,exploratory,11,b397_718,20,1,4,1,0.05
sentinel,exploratory,11,b397_719,20,2,4,2,0.1
sentinel,exploratory,11,b397_720,20,3,5,3,0.15
sentinel,exploratory,11,b397_721,20,3,7,3,0.15
sentinel,exploratory,11,b398_714,20,1,4,1,0.05
sentinel,exploratory,11,b398_715,20,3,10,2,0.15
sentinel,exploratory,11,b398_716,20,1,2,1,0.05
sentinel,exploratory,11,b398_717,20,0,3,0,0.0
sentinel,exploratory,11,b398_718,20,2,4,2,0.1
sentinel,exploratory,11,b398_719,20,0,5,0,0.0
sentinel,exploratory,11,b398_720,20,3,4,2,0.15
sentinel,exploratory,11,b399_714,20,0,0,0,0.0
sentinel,exploratory,11,b399_715,20,0,5,0,0.0
sentinel,exploratory,11,b399_716,20,2,1,0,0.1
sentinel,exploratory,11,b399_717,20,0,3,0,0.0
sentinel,exploratory,11,b399_718,20,4,7,2,0.2
sentinel,exploratory,11,b399_719,20,0,4,0,0.0
sentinel,exploratory,11,b400_715,20,4,10,4,0.2
sentinel,exploratory,11,b400_716,20,3,6,3,0.15
sentinel,exploratory,11,b400_717,20,2,6,2,0.1
sentinel,exploratory,11,b400_718,20,1,3,1,0.05
sentinel,exploratory,11,b400_719,20,0,3,0,0.0
sentinel,exploratory,11,b400_720,20,0,4,0,0.0
sentinel,exploratory,11,b401_717,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b383_713,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b383_714,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b383_718,20,2,7,2,0.1
sentinel,spectral_corroborated,11,b383_719,20,1,3,0,0.05
sentinel,spectral_corroborated,11,b384_712,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b384_713,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b384_714,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b384_715,20,1,1,0,0.05
sentinel,spectral_corroborated,11,b384_716,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b384_717,20,1,4,1,0.05
sentinel,spectral_corroborated,11,b384_718,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b384_719,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b384_720,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b384_721,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b385_712,20,1,2,0,0.05
sentinel,spectral_corroborated,11,b385_713,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b385_714,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b385_715,20,1,5,0,0.05
sentinel,spectral_corroborated,11,b385_716,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b385_717,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b385_718,20,2,5,1,0.1
sentinel,spectral_corroborated,11,b385_719,20,2,7,2,0.1
sentinel,spectral_corroborated,11,b385_720,20,2,3,2,0.1
sentinel,spectral_corroborated,11,b385_721,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b385_722,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b385_723,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b386_712,20,1,3,0,0.05
sentinel,spectral_corroborated,11,b386_713,20,1,1,0,0.05
sentinel,spectral_corroborated,11,b386_714,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b386_715,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b386_716,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b386_717,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b386_718,20,2,4,2,0.1
sentinel,spectral_corroborated,11,b386_719,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b386_720,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b386_721,20,2,2,1,0.1
sentinel,spectral_corroborated,11,b386_722,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b386_723,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b386_724,20,1,14,1,0.05
sentinel,spectral_corroborated,11,b387_711,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b387_712,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b387_713,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b387_714,20,2,1,0,0.1
sentinel,spectral_corroborated,11,b387_715,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b387_716,20,1,2,0,0.05
sentinel,spectral_corroborated,11,b387_717,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b387_718,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b387_719,20,1,1,1,0.05
sentinel,spectral_corroborated,11,b387_720,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b387_721,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b387_722,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b387_723,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b387_724,20,1,7,1,0.05
sentinel,spectral_corroborated,11,b388_710,20,0,6,0,0.0
sentinel,spectral_corroborated,11,b388_711,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b388_712,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b388_713,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b388_714,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b388_715,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b388_716,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b388_717,20,2,4,2,0.1
sentinel,spectral_corroborated,11,b388_718,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b388_719,20,2,2,2,0.1
sentinel,spectral_corroborated,11,b388_720,20,2,2,2,0.1
sentinel,spectral_corroborated,11,b388_721,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b388_722,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b388_723,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b388_724,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b388_725,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b388_726,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b389_710,20,2,6,1,0.1
sentinel,spectral_corroborated,11,b389_711,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b389_712,20,2,4,2,0.1
sentinel,spectral_corroborated,11,b389_713,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b389_714,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b389_715,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b389_716,20,1,2,0,0.05
sentinel,spectral_corroborated,11,b389_717,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b389_718,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b389_719,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b389_720,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b389_721,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b389_722,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b389_723,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b389_724,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b389_725,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b389_726,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b389_727,20,1,3,0,0.05
sentinel,spectral_corroborated,11,b390_710,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b390_711,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b390_712,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b390_713,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b390_714,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b390_715,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b390_716,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b390_717,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b390_718,20,1,1,1,0.05
sentinel,spectral_corroborated,11,b390_719,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b390_720,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b390_721,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b390_722,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b390_723,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b390_724,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b390_725,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b390_726,20,1,9,1,0.05
sentinel,spectral_corroborated,11,b391_710,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b391_711,20,0,7,0,0.0
sentinel,spectral_corroborated,11,b391_712,20,2,4,2,0.1
sentinel,spectral_corroborated,11,b391_713,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b391_714,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b391_715,20,1,1,1,0.05
sentinel,spectral_corroborated,11,b391_716,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b391_717,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b391_718,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b391_719,20,2,5,2,0.1
sentinel,spectral_corroborated,11,b391_720,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b391_721,20,2,3,2,0.1
sentinel,spectral_corroborated,11,b391_722,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b391_723,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b391_724,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b391_725,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b391_726,20,1,1,0,0.05
sentinel,spectral_corroborated,11,b392_711,20,1,2,0,0.05
sentinel,spectral_corroborated,11,b392_712,20,0,8,0,0.0
sentinel,spectral_corroborated,11,b392_713,20,2,7,2,0.1
sentinel,spectral_corroborated,11,b392_714,20,1,2,0,0.05
sentinel,spectral_corroborated,11,b392_715,20,1,1,0,0.05
sentinel,spectral_corroborated,11,b392_716,20,1,1,0,0.05
sentinel,spectral_corroborated,11,b392_717,20,1,0,0,0.05
sentinel,spectral_corroborated,11,b392_718,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b392_719,20,1,4,1,0.05
sentinel,spectral_corroborated,11,b392_720,20,2,4,1,0.1
sentinel,spectral_corroborated,11,b392_721,20,2,5,2,0.1
sentinel,spectral_corroborated,11,b392_722,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b392_723,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b392_724,20,2,7,2,0.1
sentinel,spectral_corroborated,11,b392_725,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b392_726,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b393_711,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b393_712,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b393_713,20,3,8,3,0.15
sentinel,spectral_corroborated,11,b393_714,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b393_715,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b393_716,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b393_717,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b393_718,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b393_719,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b393_720,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b393_721,20,2,6,1,0.1
sentinel,spectral_corroborated,11,b393_722,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b393_723,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b393_724,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b393_725,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b394_711,20,0,8,0,0.0
sentinel,spectral_corroborated,11,b394_712,20,1,5,0,0.05
sentinel,spectral_corroborated,11,b394_713,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b394_714,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b394_715,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b394_716,20,1,4,0,0.05
sentinel,spectral_corroborated,11,b394_717,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b394_718,20,1,4,1,0.05
sentinel,spectral_corroborated,11,b394_719,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b394_720,20,1,6,1,0.05
sentinel,spectral_corroborated,11,b394_721,20,0,5,0,0.0
sentinel,spectral_corroborated,11,b394_722,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b394_723,20,1,4,1,0.05
sentinel,spectral_corroborated,11,b395_712,20,0,5,0,0.0
sentinel,spectral_corroborated,11,b395_713,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b395_714,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b395_715,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b395_716,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b395_717,20,1,4,1,0.05
sentinel,spectral_corroborated,11,b395_718,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b395_719,20,2,5,2,0.1
sentinel,spectral_corroborated,11,b395_720,20,2,5,2,0.1
sentinel,spectral_corroborated,11,b395_721,20,1,7,1,0.05
sentinel,spectral_corroborated,11,b395_722,20,1,7,1,0.05
sentinel,spectral_corroborated,11,b395_723,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b396_714,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b396_715,20,2,3,2,0.1
sentinel,spectral_corroborated,11,b396_716,20,1,10,1,0.05
sentinel,spectral_corroborated,11,b396_717,20,1,7,1,0.05
sentinel,spectral_corroborated,11,b396_718,20,1,5,0,0.05
sentinel,spectral_corroborated,11,b396_719,20,2,7,2,0.1
sentinel,spectral_corroborated,11,b396_720,20,1,2,1,0.05
sentinel,spectral_corroborated,11,b396_721,20,2,11,2,0.1
sentinel,spectral_corroborated,11,b397_714,20,0,7,0,0.0
sentinel,spectral_corroborated,11,b397_715,20,0,11,0,0.0
sentinel,spectral_corroborated,11,b397_716,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b397_717,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b397_718,20,1,4,0,0.05
sentinel,spectral_corroborated,11,b397_719,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b397_720,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b397_721,20,0,6,0,0.0
sentinel,spectral_corroborated,11,b398_714,20,1,3,1,0.05
sentinel,spectral_corroborated,11,b398_715,20,0,9,0,0.0
sentinel,spectral_corroborated,11,b398_716,20,0,2,0,0.0
sentinel,spectral_corroborated,11,b398_717,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b398_718,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b398_719,20,2,5,2,0.1
sentinel,spectral_corroborated,11,b398_720,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b399_714,20,0,0,0,0.0
sentinel,spectral_corroborated,11,b399_715,20,0,5,0,0.0
sentinel,spectral_corroborated,11,b399_716,20,0,1,0,0.0
sentinel,spectral_corroborated,11,b399_717,20,0,3,0,0.0
sentinel,spectral_corroborated,11,b399_718,20,2,7,1,0.1
sentinel,spectral_corroborated,11,b399_719,20,1,5,1,0.05
sentinel,spectral_corroborated,11,b400_715,20,0,6,0,0.0
sentinel,spectral_corroborated,11,b400_716,20,2,6,2,0.1
sentinel,spectral_corroborated,11,b400_717,20,0,5,0,0.0
sentinel,spectral_corroborated,11,b400_718,20,2,3,2,0.1
sentinel,spectral_corroborated,11,b400_719,20,2,3,1,0.1
sentinel,spectral_corroborated,11,b400_720,20,0,4,0,0.0
sentinel,spectral_corroborated,11,b401_717,20,0,0,0,0.0
sentinel,temporal,23,b383_713,20,3,3,0,0.15
sentinel,temporal,23,b383_714,20,1,5,1,0.05
sentinel,temporal,23,b383_718,20,2,7,2,0.1
sentinel,temporal,23,b383_719,20,11,9,7,0.55
sentinel,temporal,23,b384_712,20,3,2,0,0.15
sentinel,temporal,23,b384_713,20,3,0,0,0.15
sentinel,temporal,23,b384_714,20,4,2,1,0.2
sentinel,temporal,23,b384_715,20,3,1,1,0.15
sentinel,temporal,23,b384_716,20,8,1,1,0.4
sentinel,temporal,23,b384_717,20,4,4,2,0.2
sentinel,temporal,23,b384_718,20,4,1,0,0.2
sentinel,temporal,23,b384_719,20,3,2,0,0.15
sentinel,temporal,23,b384_720,20,9,4,3,0.45
sentinel,temporal,23,b384_721,20,6,2,1,0.3
sentinel,temporal,23,b385_712,20,5,3,2,0.25
sentinel,temporal,23,b385_713,20,1,1,1,0.05
sentinel,temporal,23,b385_714,20,1,0,0,0.05
sentinel,temporal,23,b385_715,20,5,5,1,0.25
sentinel,temporal,23,b385_716,20,2,0,0,0.1
sentinel,temporal,23,b385_717,20,1,1,0,0.05
sentinel,temporal,23,b385_718,20,8,5,4,0.4
sentinel,temporal,23,b385_719,20,4,7,3,0.2
sentinel,temporal,23,b385_720,20,2,3,2,0.1
sentinel,temporal,23,b385_721,20,4,0,0,0.2
sentinel,temporal,23,b385_722,20,6,3,3,0.3
sentinel,temporal,23,b385_723,20,2,4,1,0.1
sentinel,temporal,23,b386_712,20,6,3,0,0.3
sentinel,temporal,23,b386_713,20,3,1,0,0.15
sentinel,temporal,23,b386_714,20,0,0,0,0.0
sentinel,temporal,23,b386_715,20,4,1,0,0.2
sentinel,temporal,23,b386_716,20,3,1,0,0.15
sentinel,temporal,23,b386_717,20,2,2,2,0.1
sentinel,temporal,23,b386_718,20,4,3,2,0.2
sentinel,temporal,23,b386_719,20,3,3,1,0.15
sentinel,temporal,23,b386_720,20,4,2,2,0.2
sentinel,temporal,23,b386_721,20,5,3,2,0.25
sentinel,temporal,23,b386_722,20,1,2,0,0.05
sentinel,temporal,23,b386_723,20,7,3,2,0.35
sentinel,temporal,23,b386_724,20,6,14,4,0.3
sentinel,temporal,23,b387_711,20,4,6,3,0.2
sentinel,temporal,23,b387_712,20,2,3,2,0.1
sentinel,temporal,23,b387_713,20,3,3,1,0.15
sentinel,temporal,23,b387_714,20,2,1,0,0.1
sentinel,temporal,23,b387_715,20,1,2,1,0.05
sentinel,temporal,23,b387_716,20,5,2,1,0.25
sentinel,temporal,23,b387_717,20,1,1,1,0.05
sentinel,temporal,23,b387_718,20,1,0,0,0.05
sentinel,temporal,23,b387_719,20,0,0,0,0.0
sentinel,temporal,23,b387_720,20,4,1,0,0.2
sentinel,temporal,23,b387_721,20,2,1,1,0.1
sentinel,temporal,23,b387_722,20,3,1,0,0.15
sentinel,temporal,23,b387_723,20,3,2,1,0.15
sentinel,temporal,23,b387_724,20,1,7,1,0.05
sentinel,temporal,23,b388_710,20,7,7,2,0.35
sentinel,temporal,23,b388_711,20,4,1,1,0.2
sentinel,temporal,23,b388_712,20,2,1,0,0.1
sentinel,temporal,23,b388_713,20,3,2,1,0.15
sentinel,temporal,23,b388_714,20,3,1,1,0.15
sentinel,temporal,23,b388_715,20,1,0,0,0.05
sentinel,temporal,23,b388_716,20,1,1,1,0.05
sentinel,temporal,23,b388_717,20,4,4,3,0.2
sentinel,temporal,23,b388_718,20,3,0,0,0.15
sentinel,temporal,23,b388_719,20,1,1,1,0.05
sentinel,temporal,23,b388_720,20,3,2,1,0.15
sentinel,temporal,23,b388_721,20,1,0,0,0.05
sentinel,temporal,23,b388_722,20,1,2,0,0.05
sentinel,temporal,23,b388_723,20,2,1,1,0.1
sentinel,temporal,23,b388_724,20,0,3,0,0.0
sentinel,temporal,23,b388_725,20,7,4,3,0.35
sentinel,temporal,23,b388_726,20,7,5,2,0.35
sentinel,temporal,23,b389_710,20,3,6,0,0.15
sentinel,temporal,23,b389_711,20,2,3,1,0.1
sentinel,temporal,23,b389_712,20,2,3,1,0.1
sentinel,temporal,23,b389_713,20,2,2,1,0.1
sentinel,temporal,23,b389_714,20,4,2,1,0.2
sentinel,temporal,23,b389_715,20,4,2,1,0.2
sentinel,temporal,23,b389_716,20,3,2,2,0.15
sentinel,temporal,23,b389_717,20,4,5,3,0.2
sentinel,temporal,23,b389_718,20,1,0,0,0.05
sentinel,temporal,23,b389_719,20,3,0,0,0.15
sentinel,temporal,23,b389_720,20,3,1,0,0.15
sentinel,temporal,23,b389_721,20,3,1,1,0.15
sentinel,temporal,23,b389_722,20,3,3,2,0.15
sentinel,temporal,23,b389_723,20,3,1,1,0.15
sentinel,temporal,23,b389_724,20,6,3,2,0.3
sentinel,temporal,23,b389_725,20,4,2,1,0.2
sentinel,temporal,23,b389_726,20,3,3,1,0.15
sentinel,temporal,23,b389_727,20,3,4,1,0.15
sentinel,temporal,23,b390_710,20,1,0,0,0.05
sentinel,temporal,23,b390_711,20,1,3,1,0.05
sentinel,temporal,23,b390_712,20,3,2,1,0.15
sentinel,temporal,23,b390_713,20,3,3,2,0.15
sentinel,temporal,23,b390_714,20,2,1,0,0.1
sentinel,temporal,23,b390_715,20,2,3,1,0.1
sentinel,temporal,23,b390_716,20,3,3,2,0.15
sentinel,temporal,23,b390_717,20,4,1,1,0.2
sentinel,temporal,23,b390_718,20,3,2,2,0.15
sentinel,temporal,23,b390_719,20,1,1,0,0.05
sentinel,temporal,23,b390_720,20,2,0,0,0.1
sentinel,temporal,23,b390_721,20,5,2,1,0.25
sentinel,temporal,23,b390_722,20,3,3,1,0.15
sentinel,temporal,23,b390_723,20,4,3,0,0.2
sentinel,temporal,23,b390_724,20,3,3,0,0.15
sentinel,temporal,23,b390_725,20,4,1,1,0.2
sentinel,temporal,23,b390_726,20,6,9,4,0.3
sentinel,temporal,23,b391_710,20,5,3,3,0.25
sentinel,temporal,23,b391_711,20,9,7,5,0.45
sentinel,temporal,23,b391_712,20,5,5,3,0.25
sentinel,temporal,23,b391_713,20,3,3,1,0.15
sentinel,temporal,23,b391_714,20,2,0,0,0.1
sentinel,temporal,23,b391_715,20,4,1,1,0.2
sentinel,temporal,23,b391_716,20,1,2,0,0.05
sentinel,temporal,23,b391_717,20,5,1,0,0.25
sentinel,temporal,23,b391_718,20,4,3,3,0.2
sentinel,temporal,23,b391_719,20,5,5,4,0.25
sentinel,temporal,23,b391_720,20,3,4,2,0.15
sentinel,temporal,23,b391_721,20,3,4,2,0.15
sentinel,temporal,23,b391_722,20,3,5,2,0.15
sentinel,temporal,23,b391_723,20,3,2,0,0.15
sentinel,temporal,23,b391_724,20,1,1,0,0.05
sentinel,temporal,23,b391_725,20,2,5,1,0.1
sentinel,temporal,23,b391_726,20,3,1,1,0.15
sentinel,temporal,23,b392_711,20,2,2,0,0.1
sentinel,temporal,23,b392_712,20,5,8,3,0.25
sentinel,temporal,23,b392_713,20,3,7,3,0.15
sentinel,temporal,23,b392_714,20,4,2,1,0.2
sentinel,temporal,23,b392_715,20,3,1,1,0.15
sentinel,temporal,23,b392_716,20,6,1,1,0.3
sentinel,temporal,23,b392_717,20,3,0,0,0.15
sentinel,temporal,23,b392_718,20,4,2,1,0.2
sentinel,temporal,23,b392_719,20,3,3,1,0.15
sentinel,temporal,23,b392_720,20,1,4,1,0.05
sentinel,temporal,23,b392_721,20,6,5,2,0.3
sentinel,temporal,23,b392_722,20,6,4,3,0.3
sentinel,temporal,23,b392_723,20,3,1,1,0.15
sentinel,temporal,23,b392_724,20,6,7,3,0.3
sentinel,temporal,23,b392_725,20,5,3,2,0.25
sentinel,temporal,23,b392_726,20,9,6,5,0.45
sentinel,temporal,23,b393_711,20,2,2,0,0.1
sentinel,temporal,23,b393_712,20,5,3,3,0.25
sentinel,temporal,23,b393_713,20,5,7,4,0.25
sentinel,temporal,23,b393_714,20,5,1,0,0.25
sentinel,temporal,23,b393_715,20,3,1,1,0.15
sentinel,temporal,23,b393_716,20,5,3,3,0.25
sentinel,temporal,23,b393_717,20,2,2,1,0.1
sentinel,temporal,23,b393_718,20,8,3,2,0.4
sentinel,temporal,23,b393_719,20,2,3,0,0.1
sentinel,temporal,23,b393_720,20,3,1,1,0.15
sentinel,temporal,23,b393_721,20,1,6,0,0.05
sentinel,temporal,23,b393_722,20,4,2,0,0.2
sentinel,temporal,23,b393_723,20,3,4,1,0.15
sentinel,temporal,23,b393_724,20,2,4,0,0.1
sentinel,temporal,23,b393_725,20,5,3,0,0.25
sentinel,temporal,23,b394_711,20,8,8,6,0.4
sentinel,temporal,23,b394_712,20,6,5,4,0.3
sentinel,temporal,23,b394_713,20,5,1,0,0.25
sentinel,temporal,23,b394_714,20,5,2,2,0.25
sentinel,temporal,23,b394_715,20,2,2,2,0.1
sentinel,temporal,23,b394_716,20,8,4,2,0.4
sentinel,temporal,23,b394_717,20,0,2,0,0.0
sentinel,temporal,23,b394_718,20,5,4,2,0.25
sentinel,temporal,23,b394_719,20,3,3,1,0.15
sentinel,temporal,23,b394_720,20,4,7,3,0.2
sentinel,temporal,23,b394_721,20,7,6,3,0.35
sentinel,temporal,23,b394_722,20,2,4,1,0.1
sentinel,temporal,23,b394_723,20,5,4,2,0.25
sentinel,temporal,23,b395_712,20,7,6,4,0.35
sentinel,temporal,23,b395_713,20,4,2,1,0.2
sentinel,temporal,23,b395_714,20,3,3,1,0.15
sentinel,temporal,23,b395_715,20,5,6,4,0.25
sentinel,temporal,23,b395_716,20,1,3,0,0.05
sentinel,temporal,23,b395_717,20,6,4,3,0.3
sentinel,temporal,23,b395_718,20,2,5,2,0.1
sentinel,temporal,23,b395_719,20,6,5,2,0.3
sentinel,temporal,23,b395_720,20,2,4,1,0.1
sentinel,temporal,23,b395_721,20,5,9,3,0.25
sentinel,temporal,23,b395_722,20,4,7,2,0.2
sentinel,temporal,23,b395_723,20,5,0,0,0.25
sentinel,temporal,23,b396_714,20,1,2,1,0.05
sentinel,temporal,23,b396_715,20,5,4,2,0.25
sentinel,temporal,23,b396_716,20,8,11,7,0.4
sentinel,temporal,23,b396_717,20,7,7,3,0.35
sentinel,temporal,23,b396_718,20,8,5,3,0.4
sentinel,temporal,23,b396_719,20,5,7,4,0.25
sentinel,temporal,23,b396_720,20,2,2,1,0.1
sentinel,temporal,23,b396_721,20,2,10,2,0.1
sentinel,temporal,23,b397_714,20,3,7,3,0.15
sentinel,temporal,23,b397_715,20,4,11,3,0.2
sentinel,temporal,23,b397_716,20,3,4,1,0.15
sentinel,temporal,23,b397_717,20,0,2,0,0.0
sentinel,temporal,23,b397_718,20,4,4,1,0.2
sentinel,temporal,23,b397_719,20,4,4,2,0.2
sentinel,temporal,23,b397_720,20,1,4,1,0.05
sentinel,temporal,23,b397_721,20,3,7,2,0.15
sentinel,temporal,23,b398_714,20,5,4,2,0.25
sentinel,temporal,23,b398_715,20,2,10,1,0.1
sentinel,temporal,23,b398_716,20,2,2,1,0.1
sentinel,temporal,23,b398_717,20,6,4,4,0.3
sentinel,temporal,23,b398_718,20,4,4,2,0.2
sentinel,temporal,23,b398_719,20,2,5,1,0.1
sentinel,temporal,23,b398_720,20,8,5,4,0.4
sentinel,temporal,23,b399_714,20,5,1,1,0.25
sentinel,temporal,23,b399_715,20,5,5,3,0.25
sentinel,temporal,23,b399_716,20,4,1,1,0.2
sentinel,temporal,23,b399_717,20,4,4,2,0.2
sentinel,temporal,23,b399_718,20,5,7,2,0.25
sentinel,temporal,23,b399_719,20,4,6,3,0.2
sentinel,temporal,23,b400_715,20,6,7,4,0.3
sentinel,temporal,23,b400_716,20,9,6,5,0.45
sentinel,temporal,23,b400_717,20,6,5,3,0.3
sentinel,temporal,23,b400_718,20,7,3,2,0.35
sentinel,temporal,23,b400_719,20,3,4,2,0.15
sentinel,temporal,23,b400_720,20,6,4,0,0.3
sentinel,temporal,23,b401_717,20,2,0,0,0.1
sentinel,temporal,173,b383_713,20,3,3,2,0.15
sentinel,temporal,173,b383_714,20,3,4,2,0.15
sentinel,temporal,173,b383_718,20,4,6,3,0.2
sentinel,temporal,173,b383_719,20,10,3,3,0.5
sentinel,temporal,173,b384_712,20,1,2,0,0.05
sentinel,temporal,173,b384_713,20,4,0,0,0.2
sentinel,temporal,173,b384_714,20,4,1,0,0.2
sentinel,temporal,173,b384_715,20,5,1,1,0.25
sentinel,temporal,173,b384_716,20,7,1,1,0.35
sentinel,temporal,173,b384_717,20,2,4,0,0.1
sentinel,temporal,173,b384_718,20,3,1,0,0.15
sentinel,temporal,173,b384_719,20,3,2,2,0.15
sentinel,temporal,173,b384_720,20,6,2,1,0.3
sentinel,temporal,173,b384_721,20,3,2,0,0.15
sentinel,temporal,173,b385_712,20,6,3,3,0.3
sentinel,temporal,173,b385_713,20,3,1,1,0.15
sentinel,temporal,173,b385_714,20,0,0,0,0.0
sentinel,temporal,173,b385_715,20,6,6,2,0.3
sentinel,temporal,173,b385_716,20,4,1,1,0.2
sentinel,temporal,173,b385_717,20,3,1,0,0.15
sentinel,temporal,173,b385_718,20,5,4,3,0.25
sentinel,temporal,173,b385_719,20,5,8,5,0.25
sentinel,temporal,173,b385_720,20,6,3,3,0.3
sentinel,temporal,173,b385_721,20,4,0,0,0.2
sentinel,temporal,173,b385_722,20,4,1,1,0.2
sentinel,temporal,173,b385_723,20,5,6,4,0.25
sentinel,temporal,173,b386_712,20,2,3,1,0.1
sentinel,temporal,173,b386_713,20,3,1,0,0.15
sentinel,temporal,173,b386_714,20,1,0,0,0.05
sentinel,temporal,173,b386_715,20,1,1,0,0.05
sentinel,temporal,173,b386_716,20,1,1,0,0.05
sentinel,temporal,173,b386_717,20,1,2,1,0.05
sentinel,temporal,173,b386_718,20,4,3,3,0.2
sentinel,temporal,173,b386_719,20,2,4,1,0.1
sentinel,temporal,173,b386_720,20,2,2,1,0.1
sentinel,temporal,173,b386_721,20,4,3,2,0.2
sentinel,temporal,173,b386_722,20,1,3,1,0.05
sentinel,temporal,173,b386_723,20,7,4,4,0.35
sentinel,temporal,173,b386_724,20,4,14,4,0.2
sentinel,temporal,173,b387_711,20,3,5,1,0.15
sentinel,temporal,173,b387_712,20,2,2,0,0.1
sentinel,temporal,173,b387_713,20,5,3,2,0.25
sentinel,temporal,173,b387_714,20,2,1,1,0.1
sentinel,temporal,173,b387_715,20,2,2,1,0.1
sentinel,temporal,173,b387_716,20,4,3,1,0.2
sentinel,temporal,173,b387_717,20,0,1,0,0.0
sentinel,temporal,173,b387_718,20,5,1,1,0.25
sentinel,temporal,173,b387_719,20,0,0,0,0.0
sentinel,temporal,173,b387_720,20,5,2,1,0.25
sentinel,temporal,173,b387_721,20,0,1,0,0.0
sentinel,temporal,173,b387_722,20,4,2,1,0.2
sentinel,temporal,173,b387_723,20,2,2,1,0.1
sentinel,temporal,173,b387_724,20,3,7,2,0.15
sentinel,temporal,173,b388_710,20,9,7,2,0.45
sentinel,temporal,173,b388_711,20,2,0,0,0.1
sentinel,temporal,173,b388_712,20,2,1,0,0.1
sentinel,temporal,173,b388_713,20,2,2,1,0.1
sentinel,temporal,173,b388_714,20,1,1,1,0.05
sentinel,temporal,173,b388_715,20,1,1,1,0.05
sentinel,temporal,173,b388_716,20,1,1,1,0.05
sentinel,temporal,173,b388_717,20,7,6,6,0.35
sentinel,temporal,173,b388_718,20,1,0,0,0.05
sentinel,temporal,173,b388_719,20,2,2,2,0.1
sentinel,temporal,173,b388_720,20,4,2,2,0.2
sentinel,temporal,173,b388_721,20,0,0,0,0.0
sentinel,temporal,173,b388_722,20,0,2,0,0.0
sentinel,temporal,173,b388_723,20,1,1,0,0.05
sentinel,temporal,173,b388_724,20,3,3,1,0.15
sentinel,temporal,173,b388_725,20,2,3,1,0.1
sentinel,temporal,173,b388_726,20,3,5,1,0.15
sentinel,temporal,173,b389_710,20,3,7,1,0.15
sentinel,temporal,173,b389_711,20,1,2,0,0.05
sentinel,temporal,173,b389_712,20,2,3,1,0.1
sentinel,temporal,173,b389_713,20,1,3,1,0.05
sentinel,temporal,173,b389_714,20,3,2,0,0.15
sentinel,temporal,173,b389_715,20,0,1,0,0.0
sentinel,temporal,173,b389_716,20,2,2,1,0.1
sentinel,temporal,173,b389_717,20,4,6,3,0.2
sentinel,temporal,173,b389_718,20,0,0,0,0.0
sentinel,temporal,173,b389_719,20,1,0,0,0.05
sentinel,temporal,173,b389_720,20,0,1,0,0.0
sentinel,temporal,173,b389_721,20,2,0,0,0.1
sentinel,temporal,173,b389_722,20,2,2,1,0.1
sentinel,temporal,173,b389_723,20,1,1,0,0.05
sentinel,temporal,173,b389_724,20,5,4,3,0.25
sentinel,temporal,173,b389_725,20,0,2,0,0.0
sentinel,temporal,173,b389_726,20,3,3,1,0.15
sentinel,temporal,173,b389_727,20,3,4,2,0.15
sentinel,temporal,173,b390_710,20,0,0,0,0.0
sentinel,temporal,173,b390_711,20,2,4,1,0.1
sentinel,temporal,173,b390_712,20,3,2,0,0.15
sentinel,temporal,173,b390_713,20,3,3,2,0.15
sentinel,temporal,173,b390_714,20,1,1,0,0.05
sentinel,temporal,173,b390_715,20,4,4,3,0.2
sentinel,temporal,173,b390_716,20,2,3,1,0.1
sentinel,temporal,173,b390_717,20,1,1,0,0.05
sentinel,temporal,173,b390_718,20,3,1,1,0.15
sentinel,temporal,173,b390_719,20,0,1,0,0.0
sentinel,temporal,173,b390_720,20,2,0,0,0.1
sentinel,temporal,173,b390_721,20,3,2,1,0.15
sentinel,temporal,173,b390_722,20,2,4,2,0.1
sentinel,temporal,173,b390_723,20,6,3,1,0.3
sentinel,temporal,173,b390_724,20,5,3,2,0.25
sentinel,temporal,173,b390_725,20,3,0,0,0.15
sentinel,temporal,173,b390_726,20,7,9,4,0.35
sentinel,temporal,173,b391_710,20,4,3,2,0.2
sentinel,temporal,173,b391_711,20,4,7,1,0.2
sentinel,temporal,173,b391_712,20,3,3,2,0.15
sentinel,temporal,173,b391_713,20,3,2,1,0.15
sentinel,temporal,173,b391_714,20,1,0,0,0.05
sentinel,temporal,173,b391_715,20,4,2,2,0.2
sentinel,temporal,173,b391_716,20,3,4,3,0.15
sentinel,temporal,173,b391_717,20,2,1,0,0.1
sentinel,temporal,173,b391_718,20,1,3,1,0.05
sentinel,temporal,173,b391_719,20,3,4,2,0.15
sentinel,temporal,173,b391_720,20,5,5,5,0.25
sentinel,temporal,173,b391_721,20,3,4,2,0.15
sentinel,temporal,173,b391_722,20,5,5,3,0.25
sentinel,temporal,173,b391_723,20,4,3,2,0.2
sentinel,temporal,173,b391_724,20,2,1,0,0.1
sentinel,temporal,173,b391_725,20,4,4,2,0.2
sentinel,temporal,173,b391_726,20,1,1,0,0.05
sentinel,temporal,173,b392_711,20,3,2,0,0.15
sentinel,temporal,173,b392_712,20,4,8,3,0.2
sentinel,temporal,173,b392_713,20,4,6,4,0.2
sentinel,temporal,173,b392_714,20,6,3,2,0.3
sentinel,temporal,173,b392_715,20,2,1,1,0.1
sentinel,temporal,173,b392_716,20,3,1,1,0.15
sentinel,temporal,173,b392_717,20,3,0,0,0.15
sentinel,temporal,173,b392_718,20,1,2,0,0.05
sentinel,temporal,173,b392_719,20,2,3,2,0.1
sentinel,temporal,173,b392_720,20,4,5,3,0.2
sentinel,temporal,173,b392_721,20,2,4,1,0.1
sentinel,temporal,173,b392_722,20,5,5,3,0.25
sentinel,temporal,173,b392_723,20,1,1,1,0.05
sentinel,temporal,173,b392_724,20,3,7,2,0.15
sentinel,temporal,173,b392_725,20,2,3,1,0.1
sentinel,temporal,173,b392_726,20,5,4,3,0.25
sentinel,temporal,173,b393_711,20,1,2,0,0.05
sentinel,temporal,173,b393_712,20,3,3,1,0.15
sentinel,temporal,173,b393_713,20,8,8,7,0.4
sentinel,temporal,173,b393_714,20,2,1,1,0.1
sentinel,temporal,173,b393_715,20,2,0,0,0.1
sentinel,temporal,173,b393_716,20,5,3,3,0.25
sentinel,temporal,173,b393_717,20,2,1,0,0.1
sentinel,temporal,173,b393_718,20,5,2,1,0.25
sentinel,temporal,173,b393_719,20,2,3,2,0.1
sentinel,temporal,173,b393_720,20,2,1,1,0.1
sentinel,temporal,173,b393_721,20,3,6,2,0.15
sentinel,temporal,173,b393_722,20,4,2,1,0.2
sentinel,temporal,173,b393_723,20,0,4,0,0.0
sentinel,temporal,173,b393_724,20,3,4,0,0.15
sentinel,temporal,173,b393_725,20,7,5,3,0.35
sentinel,temporal,173,b394_711,20,8,8,7,0.4
sentinel,temporal,173,b394_712,20,5,6,4,0.25
sentinel,temporal,173,b394_713,20,2,1,0,0.1
sentinel,temporal,173,b394_714,20,4,3,3,0.2
sentinel,temporal,173,b394_715,20,0,0,0,0.0
sentinel,temporal,173,b394_716,20,6,4,0,0.3
sentinel,temporal,173,b394_717,20,0,2,0,0.0
sentinel,temporal,173,b394_718,20,4,5,3,0.2
sentinel,temporal,173,b394_719,20,2,3,0,0.1
sentinel,temporal,173,b394_720,20,4,7,4,0.2
sentinel,temporal,173,b394_721,20,6,5,1,0.3
sentinel,temporal,173,b394_722,20,5,4,2,0.25
sentinel,temporal,173,b394_723,20,3,4,2,0.15
sentinel,temporal,173,b395_712,20,5,6,3,0.25
sentinel,temporal,173,b395_713,20,5,2,1,0.25
sentinel,temporal,173,b395_714,20,2,3,1,0.1
sentinel,temporal,173,b395_715,20,3,6,2,0.15
sentinel,temporal,173,b395_716,20,3,5,2,0.15
sentinel,temporal,173,b395_717,20,8,4,4,0.4
sentinel,temporal,173,b395_718,20,1,5,1,0.05
sentinel,temporal,173,b395_719,20,5,5,2,0.25
sentinel,temporal,173,b395_720,20,4,4,2,0.2
sentinel,temporal,173,b395_721,20,4,7,3,0.2
sentinel,temporal,173,b395_722,20,3,7,2,0.15
sentinel,temporal,173,b395_723,20,5,0,0,0.25
sentinel,temporal,173,b396_714,20,3,3,2,0.15
sentinel,temporal,173,b396_715,20,4,4,3,0.2
sentinel,temporal,173,b396_716,20,4,9,3,0.2
sentinel,temporal,173,b396_717,20,5,7,4,0.25
sentinel,temporal,173,b396_718,20,2,5,0,0.1
sentinel,temporal,173,b396_719,20,6,7,5,0.3
sentinel,temporal,173,b396_720,20,2,1,1,0.1
sentinel,temporal,173,b396_721,20,6,10,6,0.3
sentinel,temporal,173,b397_714,20,5,7,4,0.25
sentinel,temporal,173,b397_715,20,4,11,3,0.2
sentinel,temporal,173,b397_716,20,5,4,2,0.25
sentinel,temporal,173,b397_717,20,2,2,1,0.1
sentinel,temporal,173,b397_718,20,6,4,2,0.3
sentinel,temporal,173,b397_719,20,3,4,1,0.15
sentinel,temporal,173,b397_720,20,1,4,1,0.05
sentinel,temporal,173,b397_721,20,5,8,4,0.25
sentinel,temporal,173,b398_714,20,5,4,2,0.25
sentinel,temporal,173,b398_715,20,1,9,0,0.05
sentinel,temporal,173,b398_716,20,1,2,1,0.05
sentinel,temporal,173,b398_717,20,3,4,2,0.15
sentinel,temporal,173,b398_718,20,3,3,2,0.15
sentinel,temporal,173,b398_719,20,2,5,1,0.1
sentinel,temporal,173,b398_720,20,4,5,3,0.2
sentinel,temporal,173,b399_714,20,2,0,0,0.1
sentinel,temporal,173,b399_715,20,3,5,3,0.15
sentinel,temporal,173,b399_716,20,4,1,0,0.2
sentinel,temporal,173,b399_717,20,2,3,1,0.1
sentinel,temporal,173,b399_718,20,11,9,6,0.55
sentinel,temporal,173,b399_719,20,3,4,2,0.15
sentinel,temporal,173,b400_715,20,5,6,4,0.25
sentinel,temporal,173,b400_716,20,6,6,4,0.3
sentinel,temporal,173,b400_717,20,6,6,3,0.3
sentinel,temporal,173,b400_718,20,7,3,1,0.35
sentinel,temporal,173,b400_719,20,7,3,2,0.35
sentinel,temporal,173,b400_720,20,1,4,0,0.05
sentinel,temporal,173,b401_717,20,2,0,0,0.1
```

## Consolidated package checks

The generator reopens the UTF-8 file, verifies required sections, scientific wording, dependency status and byte limit, and records the byte size and SHA-256 alongside the versioned dependency manifest. All figures are referenced as files with captions and cryptographic checksums. The included counts and source identities are sufficient for text-based review without following local paths.
