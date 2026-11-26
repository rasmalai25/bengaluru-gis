# Research and dataset references

Reviewed 20 November 2026. Access depth is stated where it limits interpretation.

| Proposal reference | Verified record and methodological use |
|---|---|
| [1] Brown, Kazmierski, Pasquarella et al. (2025) | [AlphaEarth Foundations, arXiv:2507.22291v2](https://arxiv.org/html/2507.22291v2). Sections 4, 7, 9 and appendix describe sparse-label evaluation, change and annual embeddings. The paper provides a precedent for comparing representations and motivates spatial separation. Its evaluated model differs from the catalog production model. |
| [2] Google and Google DeepMind | [Satellite Embedding V1 (Annual)](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL). Catalog documents A00–A63, calendar years, local UTM, unit vectors, comparable annual embedding space, attribution and v2.1 production model. |
| [3] Kanga et al. (2022) | [Understanding the Linkage between Urban Growth and Land Surface Temperature—A Case Study of Bangalore City, India](https://doi.org/10.3390/rs14174241), *Remote Sensing* 14(17), 4241. Open paper uses Landsat classification and multi-date comparison over a different footprint and period. Historical estimates provide context only. |
| [4] Keerthi Naidu & Chundeli (2023) | [Assessing LULC changes and LST through NDVI and NDBI spatial indicators](https://doi.org/10.1007/s10708-023-10862-1), *GeoJournal* 88, 4335–4350. Publisher abstract describes Moran's I, NDVI/NDBI and spatial regression. Full text was subscription restricted. |
| [5] Mandal & Gnanasambandam (2025 issue, online 2024) | [Temporal impact of urban indicators of land surface cover on land surface temperature](https://doi.org/10.1177/23998083241256497), *Environment and Planning B* 52(2), 286–302. Publisher abstract documents a 500 m grid and notes that conversion from hot vacant land can reverse the expected built-up association. Uses the metropolitan region. Full text was restricted. |

Dataset authorities and implementation references

- [Sentinel-2 SR Harmonized](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) and [Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED).
- [Dynamic World catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) and [Brown et al., Dynamic World methodology](https://doi.org/10.1038/s41597-022-01307-4).
- [Landsat 8](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2), [Landsat 9](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC09_C02_T1_L2), [USGS Surface Temperature](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature) and [USGS QA bands](https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands).
- [DataMeet Bangalore dataset and terms](https://github.com/datameet/Municipal_Spatial_Data/tree/master/Bangalore), [2019 BBMP delimitation note](https://data.opencity.in/dataset/23239fff-4694-44bf-bc16-0c6d0d580d76/resource/a354f3f2-7d9d-43d6-9895-e9db826ed53a/download/bbmp-delimitation-note-2019.pdf), [Greater Bengaluru Governance Act](https://indiacode.gov.in/server/api/core/bitstreams/fddb33e7-b5e3-40b5-9ff1-d274de327607/content), [OSM terms](https://www.openstreetmap.org/copyright), and [GADM 4.1 terms](https://gadm.org/license.html).
- [Olofsson et al. (2014), good practices for area and accuracy estimation](https://doi.org/10.1016/j.rse.2014.02.015). Applies to probability sampling, design weights and the distinction between map pixel counts and error-adjusted area estimates.
- [Roberts et al. (2017), cross-validation for structured data](https://doi.org/10.1111/ecog.02881). Motivates grouping and spatial separation to match the intended prediction transfer.
- [Earth Engine authentication](https://developers.google.com/earth-engine/guides/auth), [project access](https://developers.google.com/earth-engine/guides/access), [exports](https://developers.google.com/earth-engine/guides/exporting_images) and [quotas](https://developers.google.com/earth-engine/guides/usage).
