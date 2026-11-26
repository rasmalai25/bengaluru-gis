# Phase 3.5 — WorldCover investigation and 28-site evidence

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

Re-read the pinned WorldCover context values at all 1,029 projected design centers and matched all archived raw codes. WorldCover v100 represents 2020 and v200 represents 2021. Both have nominal 10 m sampling. The ancillary graph mosaics and reprojects discrete Map values to the UTM prediction grid using the default nearest-neighbor method. Sampling used the frozen EPSG:32643 center indexed from tile transforms. The 28-site table contains WGS84 coordinates from a checked round trip. Product definitions and algorithms differ. Cropland and shrubland are broad cover categories that can still appear exposed at a particular date. [ESA WorldCover product versions](https://esa-worldcover.org/en/data-access)

```json
{
  "wc2020": [
    "ESA/WorldCover/v100/2020"
  ],
  "wc2021": [
    "ESA/WorldCover/v200/2021"
  ]
}
```

| year | worldcover_year | target | all_targets | matches | mapped_only | unmapped | nodata | legacy_fraction | comparable_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2019 | 2020 | 1 | 200 | 169 | 200 | 0 | 0 | 0.845 | 0.845 |
| 2019 | 2020 | 2 | 200 | 193 | 199 | 1 | 0 | 0.965 | 0.969849 |
| 2019 | 2020 | 3 | 82 | 44 | 82 | 0 | 0 | 0.536585 | 0.536585 |
| 2019 | 2020 | 4 | 33 | 20 | 28 | 5 | 0 | 0.606061 | 0.714286 |
| 2024 | 2021 | 1 | 200 | 174 | 200 | 0 | 0 | 0.87 | 0.87 |
| 2024 | 2021 | 2 | 200 | 200 | 200 | 0 | 0 | 1 | 1 |
| 2024 | 2021 | 3 | 86 | 78 | 86 | 0 | 0 | 0.906977 | 0.906977 |
| 2024 | 2021 | 4 | 28 | 1 | 28 | 0 | 0 | 0.035714 | 0.035714 |

The comparable-only 2019 class-4 denominator is 28. The full legacy denominator is 33, including five unmapped herbaceous wetlands. One more wetland entry is in the vegetation subset. Water results remain 44 of 82 and 78 of 86. There are no nodata target rows. In 2024, 27 of the 28 Dynamic World bare/open sites were vegetation groups in WorldCover 2021. The 28 authenticated 2024 scenes all have valid clear centers and Sentinel scene classification code 5 (non-vegetated), which can include exposed ground or other non-vegetated surfaces. Annual bare scores range 0.347–0.573. The frozen Jan–Apr NDVI ranges 0.057–0.113. Those observations support exposed/non-green conditions at the sampled dates. Temporal land-cover change, seasonal exposure, class definition and mixed-pixel effects cannot be separated per site with the available evidence. All 28 land-cover identities remain independently unresolved, including the one thematic match. Scene asset IDs and every annual Dynamic World probability appear in the complete 28-site appendix. [WorldCover class definitions](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200)

| worldcover_code | worldcover_class | size |
| --- | --- | --- |
| 10 | Tree cover | 2 |
| 20 | Shrubland | 10 |
| 30 | Grassland | 1 |
| 40 | Cropland | 14 |
| 60 | Bare or sparse vegetation | 1 |

| pixel_id | x | y | worldcover_class | annual_bare | dw_margin | winning_date_fraction | sentinel_ndvi | sentinel_ndbi | acquired | center_scl | center_cs_cdf | reason_considered | resolved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p78096_143946 | 780965 | 1439465 | Grassland | 0.384353 | 0.082326 | 0.928571 | 0.070671 | 0.111353 | 2024-03-08 | 5 | 0.890196 | Grassland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p78090_143944 | 780905 | 1439445 | Bare or sparse vegetation | 0.403273 | 0.074144 | 0.866667 | 0.076137 | 0.121768 | 2024-04-27 | 5 | 0.898039 | Matched thematic group at a three-year offset | False |
| p78475_144721 | 784755 | 1447215 | Cropland | 0.413301 | 0.17188 | 0.866667 | 0.081105 | 0.141345 | 2024-02-17 | 5 | 0.894118 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p78489_145049 | 784895 | 1450495 | Tree cover | 0.374734 | 0.101924 | 0.8 | 0.084268 | 0.099146 | 2024-02-17 | 5 | 0.894118 | Tree cover in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p78494_145054 | 784945 | 1450545 | Shrubland | 0.42489 | 0.061021 | 0.8 | 0.076251 | 0.086515 | 2024-04-27 | 5 | 0.886275 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p78842_142290 | 788425 | 1422905 | Cropland | 0.352669 | 0.063404 | 0.5625 | 0.059278 | 0.203496 | 2024-02-07 | 5 | 0.898039 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p78500_145063 | 785005 | 1450635 | Shrubland | 0.384929 | 0.080657 | 0.666667 | 0.112921 | 0.08318 | 2024-02-17 | 5 | 0.890196 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79497_142966 | 794975 | 1429665 | Cropland | 0.371136 | 0.104337 | 0.8125 | 0.069642 | 0.163683 | 2024-04-27 | 5 | 0.894118 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79499_142956 | 794995 | 1429565 | Cropland | 0.347177 | 0.069812 | 0.625 | 0.062487 | 0.169975 | 2024-02-07 | 5 | 0.894118 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79398_143048 | 793985 | 1430485 | Shrubland | 0.432832 | 0.116209 | 0.823529 | 0.08048 | 0.132637 | 2024-02-07 | 5 | 0.898039 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79437_143206 | 794375 | 1432065 | Cropland | 0.400677 | 0.109991 | 0.823529 | 0.077673 | 0.156652 | 2024-04-07 | 5 | 0.894118 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79411_143041 | 794115 | 1430415 | Shrubland | 0.427434 | 0.099788 | 0.823529 | 0.074676 | 0.17715 | 2024-02-17 | 5 | 0.894118 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79436_143200 | 794365 | 1432005 | Shrubland | 0.407515 | 0.153612 | 0.823529 | 0.072251 | 0.152219 | 2024-02-12 | 5 | 0.894118 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79401_143052 | 794015 | 1430525 | Shrubland | 0.458336 | 0.139342 | 0.882353 | 0.084594 | 0.158243 | 2024-02-07 | 5 | 0.898039 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79432_143208 | 794325 | 1432085 | Shrubland | 0.405209 | 0.152187 | 0.882353 | 0.066906 | 0.160394 | 2024-04-07 | 5 | 0.890196 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79404_143046 | 794045 | 1430465 | Shrubland | 0.499723 | 0.189321 | 0.823529 | 0.076894 | 0.133358 | 2024-04-27 | 5 | 0.890196 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79432_143203 | 794325 | 1432035 | Cropland | 0.369064 | 0.119293 | 0.882353 | 0.057475 | 0.152015 | 2024-04-27 | 5 | 0.890196 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79414_143036 | 794145 | 1430365 | Shrubland | 0.505629 | 0.237449 | 0.882353 | 0.087374 | 0.150601 | 2024-03-28 | 5 | 0.890196 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79441_143200 | 794415 | 1432005 | Cropland | 0.348051 | 0.06325 | 0.764706 | 0.058745 | 0.183111 | 2024-02-12 | 5 | 0.898039 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79504_142954 | 795045 | 1429545 | Tree cover | 0.41079 | 0.14355 | 1 | 0.075386 | 0.16217 | 2024-02-07 | 5 | 0.898039 | Tree cover in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79527_142943 | 795275 | 1429435 | Cropland | 0.572605 | 0.343192 | 1 | 0.085953 | 0.149605 | 2024-04-27 | 5 | 0.890196 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79522_142944 | 795225 | 1429445 | Cropland | 0.540244 | 0.317789 | 1 | 0.076677 | 0.13926 | 2024-04-27 | 5 | 0.890196 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79505_142959 | 795055 | 1429595 | Shrubland | 0.37862 | 0.076068 | 0.875 | 0.072911 | 0.149496 | 2024-04-27 | 5 | 0.894118 | Shrubland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79528_142949 | 795285 | 1429495 | Cropland | 0.521078 | 0.235168 | 1 | 0.070016 | 0.15808 | 2024-04-27 | 5 | 0.890196 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79514_142943 | 795145 | 1429435 | Cropland | 0.477907 | 0.244571 | 0.875 | 0.067997 | 0.154265 | 2024-02-07 | 5 | 0.898039 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79524_142938 | 795245 | 1429385 | Cropland | 0.492646 | 0.247244 | 1 | 0.093997 | 0.175136 | 2024-04-27 | 5 | 0.886275 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79518_142947 | 795185 | 1429475 | Cropland | 0.518061 | 0.288378 | 1 | 0.077633 | 0.144814 | 2024-04-27 | 5 | 0.894118 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
| p79519_142939 | 795195 | 1429395 | Cropland | 0.450168 | 0.175555 | 0.823529 | 0.104457 | 0.164337 | 2024-01-23 | 5 | 0.890196 | Cropland in 2021 versus 5 Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible. | False |
