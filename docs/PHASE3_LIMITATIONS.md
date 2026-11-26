# Phase 3 interpretation and limitations

**Performance measured against automated proxy labels; not independently validated land-cover accuracy.**

- The operational design has no independent observations of the 2019 or 2024 classes. It cannot estimate independent accuracy, calibrated uncertainty, misclassification-corrected citywide areas, validated change, or causal effects.
- Both predictor families are fit to the same labels and evaluated at the same spatially held-out locations. Those labels reuse Dynamic World's class semantics and sensor inputs. The comparison may reward agreement with a satellite-derived label's biases. The Sentinel corroboration sensitivity uses the Sentinel predictor family directly as an additional source.
- AlphaEarth uses an annual embedding, Sentinel uses a Jan–Apr composite, and Dynamic World uses same-year observations aggregated over available quarters. Exact retrievable temporal coverage is documented. Pixel meaning can vary over a year and subtle patches can be mixed. WorldCover 2020 and 2021 remain temporally mismatched modeled context.
- Spatial labels are selective. Bare/open is concentrated in a small number of blocks and water is spatially clustered. Caps, buffers, and spacing can bind before raw candidate counts run out. Site-balanced test statistics describe the tested frame. They do not estimate prevalence.
- Ten seeds describe training draw variability on the same fixed partitions. Geographic intervals resample blocks. Small per-class block support and geographic dependence limit generalization and can yield unstable estimates.
- Phase 1 and the automated v1 outputs preserve all 948 affected seam site-years outside automatic training and evaluation. The inference engine predicts wherever predictor masks allow; map scores alone cannot adjudicate label evidence at the seam.
- The absolute 0.70 Dynamic World baseline threshold remains fixed. Phase 3's alternative class-4 rules provide proxies with recorded uncertainty sources. Neither agreement nor spectral corroboration supplies independent truth about ambiguous cleared ground, rooftops, cropland or seasonal water edges.
- No supported result measures urban expansion, surface-temperature effects or the project's future dashboard metrics.
