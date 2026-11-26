# Project specification

**Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings: AlphaEarth Foundations vs. Conventional Spectral Features**

GIS (DAS 703) · Proposal date 14 November 2026 · Bengaluru, Karnataka, India

Utkarsh Rastogi — BT2024119 · Harshil Srivastav — BT2024187 · Abhyudaya Singh — BT2024180

The [proposal](../GIS_ps_bengaluru_thermal.pdf) defines a two-date urban study for 2019–2024. Repeated supervised mapping is label intensive. The experiment asks how a pretrained multisensor annual representation compares with a spectral baseline under matched training-label budgets. The hypothesis is that embeddings may require fewer labels. Report measured outcomes in either direction, including inconclusive differences.

| Research question | Method | Deliverables | Evidence gate |
|---|---|---|---|
| RQ1. How does accuracy change with labels per class? | Per-year matched Random Forest comparison at 50/100/200/300/500 labels where feasible. Linear and k-NN models probe representation geometry. Spatially separated development and independent manual evaluation. | Paired learning curves, confusion matrices, OA, macro and class F1, precision, recall, runtime, model artifacts and 2019/2024 maps. | Frozen split, feasible class support, independently reviewed reference counts, paired uncertainty and coverage. |
| RQ2. Where did urban land cover change and which transitions dominate? | Post-classification matrices and gains/losses, annual embedding angle, separate threshold calibration, agreement against paired reviewed interpretation. | Categorical transition and gain/loss maps, areas, angular change map and agreement tables. | Valid paired masks, matching transforms, transition closure and uncertainty assessment. |
| RQ3. Do areas of greater change coincide with higher or rising LST? | Same-season USGS surface temperature, raw and city-demeaned differences, 500 m summary, Pearson/Spearman, global Moran's I and local Getis-Ord Gi*. | Seasonal temperature and anomaly maps, gridded data, plots, association and hotspot tables. | Thermal QA, comparable observation support, spatial weights recorded and multiple testing addressed. |

Input data are AlphaEarth V1, Sentinel-2 SR and its cloud QA, Dynamic World proxies, Landsat 8 and 9 Collection 2 Tier 1 Level 2, a fixed historical BBMP municipal boundary, and independently interpreted historical reference points. ESA WorldCover remains a proposal alternative for exploratory cross-checks since it does not directly supply both endpoint years. GIS outputs are QGIS-ready COG/GeoPackage, with structured tables and provenance feeding the later Streamlit dashboard. The final phase delivers a reproducible report and presentation.

Limits include opaque embedding channels, SWIR and thermal effective resolution, cloud and emissivity gaps, seasonal mismatch, temporally unstable proxy labels, dependence between proxy and feature sources, geographic scope of the holdout, overpass-specific surface temperature, and observational interpretation. Spatial association alone cannot identify causes. All products record input lineage, versions, masks, settings, model parameters, seeds, schema, reference status and output checksums. See [source inventory](SOURCE_INVENTORY.md), [methodology](METHODOLOGY.md), and [protocol](EXPERIMENT_PROTOCOL.md).
