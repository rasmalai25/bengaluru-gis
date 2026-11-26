# Proposed amendment · reviewed bare/open training labels

**PROPOSED ONLY.** Phase 1 eligibility, class codes, study boundary, spatial partitions, seeds, budgets, and the prespecified protocol remain frozen. Approving this proposal would create a new training run with an explicitly different label source for class 4.

## Evidence and scope

| Audit | 2019 | 2024 |
|---|---:|---:|
| Bare/open annual winners / source blocks | 12,180 / 57 | 8,843 / 60 |
| Eligible bare/open proxy training labels | 0 | 0 |
| Median annual probability / median daily agreement | 0.3964 / 0.8636 | 0.3818 / 0.8125 |
| Median top-to-second margin | 0.0884 | 0.0848 |
| Highest annual probability | 0.6390 | 0.6200 |
| Paired-feature winners inside buffered training geography | 6,902 | 5,361 |
| Deterministic 50 m review locations / blocks | 316 / 32 | 253 / 33 |
| Highest daily bare score in 12 geographically spread probe sites | 0.6570 | 0.6581 |
| Probe sites with more than one daily winning group | 10 of 12 | 7 of 12 |

The annual threshold excludes even the strongest winner. At the 24 probe sites, grouping by observed quarter reproduces the frozen annual score and valid day count. None reached a daily bare score of 0.70, and many had changing winners across dates. Annual averaging lowered the strongest scores further, but these probes also show weak daily separation from other classes. The probe is a targeted diagnostic, separate from a random survey. The data do not establish an absence of exposed soil, bare construction sites or cleared plots.

The queue uses annual winners as leads, keeps only locations inside buffered training areas with both predictors, and spreads the results over blocks at 50 m spacing. Within each block, rank by annual probability, agreement, quarters, days and margin. Queue counts are the capacity of this deterministic shortlist, before reviewer uncertainty or rejection. At most 253 sites are available in 2024 within this queue. The 300 and 500 common budgets cannot be supplied by the shortlist even if every candidate is confirmed. The common 50, 100 and 200 budgets depend on observed confirmations and per-block support. Water independently fails to provide 500 spaced candidates under the frozen baseline policy in both years.

## Proposed procedure requiring approval

1. Use the [frozen queue](../data/interim/phase2/92cb8c621d93167e3e34/bare_review_queue.csv) and [training review template](../data/interim/phase2/92cb8c621d93167e3e34/bare_review_template.csv). Verify class 4 against dated, suitable historical imagery at the 10 m target footprint. Reviewers record capture date or date bounds, provider, image reference, terms, resolution if known, confidence, interpretation, and observed subtype. Suitable subtypes can include exposed soil, unvegetated cleared land, bare rock and an exposed construction surface. Distinguish roofs, paved concrete, fallow fields with vegetation, shadows and seasonal water margins. If suitable same-year evidence is unavailable, record uncertainty or unavailability with a reason. Never copy any proxy score into the class field.
2. Have two separate reviewers record their judgments without seeing each other's results or the numeric ranking. Use a separate file and independent frames for calibration and final assessment. The review location table and seasonal RGB overview help navigate. The 10 m seasonal composite is contextual and cannot confirm small ambiguous surfaces. Reviewers may enter any class, and the supplement accepts only double-confirmed class 4. Preserve disagreements and exclusions in reviewer inputs.
3. Compare actual confirmed counts after block caps and spacing, using all ten fixed seeds. Accept only the largest common supported budget for mapping and keep unavailable budgets explicit. Both feature families use the same labels and coordinates. The proposed code applies approved labels only after matching an approval record to the baseline SHA-256 and records distinct run and input hashes. Proxy classes 1–3 remain unchanged. An expanded candidate frame would require an additional documented decision made without final evaluation outcomes.
4. Evaluate the supplemented classification as a separate run in Phase 3 after independent reference review. Differences versus the original target design may reflect mixed label sources and targeted bare surface selection. The shortlist is biased toward places the annual product already tentatively ranks as bare, areas with two available predictors, and interpretable date coverage. Edge, short-lived, and minority geographic examples can be underrepresented. Do not infer city-wide class proportions from this queue.

## Imagery suitability and licensing

- Dated high-resolution aerial or satellite imagery acquired in the relevant study year is the preferred independent training evidence, subject to availability and terms for each site. Google Earth Pro or web historical layers can support manual visual interpretation. Date ranges and source metadata may vary across neighboring pixels. Record the date bounds and provider shown, and keep restricted imagery in the viewer. Store reviewer evidence references and judgment, without scraping or bundling third-party high-resolution imagery. [Historical viewing](https://support.google.com/earth/answer/148094?hl=en-uk) · [Google Earth imagery dates](https://support.google.com/earth/answer/6327779?hl=en-CV).
- Local 10 m RGB context is a seasonal composite derived from Copernicus Sentinel-2, so its ability to distinguish mixed or temporary cover is limited. Context sheets contain modified Copernicus Sentinel data (2019, 2024). [Copernicus Sentinel-2 documentation](https://documentation.dataspace.copernicus.eu/Data/Sentinel2.html).
- ESA WorldCover is a separate modeled product for 2020/2021, and can be ancillary spatial context. It does not certify the land cover of a 2019 or 2024 point and uses related satellite observations. [ESA WorldCover 2021](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200).

Before any promotion, obtain explicit approval referencing this proposal and save a new approval JSON with status `APPROVED`, strategy `bare_annual_winner_double_review_v1`, the exact baseline digest, approver, date and decision reference. The [proposed configuration](../configs/phase2_bare_review.proposed.json) has blank approval fields and cannot be used to promote labels. Actual dated review files are still required. This decision and human label evidence cannot be inferred from the raster diagnostics.

## Proposed extension v2 · 2026-11-21

The original proposal and its decisions remain part of the record. The new strategy `multi_source_dated_dual_review_v2` broadens retrieval to annual, seasonal and daily Dynamic World evidence, Sentinel-2 spectral signatures, and out-of-year WorldCover context. Reasons, source state and confusion risks remain separate from human labels. Two blinded reviewers must agree on suitable evidence acquired in the target year. An independent third reviewer may exclude a conflict or request new independent judgments. Unresolved pairs remain outside training.

A human approver must bind the v2 record to the discovery and original config/manifest hashes. Class 4 is the default scope. A separate scope decision may allow reviewed water leads as class 3 under the frozen sampler. Any change to water packing, spacing, caps or balance needs a separate decision. Monitor the distribution of labels across source, year and block, report the imagery and retrieval selection biases, and compare reviewed-water sensitivities at common feasible budgets. Those comparisons cannot establish the missing baseline four-class result. See the [full Phase 2A methods](PHASE2A_LABEL_RECOVERY.md).

## Phase 2B scoped decisions · 2026-11-21

The class-4 supplementation proposal requires dated dual human review and a separate named decision tied to the exact discovery and baseline. Specify allowed years and a maximum frozen budget. Use the separate water form to record a researcher-selected scope for retaining the frozen sampler, a sensitivity, reviewed water, or a combination. A sampling alternative remains a separate diagnostic until explicitly adopted through its own protocol. See the [decision forms and validation procedure](PHASE2B_REVIEW_AND_VALIDATION.md).
