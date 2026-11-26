# Phase 4 — Transition matrices, class areas and built-up changes

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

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
