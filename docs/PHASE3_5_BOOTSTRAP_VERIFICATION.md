# Phase 3.5 — Paired spatial block bootstrap

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

The resampling unit is the held-out 2 km block, with repeated draws preserving multiplicity. One random block draw applies jointly to both feature families and all ten trained seeds. Within each selected block the original predictions remain paired. The calculation aggregates confusion counts before recomputing F1, forms AlphaEarth minus Sentinel-2 within each seed, then averages the ten differences. Four-class percentile intervals use linear 2.5th and 97.5th percentiles. A draw missing an observed class is discarded for the four-class estimand and its omission is counted. This conditions the intervals on class support and the 39 or 42 retained blocks. The two year groups each exclude respectively 3 and 6 of the 999 deterministic draws. The ten fits reuse one holdout and are not independent geographical draws. These intervals characterize proxy comparison on the retained blocks conditional on trained fits. Inference to all BBMP, reference label error, spatial dependence extending across blocks and broad feature-family superiority remain outside this interval. [Spatial validation design context](https://www.biom.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf/at_download/file)

| year | budget | alpha_minus_sentinel_mean | paired_seed_median | paired_seed_sd | ci_2_5_exact | ci_97_5_exact | blocks | seeds | bootstrap_seed | bootstrap_draws | usable_draws_exact | ci_2_5_alt | ci_97_5_alt | usable_draws_alt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2019 | 50 | 0.045018 | 0.050327 | 0.019574 | 0.015958 | 0.081403 | 39 | 10 | 3703 | 999 | 996 | 0.01467 | 0.082026 | 4962 |
| 2019 | 100 | 0.037959 | 0.037166 | 0.015213 | 0.00964 | 0.075832 | 39 | 10 | 3703 | 999 | 996 | 0.008713 | 0.076021 | 4962 |
| 2024 | 50 | 0.034768 | 0.034666 | 0.019854 | 0.007155 | 0.064658 | 42 | 10 | 3703 | 999 | 993 | 0.006572 | 0.065564 | 4976 |
| 2024 | 100 | 0.050159 | 0.053611 | 0.018805 | 0.021736 | 0.082744 | 42 | 10 | 3703 | 999 | 993 | 0.020945 | 0.083435 | 4976 |

The exact random stream reproduced the original endpoints within floating-point serialization. The second implementation draws block indices directly in 4,999 replicates with seed 83179. Its four primary intervals also place the observed proxy difference above zero. It is a Monte Carlo sensitivity on the same held-out blocks.
