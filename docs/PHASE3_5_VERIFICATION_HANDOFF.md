# Phase 3.5 — Reproducibility, limitations and final decision

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

**CONDITIONAL_GO_PHASE_5**

The engineering and numerical audits reconcile the upstream maps. Any later thermal analysis must treat change masks as proxy-supervised predictions and preserve the common mask and sensitivity qualification. Independent reference and causal inference remain outside the evidence. Phase 5 was not executed.

| stage | path | sha256 |
| --- | --- | --- |
| metrics | data/interim/phase3_5/metrics_66c6458563a91fa0/manifest.json | a7c67dccb5cd883f7e2fb501c772b52d4c1385ec5ee3276f36a624b63c1eb30c |
| labels | data/interim/phase3_5/labels_9c5fb671ff817ffa/manifest.json | 73a8c4d79a98169442eee4dc496671fca23c60eabc867959c010525cdca9836a |
| imagery | data/interim/phase3_5/imagery_afbdc615f91eb299/manifest.json | 6eae3e77c449906fd986ba65c88eef31b6bd48036e421957222a57762f8a44c6 |
| maps | data/interim/phase3_5/maps_4fa1cbde24050319/manifest.json | 974114e9194e71b7f432a9974f926324985aa89f8cfadf358d83c62e7574e66a |
| preserved_phase4 | data/interim/phase4/dependency_52483a4aae81d52e/manifest.json | c713a5cd4dd6418cf0489d8d1ff27e441570f5f5bc9f0ee4992ba84cfa6dde70 |

#### Commands from the project root

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/phase35.py metrics
& $py scripts/phase35.py labels
& $py scripts/phase35.py imagery
& $py scripts/phase35.py maps
& ./scripts/phase4_software.ps1 -Report 'data/interim/phase3_5/software/verification_2026-11-25.txt'
& $py scripts/phase35.py package --metrics 'data/interim/phase3_5/metrics_66c6458563a91fa0/manifest.json' --labels 'data/interim/phase3_5/labels_9c5fb671ff817ffa/manifest.json' --imagery 'data/interim/phase3_5/imagery_afbdc615f91eb299/manifest.json' --maps 'data/interim/phase3_5/maps_4fa1cbde24050319/manifest.json' --tests 'data/interim/phase3_5/software/verification_2026-11-25.txt'
& $py scripts/phase35.py validate --readiness 'data/interim/phase3_5/readiness_c2f9693a32af72cc/manifest.json'
```

Local binary assets are required to repeat full-model loading or tile decoding. The following package embeds the complete prediction-derived metric audit, representative rows, exact source checksums and all high-priority tables.
