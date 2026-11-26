"""Publish the corrected evidence and reconcile the preserved Phase 4 package."""

import inspect
import re
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

from ..phase4.integrity import phase35
from ..phase4.reporting import atomic_text, csv_block, marker_append, md
from ..provenance import sha256_file, write_json
from ..sampling.inputs import read_json, verify_manifest
from . import labels, maps, metrics
from .common import (
    AUDIT_STAGE,
    CAVEAT,
    READINESS_STAGE,
    SNAPSHOT,
    demand,
    file,
    inputs,
    record,
    stage_dir,
    tables,
)

FILENAME = "Phase3_5_Complete_Verification.md"
TITLES = {
    "INDEPENDENT_AUDIT": "Executive audit summary and baseline integrity",
    "METRIC_VERIFICATION": "Full model and metric audit",
    "BOOTSTRAP_VERIFICATION": "Paired spatial block bootstrap",
    "BARE_OPEN_AUDIT": "Bare/open rule and spatial enrollment audit",
    "WORLDCOVER_AUDIT": "WorldCover investigation and 28-site evidence",
    "CORRECTIONS": "Defect register and corrections",
    "PHASE4_RECONCILIATION": "Phase 4 impact and reconciled results",
    "VERIFICATION_HANDOFF": "Reproducibility, limitations and final decision",
}
REQUIRED = (
    *TITLES.values(),
    "Exact software test evidence",
    "Registered SHA-256 evidence",
    "Deterministic audit sample and code",
    "Complete metric evidence and appendices",
)


def readiness(material, limitations):
    if material:
        return "NO_GO_PHASE_5"
    return "CONDITIONAL_GO_PHASE_5" if limitations else "GO_PHASE_5"


def impacts(original):
    """Give the ambiguous legacy ID separate active records."""
    demand(
        len({r["id"] for r in original}) == len(original),
        "Historical machine register has duplicate IDs",
    )
    legacy = next(r for r in original if r["id"] == "P3-L03")
    demand(legacy["classification"] == "UNRESOLVED", "Unexpected historical defect ID meaning")
    existing = {r["id"]: r for r in original}
    rows = [
        (
            "P3-D01",
            "Historical provenance collision",
            existing["P3-D01"]["reproduction"],
            "NO_PHASE4_EFFECT",
            "Reverified exact manifest and model hashes. Historical fix retained.",
        ),
        (
            "P3-D02",
            "Fractional Dynamic World scene edge",
            existing["P3-D02"]["reproduction"],
            "STATISTICAL_INTERPRETATION_CHANGE",
            "Confirmed exclusion of 948 site-years from design. Phase 4 keeps its documented seam sensitivity.",
        ),
        (
            "P3-L01",
            "Shared satellite label source",
            existing["P3-L01"]["finding"],
            "STATISTICAL_INTERPRETATION_CHANGE",
            "Report spatially held-out agreement to a satellite proxy.",
        ),
        (
            "P3-L02",
            "Selective target frame",
            existing["P3-L02"]["finding"],
            "STATISTICAL_INTERPRETATION_CHANGE",
            "Bootstrap covers the retained block frame and fixed trained seeds.",
        ),
        (
            "P3-MASK01",
            "Expected evaluation masking",
            "Original audit prose assigned this meaning to P3-L03.",
            "DOCUMENTATION_ONLY",
            "Active register uses its own identifier and records no computational change.",
        ),
        (
            "P3-REF01",
            "Independent reference availability",
            "Original machine register assigned this meaning to P3-L03.",
            "UNRESOLVED_DEPENDENCY",
            "Independent land-cover and change validation remain unavailable. No analytical reference data were added.",
        ),
        (
            "P3-WC01",
            "Unmapped context counted as mismatch",
            "Six 2019 herbaceous wetland values were coded as mismatches. Five are in the bare/open comparison.",
            "STATISTICAL_INTERPRETATION_CHANGE",
            "Versioned mapped-only WorldCover comparison. Model targets, scores, and maps remain identical.",
        ),
        (
            "P35-LABEL01",
            "Frozen class-4 passthrough",
            "Derived label recipes could inherit a frozen bare/open candidate even when it failed their own gates.",
            "NO_PHASE4_EFFECT",
            "Restricted fallback to codes 1–3 for derived recipes. Rebuilt every actual archived pool and compared exact labels.",
        ),
        (
            "P35-SENS01",
            "Proxy-map instability",
            "Low shared gain, class-4 ambiguity, seasonal differences and patch-size sensitivity remain.",
            "STATISTICAL_INTERPRETATION_CHANGE",
            "Carry the limitations into any conditional thermal comparison. No independent change claim.",
        ),
    ]
    outcome = pd.DataFrame(
        rows, columns=["id", "issue", "observed_evidence", "phase4_effect", "disposition"]
    )
    demand(outcome.id.is_unique, "Active finding IDs must be unique")
    outcome["invalidate_numeric_phase4"] = False
    return outcome


def verify_snapshot(settings):
    p = settings.local(SNAPSHOT)
    snap = read_json(p)
    entries = snap["verified_files"]
    for row in entries:
        path = settings.local(row["path"])
        demand(
            path.is_file()
            and path.stat().st_size == row["bytes"]
            and sha256_file(path) == row["sha256"],
            f"Protected baseline changed: {row['path']}",
        )
    return snap


def verify_sites(local, remote):
    q = local.merge(
        remote, on="pixel_id", how="left", validate="one_to_one", suffixes=("", "_scene")
    )
    demand(
        len(q) == 28
        and q.pixel_id.is_unique
        and q.year.eq(2024).all()
        and q.worldcover_year.eq(2021).all(),
        "Wrong location frame or product years",
    )
    retrieved = q.acquired.notna()
    demand(
        (q.loc[retrieved, "x"] == q.loc[retrieved, "x_scene"]).all()
        and (q.loc[retrieved, "y"] == q.loc[retrieved, "y_scene"]).all(),
        "Same-year imagery location drift",
    )
    convert = Transformer.from_crs(32643, 4326, always_xy=True)
    q["longitude"], q["latitude"] = convert.transform(q.x, q.y)
    x, y = Transformer.from_crs(4326, 32643, always_xy=True).transform(q.longitude, q.latitude)
    demand(
        np.allclose(q.x, x, rtol=0, atol=1e-4) and np.allclose(q.y, y, rtol=0, atol=1e-4),
        "Audit coordinate transformation fails round trip",
    )
    q["winning_date_fraction"] = q.bare_win_days / q.dw_days
    q["context_year_gap"] = 3
    q["reason_considered"] = [
        "Matched thematic group at a three-year offset"
        if code == 60
        else f"{klass} in 2021 versus {scl} Sentinel scene class in 2024. Exposed soil seasonality or mixed cover remains possible."
        for code, klass, scl in zip(
            q.worldcover_code, q.worldcover_class, q.center_scl, strict=True
        )
    ]
    q["resolved"] = False
    return q


def raster_prediction_sample(settings, docs):
    _, ev = docs["phase3.evaluate_final"]
    _, final = docs["phase3.design_final"]
    _, mo = docs["phase3.mosaics"]
    original = read_json(file(settings, mo, "layer_index.json"))
    pred = pd.read_parquet(file(settings, ev, "proxy_predictions.parquet"))
    points = pd.read_parquet(
        file(settings, final, "points.parquet"), columns=["year", "pixel_id", "x", "y"]
    )
    proof = []
    keep = pred.query(
        "method == 'temporal' and classifier == 'rf' and budget == 100 and seed == 11"
    )
    for r in original["products"]:
        if r["role"] != "class":
            continue
        t = keep[(keep.family == r["family"]) & (keep.year == r["year"])].merge(
            points, on=["year", "pixel_id"], validate="one_to_one"
        )
        xy = list(zip(t.x, t.y, strict=True))
        with rasterio.open(settings.local(r["path"])) as ds:
            values = [int(v[0]) for v in ds.sample(xy)]
        t["map_prediction"] = values
        demand(
            t.map_prediction.eq(t.predicted).all(),
            "Citywide maps disagree with archived RF held-out replay",
        )
        proof.append(
            t[["year", "family", "pixel_id", "x", "y", "label", "predicted", "map_prediction"]]
        )
    return pd.concat(proof, ignore_index=True)


def _check_file(path, decision):
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="strict")
    demand(
        0 < len(raw) < 512_000_000 and all(f"## {title}\n" in text for title in REQUIRED),
        "Mandatory sections or size limit failed",
    )
    demand(
        CAVEAT in text
        and f"**{decision}**" in text
        and "data:image/" not in text
        and "\ufffd" not in text,
        "Upload qualification, readiness or UTF-8 structural check failed",
    )
    return {
        "bytes": len(raw),
        "megabytes_decimal": len(raw) / 1_000_000,
        "sha256": sha256_file(path),
        "encoding": "UTF-8 strict",
        "required_sections": list(REQUIRED),
    }


def _sections(data):
    (snap, metric, label, scene, map_audit, raw_defects, phase4, software, audit_paths) = data[
        "summary"
    ]
    rf = data["rf"]
    boot = data["primary_bootstrap"]
    world = data["sites"]
    counts = world.groupby(["worldcover_code", "worldcover_class"], as_index=False).size()

    def asjson(x):
        import json

        return "```json\n" + json.dumps(x, ensure_ascii=False, indent=2) + "\n```"

    output = {}
    output["INDEPENDENT_AUDIT"] = (
        f"**{data['decision']}**\n\n"
        f"All {len(snap['verified_files']):,} registered baseline files retained their hashes. "
        "The initial workspace had no Git metadata, so a tracked/untracked distinction was unavailable. "
        f"The replay covered {metric['models']:,} fitted artifacts and {metric['replayed_rows']:,} prediction rows. "
        "The four map IDs and central Phase 4 pixel totals were reproduced. Two confirmed implementation issues affected "
        "future class-4 eligibility and the legacy WorldCover context denominator, respectively. "
        "Actual archived model target membership and the built-up-change calculations were preserved. "
        "The phase decision is conditional because the experiment uses satellite proxy labels.\n\n"
        + md(data["completeness"])
        + "\n\n#### Active study geometry and protocol\n\n"
        + asjson(
            {
                "protocol": snap["phase3_protocol"],
                "spatial": snap["active_config"]["spatial"],
                "experiment": snap["active_config"]["experiment"],
                "windows": snap["active_config"]["windows"],
            }
        )
    )
    output["METRIC_VERIFICATION"] = (
        "The experiment crosses six label recipes, two years, five nominal budgets, ten seeds, two feature sets and three estimators. "
        f"The independent ranked-prefix audit found {metric['models']} eligible cells and {metric['unsupported']} unsupported cells. "
        "The unsupported cells failed at least one class rank requirement under the frozen 50 m spacing, "
        "block caps, and draw policy. This does not prove an optimum over all possible training samples. "
        "The experiment used 360 RF, 360 logistic regression and 360 k-NN fits. Each model predicts the identical fixed final points for its year. "
        "The audit checked prediction uniqueness, source labels, point and block IDs, fitting membership hashes, "
        "artifact IDs and the full confusion matrix. The archived score replay reproduces every class prediction.\n\n"
        "Mean seed macro F1 weights each of ten separately evaluated fits equally. Pooled F1 computes one ratio from the sum "
        "of the ten confusion matrices. Median F1 reports the center of the ten fit scores. These estimands differ because F1 "
        "is nonlinear. Macro precision gives a zero contribution when a class has no predictions. Per-class precision in that "
        "case is undefined and recorded with a blank.\n\n"
        + md(rf)
        + "\n\n#### Exact discrepancy audit\n\n"
        + asjson(metric["maximum_absolute_discrepancies"])
        + "\n\n"
        + f"Largest absolute max-score replay difference was {data['replay'].max_score_absolute_delta.max():.9g}. "
        "Reported timing measurements are archival measurements. The audit did not benchmark runtime."
    )
    output["BOOTSTRAP_VERIFICATION"] = (
        "The resampling unit is the held-out 2 km block, with repeated draws preserving multiplicity. One random block draw "
        "applies jointly to both feature families and all ten trained seeds. Within each selected block the original predictions remain paired. "
        "The calculation aggregates confusion counts before recomputing F1, forms AlphaEarth minus Sentinel-2 within each seed, "
        "then averages the ten differences. Four-class percentile intervals use linear 2.5th and 97.5th percentiles. "
        "A draw missing an observed class is discarded for the four-class estimand and its omission is counted. "
        "This conditions the intervals on class support and the 39 or 42 retained blocks. The two year groups each exclude "
        "respectively 3 and 6 of the 999 deterministic draws. The ten fits reuse one holdout and are not independent geographical draws. "
        "These intervals characterize proxy comparison on the retained blocks conditional on trained fits. Inference to all BBMP, "
        "reference label error, spatial dependence extending across blocks and broad feature-family superiority remain outside this interval. "
        "[Spatial validation design context](https://www.biom.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf/at_download/file)\n\n"
        + md(boot)
        + "\n\nThe exact random stream reproduced the original endpoints within floating-point serialization. "
        "The second implementation draws block indices directly in 4,999 replicates with seed 83179. Its four primary intervals "
        "also place the observed proxy difference above zero. It is a Monte Carlo sensitivity on the same held-out blocks."
    )
    output["BARE_OPEN_AUDIT"] = (
        "The corrected primary rule requires an annual bare winner, annual bare ≥0.34, margin ≥0.06, at least half of valid "
        "dates won by bare, at least six dates, at least three quarters, ≥0.31 in at least two quarterly bare scores, "
        "daily peak ≥0.44, frozen 3×3 homogeneity, and valid common features. Geometry gates the 2 km allocation, "
        "strict >250 m distance to other split blocks, archive-reference exclusion and seam quarantine. "
        "The audit independently rebuilt each candidate raster with the corrected fallback and compared all activated split tiles. "
        f"It separately reconstructed {data['checked_neighborhoods']:,} eligible full 3×3 class-4 windows from the published winner array. "
        "At tile rims or near the outer boundary the archived native QA supplies the homogeneity flag where a complete published "
        "array neighborhood is unavailable. The verified changed-guard difference is zero across those archived enrollments.\n\n"
        + md(data["support"])
        + "\n\n#### Threshold sensitivity\n\n"
        + md(data["thresholds"])
        + "\n\nThe threshold rows remove one rule at a time while keeping the remaining rules and geometry. "
        "The largest changes under this diagnostic arise from the margin and homogeneity in 2019 and the homogeneity in 2024. "
        "The spatial table gives the leading blocks; the complete counts and all class-4 rank budgets appear in the appendix. "
        "Agreement with the conservative or spectral recipe increases internal support, with a shared observational source. "
        "Locations near a cutoff, short-lived exposed soil, dry vegetation, and mixed impervious surfaces are plausible ambiguities. "
        "[Dynamic World product study](https://doi.org/10.1038/s41597-022-01307-4)\n\n"
        + md(data["strong_blocks"])
        + "\n\n#### Leakage and assignment\n\n"
        + md(data["splits"])
        + "\n\n"
        + md(
            [
                {"split_pair": k, "nearest_centers_m": v}
                for k, v in label["minimum_between_split_distance_m"].items()
            ]
        )
        + "\n\nTrain, calibration and final have disjoint IDs across years. Archived signatures verify frozen training "
        "membership, and the unlock pins the pre-final model and calibration hashes with the prespecified temporal RF seed-11 budget 100. "
        "The training code consumes no final artifact. Spatially held-out proxy agreement can share sensor and temporal signals. "
        "Dynamic World labels derive from Sentinel-2, and the Sentinel predictor shares that sensor and may share scene dates. "
        "AlphaEarth embeddings can also encode related sensor and temporal information. This is source dependence, with no evidence of split-ID leakage."
    )
    quick = [
        c
        for c in (
            "pixel_id",
            "x",
            "y",
            "worldcover_class",
            "annual_bare",
            "dw_margin",
            "winning_date_fraction",
            "sentinel_ndvi",
            "sentinel_ndbi",
            "acquired",
            "center_scl",
            "center_cs_cdf",
            "reason_considered",
            "resolved",
        )
    ]
    output["WORLDCOVER_AUDIT"] = (
        "Re-read the pinned WorldCover context values at all 1,029 projected design centers and matched all archived raw codes. "
        "WorldCover v100 represents 2020 and v200 represents 2021. Both have nominal 10 m sampling. "
        "The ancillary graph mosaics and reprojects discrete Map values to the UTM prediction grid using the default nearest-neighbor method. "
        "Sampling used the frozen EPSG:32643 center indexed from tile transforms. The 28-site table contains WGS84 coordinates "
        "from a checked round trip. Product definitions and algorithms differ. Cropland and shrubland are broad cover "
        "categories that can still appear exposed at a particular date. [ESA WorldCover product versions](https://esa-worldcover.org/en/data-access)\n\n"
        + asjson(label["input_worldcover_assets"])
        + "\n\n"
        + md(data["world_summary"])
        + "\n\nThe comparable-only 2019 class-4 denominator is 28. The full legacy denominator is 33, "
        "including five unmapped herbaceous wetlands. One more wetland entry is in the vegetation subset. Water results remain "
        "44 of 82 and 78 of 86. There are no nodata target rows. In 2024, 27 of the 28 Dynamic World bare/open sites "
        "were vegetation groups in WorldCover 2021. The 28 authenticated 2024 scenes all have valid clear centers and "
        "Sentinel scene classification code 5 (non-vegetated), which can include exposed ground or other non-vegetated surfaces. "
        f"Annual bare scores range {world.annual_bare.min():.3f}–{world.annual_bare.max():.3f}. "
        f"The frozen Jan–Apr NDVI ranges {world.sentinel_ndvi.min():.3f}–{world.sentinel_ndvi.max():.3f}. "
        "Those observations support exposed/non-green conditions at the sampled dates. Temporal land-cover change, seasonal exposure, "
        "class definition and mixed-pixel effects cannot be separated per site with the available evidence. All 28 land-cover identities "
        "remain independently unresolved, including the one thematic match. Scene asset IDs and every annual Dynamic World probability "
        "appear in the complete 28-site appendix. [WorldCover class definitions](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200)\n\n"
        + md(counts)
        + "\n\n"
        + md(world[quick])
    )
    output["CORRECTIONS"] = (
        "The frozen audit Markdown used P3-L03 for expected masking. The original machine register used P3-L03 "
        "for missing independent reference observations. They were written independently and encoded different concepts. "
        "The active records are P3-MASK01 and P3-REF01. The original Markdown and registered JSON remain checksum-exact. "
        "Three active Python files were changed. Phase 3 `reporting.py` now emits separate findings. "
        "`metrics.py` marks unmapped class and nodata as distinct states with undefined comparison agreement. "
        "`design.py` restricts fallbacks in derived class-4 recipes to codes 1–3. The archived frozen comparator still retains any "
        "class-4 candidates admitted by its own rules. Tests exercise both fixes. No archived pool changed in the corrected replay.\n\n"
        + md(raw_defects)
    )
    output["PHASE4_RECONCILIATION"] = (
        f"All {map_audit['checked_phase3_mosaics']} original mosaics and {map_audit['checked_phase3_product_tiles']} original "
        "product tiles were cross-checked with raster metadata, frozen per-family feature masks, mosaic lineage and tile bytes. "
        f"The audit also compared {data['raster_replay_rows']:,} held-out model predictions with the class mosaics. "
        "The within-year counts use the two-family valid mask for each year. The primary change comparison uses the four-map intersection. "
        "All original Phase 4 checksums were preserved. The prior upload retains the historical pending status. This audit and its "
        "reconciliation manifest supersede that status for current use. Corrected WorldCover denominators supersede the corresponding "
        "legacy context interpretation. The numerical raster, table and figure artifacts remain valid as proxy-derived analyses.\n\n"
        + md(data["endpoint_maps"])
        + "\n\n"
        + md(data["phase4_totals"])
        + "\n\n"
        + md(data["agreement"])
        + "\n\n#### Cross-phase impact by issue\n\n"
        + md(raw_defects[["id", "phase4_effect", "invalidate_numeric_phase4", "disposition"]])
        + "\n\nVery low shared gain, marked within-year class disagreement, bare/open ambiguity, sparse patch sensitivity and "
        "seasonal Sentinel-2 changes constrain spatial interpretation. Archived 25-pixel filtering withheld approximately "
        "35.5% and 68.7% of AlphaEarth and Sentinel-2 predicted changes on common support. Sentinel seasonal replay "
        "changed 10.46%–14.11% of endpoints on a bounded 1 km tile. The archived Phase 4 parent validator treats its pending "
        "status snapshot as stale when an audit arrives. The Phase 3.5 reconciled validator verifies the old dependency chain "
        "byte-for-byte and records the current status without regenerating its rasters. No validation of real-world change follows."
    )
    output["VERIFICATION_HANDOFF"] = (
        "**" + data["decision"] + "**\n\n"
        "The engineering and numerical audits reconcile the upstream maps. Any later thermal analysis must treat change masks "
        "as proxy-supervised predictions and preserve the common mask and sensitivity qualification. Independent reference "
        "and causal inference remain outside the evidence. Phase 5 was not executed.\n\n"
        + md([{"stage": k, "path": p, "sha256": d} for k, p, d in audit_paths])
        + "\n\n#### Commands from the project root\n\n"
        + data["commands"]
        + "\n\nLocal binary assets are required to repeat full-model loading or tile decoding. The following package embeds "
        "the complete prediction-derived metric audit, representative rows, exact source checksums and all high-priority tables."
    )
    return output


def package(settings, metric_path, label_path, imagery_path, map_path, tests_path):
    docs = inputs(settings)
    snap = verify_snapshot(settings)
    apaths = dict(
        zip(
            ("metrics", "labels", "imagery", "maps"),
            (metric_path, label_path, imagery_path, map_path),
            strict=True,
        )
    )
    reports = {k: verify_manifest(settings, p) for k, p in apaths.items()}
    demand(
        all(
            reports[k]["stage"] == f"{AUDIT_STAGE}.{k}" and reports[k]["status"] == "PASSED"
            for k in apaths
        ),
        "A required independent audit stage lacks complete evidence",
    )
    metric = reports["metrics"]["details"]
    label = reports["labels"]["details"]
    scene = reports["imagery"]["details"]
    map_audit = reports["maps"]["details"]
    demand(
        metric["model_replay"]
        and metric["models"] == 1080
        and map_audit["phase4_raw_results_reproduced"],
        "Required model or Phase 4 audit is incomplete",
    )
    tests = tests_path.read_text(encoding="utf-8")
    exit_codes = [int(v) for v in re.findall(r"Exit code: (\d+)", tests)]
    result = {
        k: int(re.findall(rf"(\d+) {k}\b", tests)[-1]) if re.findall(rf"(\d+) {k}\b", tests) else 0
        for k in ("passed", "failed", "skipped")
    }
    demand(
        len(exit_codes) == 3
        and "ruff format --check src tests scripts" in tests
        and "-m pytest -q" in tests,
        "Expected all three exact software commands",
    )
    decision = readiness(bool(any(exit_codes) or not result["passed"]), True)
    source = [
        settings.local(SNAPSHOT),
        *apaths.values(),
        tests_path,
        *[docs[k][0] for k in ("phase3.report", "phase3.evaluate_final", "phase4.dependency")],
    ]
    code = [
        *sorted(Path(__file__).parent.glob("*.py")),
        *[
            settings.local(x)
            for x in (
                "scripts/phase35.py",
                "tests/test_phase35.py",
                "src/bengaluru_gis/phase3/design.py",
                "src/bengaluru_gis/phase3/metrics.py",
                "src/bengaluru_gis/phase3/reporting.py",
            )
        ],
    ]
    root = stage_dir(settings, "readiness", [*source, *code], Path(__file__))
    ready_path = root / "manifest.json"

    def table(stage, name):
        return pd.read_csv(file(settings, reports[stage], name + ".csv"))

    original = read_json(file(settings, docs["phase3.report"][1], "defect_register.json"))
    defects = impacts(original)
    target = verify_sites(
        table("labels", "worldcover_2024_bare_sites"), table("imagery", "sentinel_same_year")
    )
    raster_replay = raster_prediction_sample(settings, docs)
    demand(len(raster_replay) == 2058, "Unexpected raster match population")
    m = table("metrics", "paired_bootstrap")
    a = table("metrics", "paired_bootstrap_independent_stream")
    primary = m.query("method == 'temporal' and classifier == 'rf' and metric == 'macro_f1'").drop(
        columns=["method", "classifier", "metric"]
    )
    alternative = a.query("method == 'temporal' and classifier == 'rf' and metric == 'macro_f1'")[
        ["year", "budget", "ci_2_5", "ci_97_5", "usable_draws"]
    ]
    primary = primary.merge(
        alternative, on=["year", "budget"], validate="one_to_one", suffixes=("_exact", "_alt")
    )
    phase4 = docs["phase4.dependency"][1]["details"]
    stages = [
        (k, p.relative_to(settings.root).as_posix(), sha256_file(p)) for k, p in apaths.items()
    ]
    p4_anchor = docs["phase4.dependency"][0]
    stages.append(
        (
            "preserved_phase4",
            p4_anchor.relative_to(settings.root).as_posix(),
            sha256_file(p4_anchor),
        )
    )
    blocks = (
        table("labels", "class4_spatial_blocks")
        .query("method == 'temporal'")
        .sort_values(["year", "candidates"], ascending=[True, False])
    )
    leaders = blocks.groupby("year").head(5)
    supports = blocks.groupby("year").candidates.sum()
    leaders = leaders.assign(fraction_of_year=leaders.candidates / leaders.year.map(supports))
    completion = [
        ("Frozen provenance, manifest hashes and boundary", "INDEPENDENTLY_RECOMPUTED"),
        ("All model artifact predictions and evaluation tables", "INDEPENDENTLY_RECOMPUTED"),
        ("Factorial eligibility and rank prefixes", "INDEPENDENTLY_RECOMPUTED"),
        ("Paired intervals and independent random stream", "INDEPENDENTLY_RECOMPUTED"),
        (
            "Class-4 pools, actual target classes, split geometry and spacing",
            "INDEPENDENTLY_RECOMPUTED",
        ),
        ("Historical training, fitting procedure and pre-final data flow", "SOURCE_INSPECTED"),
        ("WorldCover class interpretation and original export graph", "SOURCE_INSPECTED"),
        (
            "WorldCover coded context and same-year authenticated scene selection",
            "INDEPENDENTLY_RECOMPUTED",
        ),
        ("Independent physical labels at the 28 locations", "NOT_VERIFIED"),
        ("Phase 3 maps and central Phase 4 pixel statistics", "INDEPENDENTLY_RECOMPUTED"),
        ("Phase 4 seasonal and patch-size sensitivity in this 3.5 audit", "SOURCE_INSPECTED"),
        ("True urban expansion or causal relationship", "NOT_VERIFIED"),
        ("Original timing and resource claims", "REPORT_ONLY"),
    ]
    flags = " ".join(
        f"--{n} '{p.relative_to(settings.root).as_posix()}'" for n, p in apaths.items()
    )
    test_rel = tests_path.relative_to(settings.root).as_posix()
    ready_rel = ready_path.relative_to(settings.root).as_posix()
    cmd_lines = [
        "$py = '.\\.venv\\Scripts\\python.exe'",
        *[f"& $py scripts/phase35.py {stage}" for stage in apaths],
        f"& ./scripts/phase4_software.ps1 -Report '{test_rel}'",
        f"& $py scripts/phase35.py package {flags} --tests '{test_rel}'",
        f"& $py scripts/phase35.py validate --readiness '{ready_rel}'",
    ]
    commands = "```powershell\n" + "\n".join(cmd_lines) + "\n```"
    replay = table("metrics", "artifact_replay")
    reporting = {
        "summary": (snap, metric, label, scene, map_audit, defects, phase4, result, stages),
        "rf": table("metrics", "primary_rf_summary"),
        "primary_bootstrap": primary,
        "sites": target,
        "world_summary": table("labels", "worldcover_summary"),
        "support": table("labels", "class4_support"),
        "thresholds": table("labels", "threshold_sensitivity"),
        "strong_blocks": leaders,
        "splits": table("labels", "frozen_partitions"),
        "endpoint_maps": table("maps", "endpoint_maps"),
        "phase4_totals": table("maps", "phase4_recomputed"),
        "agreement": table("maps", "phase4_recomputed_paired"),
        "completeness": pd.DataFrame(completion, columns=["component", "evidence_status"]),
        "raster_replay_rows": len(raster_replay),
        "checked_neighborhoods": int(
            table("labels", "checked_tiles").independently_checked_neighborhoods.sum()
        ),
        "replay": replay,
        "commands": commands,
        "decision": decision,
    }
    bodies = _sections(reporting)
    generated = tables(
        root,
        active_defect_register=defects,
        phase4_impact_matrix=defects,
        worldcover_2024_bare_site_evidence=target,
        citywide_class_replay=raster_replay,
        completeness=reporting["completeness"],
    )
    corrected = table("labels", "worldcover_sites_all")
    corrected["context_agreement_legacy"] = corrected.context_agreement
    corrected["context_agreement"] = corrected.mapped_only_agreement
    generated += tables(root, worldcover_context_v2=corrected)
    full_metrics = {
        "Model metrics, all 1,080 fits": table("metrics", "all_model_metrics"),
        "Per-class precision, recall, F1 and support": table("metrics", "per_class_metrics"),
        "All count confusion cells": table("metrics", "confusion_matrices"),
        "All 3,600 planned cells and exclusions": table("metrics", "execution_matrix"),
        "All seed aggregation contrasts": table("metrics", "learning_curve_audit"),
        "All original-stream interval recomputations": m,
        "All independent-stream interval recomputations": a,
        "All model output replays and artifact IDs": replay,
        "Class-4 spatial distribution": blocks,
        "All class-4 feasibility rows by budget and seed": table("labels", "class4_feasibility"),
        "Complete 28-site WorldCover and Sentinel evidence": target,
        "Independently counted Phase 4 matrices": table("maps", "phase4_recomputed_matrices"),
    }
    hashes = {r["path"]: r for r in snap["verified_files"]}
    hashes.update(
        {r["path"]: r for doc in reports.values() for r in doc["inputs"] + doc["outputs"]}
    )
    for p in [*source, *code, *generated]:
        path = p.relative_to(settings.root).as_posix()
        hashes[path] = {"path": path, "bytes": p.stat().st_size, "sha256": sha256_file(p)}
    article = (
        "# Phase 3.5 Independent Scientific Audit and Phase 4 Reconciliation\n\n"
        "**"
        + CAVEAT
        + "**\n\n"
        + "\n\n".join(f"## {TITLES[k]}\n\n{v}" for k, v in bodies.items())
        + "\n\n## Exact software test evidence\n\n"
        + f"{result['passed']} passed, {result['failed']} failed, {result['skipped']} skipped.\n\n"
        + "```text\n"
        + tests.strip()
        + "\n```\n\n"
        + "## Registered SHA-256 evidence\n\n"
        + "The following includes the original boundary, original Phase 3/4 package and manifests, all original model hashes, "
        "the immutable source inventory and the added audit outputs.\n\n"
        + csv_block(pd.DataFrame(sorted(hashes.values(), key=lambda row: row["path"])))
        + "\n\n## Deterministic audit sample and code\n\n"
        + csv_block(table("metrics", "prediction_sample"))
        + "\n\n"
        + csv_block(table("labels", "candidate_audit_sample"))
        + "\n\n"
        + csv_block(table("maps", "raster_sample"))
        + "\n\n"
        + "\n\n".join(
            "```python\n" + inspect.getsource(fn).rstrip() + "\n```"
            for fn in (
                metrics.confusion,
                metrics.score,
                metrics.bootstrap,
                labels.bare_checks,
                maps.events,
                readiness,
            )
        )
        + "\n\n## Complete metric evidence and appendices\n\n"
        + "\n\n".join(f"### {name}\n\n{csv_block(data)}" for name, data in full_metrics.items())
        + "\n"
    )
    archive = root / FILENAME
    target_path = settings.local(FILENAME)
    atomic_text(archive, article)
    first = _check_file(archive, decision)
    atomic_text(target_path, article)
    check = _check_file(target_path, decision)
    demand(first == check, "Uploaded file differs from the versioned package")
    check_path = root / "package_checks.json"
    write_json(check_path, check)
    generated.extend((archive, target_path, check_path))
    for key, body in bodies.items():
        name = f"PHASE3_5_{key}.md"
        p = root / name
        value = f"# Phase 3.5 — {TITLES[key]}\n\n{CAVEAT}\n\n{body}\n"
        atomic_text(p, value)
        atomic_text(settings.local("docs/" + name), value)
        generated.append(p)
    marker_append(
        settings.local("docs/PHASE_STATUS.md"),
        "phase35",
        f"## Phase 3.5 · Independent technical audit\n\n**{decision}**\n\n"
        f"{CAVEAT}\n\n"
        "Replayed all 1,080 models, 555,660 held-out rows, and the paired-block intervals. The four endpoint maps "
        "and the original Phase 4 change statistics reconciled without numerical changes. The historical upload remains "
        "a preserved pending-status snapshot. The only numerical interpretation correction is the comparable-only 2019 WorldCover "
        "denominator. Phase 5 has not been run.\n\n"
        f"[Audit](PHASE3_5_INDEPENDENT_AUDIT.md) · [Phase 4 reconciliation](PHASE3_5_PHASE4_RECONCILIATION.md) · "
        f"[Readiness](../{ready_rel}) · [Upload package](../{FILENAME})",
    )
    return record(
        settings,
        root,
        "readiness",
        [*source, *code],
        generated,
        {
            "phase4_impacts_resolved": decision != "NO_GO_PHASE_5",
            "numeric_phase4_invalidation_required": False,
            "readiness": decision,
            "scientific_wording": CAVEAT,
            "independent_land_cover_reference": False,
            "material_unresolved_defect": decision == "NO_GO_PHASE_5",
            "historical_phase4_snapshot_sha256": phase4["package"]["sha256"],
            "historical_phase4_dependency": p4_anchor.relative_to(settings.root).as_posix(),
            "phase3_models_replayed": metric["models"],
            "prediction_rows_replayed": metric["replayed_rows"],
            "historical_phase4_rasters_preserved": True,
            "worldcover_sites": len(target),
            "authenticated_scenes": scene["actual_scenes"],
            "software": result,
            "package": check,
            "final_decision_scope": "Exploratory analysis of proxy-supervised predictions only.",
        },
        status="PASSED" if decision != "NO_GO_PHASE_5" else "BLOCKED",
    )


def validate(settings, path):
    doc = verify_manifest(settings, path)
    demand(doc["stage"] == READINESS_STAGE, "Expected Phase 3.5 readiness manifest")
    details = doc["details"]
    verify_snapshot(settings)
    original = settings.local(details["historical_phase4_dependency"])
    verify_manifest(settings, original)
    check = _check_file(settings.local(FILENAME), details["readiness"])
    demand(check == details["package"], "Consolidated package metadata changed")
    state, record_paths = phase35(settings)
    demand(
        path in record_paths and state == doc["status"],
        "Phase 4 handoff gate did not recognize the reconciliation",
    )
    return path
