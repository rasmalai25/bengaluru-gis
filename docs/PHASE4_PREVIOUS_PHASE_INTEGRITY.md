# Phase 4 — Previous-phase integrity and Phase 3.5 dependency

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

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
