# Phase 3 experiment execution

The authorized recipe is `bbmp_auto_proxy_v1`. The design is frozen before final target construction. RF, logistic regression, and k-NN call the existing classifier factory and use the original seeds and family-specific preprocessing. One explicit automatic-label provenance path was added. Each family shares the same point and label digest for a given strategy, year, budget and seed.

The execution plan had 3,600 combinations. The feasibility audit admitted 1,080 and recorded the other 2,520 as unavailable. The frozen Dynamic World baseline contributes zero four-class models. The conservative recipe supports 50 labels per class in both years. The remaining four automatic strategies support 50 and 100 in both years across all ten seeds. Budget rows at 200, 300 and 500 stay explicit. The larger-budgets blocker is the class-4 spatial draw even with thousands of raw candidates.

Resource plan uses six fit workers, single-threaded numerical libraries, four concurrent training match jobs and two additional calibration match jobs. Final matching uses two workers. Archived Sentinel rasters are read locally. AlphaEarth matches reuse prior point vectors wherever possible and retrieve only remaining exact points. Mapping requests the four 2.5 km AlphaEarth child windows as needed under the existing payload limit, with bounded concurrency across the four date/family products. Fits, tiles and fresh match batches retain atomic journals and checksummed artifacts.

## Reproduce from the repository root

Use the project's activated Earth Engine account and existing environment. Verified intermediates are safe to reuse. The exact executed manifest identifiers for each stage are linked from [Phase 3 results](PHASE3_RESULTS.md).

```powershell
$py = ".\.venv\Scripts\python.exe"
$ee = "outputs/provenance/ee_check_ffda07b8f6554a24b09220213ce7e768.json"
& $py scripts\phase3.py audit --ee-report $ee
& $py scripts\phase3.py remote

# Assign the project-relative paths returned by the stages to their indicated variables.
& $py scripts\phase3.py design --audit $audit --split train
& $py scripts\phase3.py design --audit $audit --split calibration
& $py scripts\phase3.py match --design $trainDesign --split train --workers 4
& $py scripts\phase3.py match --design $calDesign --split calibration --workers 2
& $py scripts\phase3.py train --design $trainDesign --features $trainFeatures --workers 6
& $py scripts\phase3.py evaluate --models $models --design $calDesign --features $calFeatures --split calibration
& $py scripts\phase3.py unlock --models $models --calibration $calibration
& $py scripts\phase3.py design --audit $audit --split final --unlock $unlock
& $py scripts\phase3.py match --design $finalDesign --split final --workers 2
& $py scripts\phase3.py evaluate --models $models --design $finalDesign --features $finalFeatures --split final --unlock $unlock
& $py scripts\phase3.py spatial --train $trainDesign --calibration $calDesign --final $finalDesign
& $py scripts\phase3.py seasonal --models $models
& $py scripts\phase3.py maps --models $models
& $py scripts\phase3.py maps --models $models --full --smoke $mapSmoke --workers 2
& $py scripts\phase3.py mosaics --maps $maps
python scripts\phase3_figures.py --final (Split-Path $final) --output outputs\figures\phase3_bbmp_auto_proxy_v1
& $py scripts\phase3.py report --audit $audit --remote $remote --feature-probe $featureProbe --design $trainDesign --models $models --final $final --spatial $spatial --seasonal $seasonal --maps $maps --mosaics $mosaics
& $py -m pytest -q
& $py -m ruff check src tests scripts
& $py -m ruff format --check src tests scripts
```

The smoke check independently compared 96 remotely sampled bands and QA scalars per year at the exact frozen point (782995, 1436635), using the existing Phase 1 smoke-point routine. The evidence audit reads all local products, including rasters whose stage documents previously summarized coverage.

Reproduce the authenticated feature probe without changing the archived Phase 1 smoke manifest.

```powershell
@'
import runpy
from pathlib import Path
from bengaluru_gis.config import load_settings
from bengaluru_gis.phase3.common import finish, run_dir
from bengaluru_gis.recovery.common import Study
from bengaluru_gis.sampling.inputs import read_json, verify_manifest

s = load_settings(Path.cwd())
study = Study.load(s, full_hash=False)
smoke = s.local("outputs/provenance/phase1_smoke_c51479276746d3396470.json")
inputs = [smoke, study.phase1.sources_path]
root = run_dir(s, "feature_probe", inputs, [s.local("scripts/phase1_qa.py")])
probe = runpy.run_path("scripts/phase1_qa.py")
doc = verify_manifest(s, smoke)
years = probe["_smoke_arrays"]([s.local(r["path"]) for r in doc["outputs"]])
details = probe["_sample_probe"](s, years, read_json(study.phase1.sources_path), timeout_s=240)
print(finish(s, root, "feature_probe", inputs, [], details))
'@ | & $py -
```

Mapping is selected before final outcomes from the largest common budget, 100 labels per class, the first frozen seed, 11, and primary RF for both years and feature families. The phase records full maps only after bounded checks pass. The confidence tile stores the maximum uncalibrated class score; the disagreement layer uses the common valid mask. Each map uses the caveat “Proxy-supervised land-cover classification — independent ground-truth validation unavailable.”
