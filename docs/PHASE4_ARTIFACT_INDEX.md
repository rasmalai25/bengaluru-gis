# Phase 4 artifact index

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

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

[QGIS layer index](../outputs/maps/phase4/figures_d949463f0bd8c9b7/qgis_phase4_layer_index.json) · [Project handoff](PHASE4_VERIFICATION_HANDOFF.md) · [Readiness](../data/interim/phase4/dependency_52483a4aae81d52e/manifest.json) · [Consolidated audit](../Phase4_Complete_Verification.md)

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
