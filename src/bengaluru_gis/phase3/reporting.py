"""Versioned findings, temporal provenance and one technical readiness decision."""

from pathlib import Path

import pandas as pd

from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from ..sampling.inputs import read_json
from .common import HUMAN_REFERENCE, STANDARD, checked, finish, member, run_dir
from .design import protocol


def decision(core, full_maps):
    if not core or not full_maps:
        return "NO_GO_PHASE_4"
    return "CONDITIONAL_GO_PHASE_4"


def reporting(
    settings,
    audit,
    remote,
    feature_probe,
    design,
    models,
    final,
    spatial,
    *,
    maps=None,
    seasonal=None,
    mosaics=None,
    figures=(),
    verification=None,
):
    claims = [
        ("audit", audit),
        ("remote", remote),
        ("feature_probe", feature_probe),
        ("design_train", design),
        ("models", models),
        ("evaluate_final", final),
        ("spatial", spatial),
    ]
    docs = {stage: checked(settings, path, stage) for stage, path in claims}
    cfg, policy = protocol(settings)
    study = Study.load(settings, full_hash=False)
    inputs = [cfg, study.phase1.sources_path, *[path for _, path in claims], *figures]
    if seasonal:
        season = checked(settings, seasonal, "seasonal")
        if sha256_file(models) not in {r["sha256"] for r in season["inputs"]}:
            raise ValueError("Seasonal sensitivity uses a different fitted model set")
        inputs.append(seasonal)
    if verification:
        inputs.append(verification)
    if (
        docs["models"]["details"]["protocol"] != policy["protocol"]
        or docs["evaluate_final"]["details"]["models_evaluated"]
        != docs["models"]["details"]["models_verified"]
        or sha256_file(models) not in {r["sha256"] for r in docs["evaluate_final"]["inputs"]}
        or sha256_file(design) not in {r["sha256"] for r in docs["models"]["inputs"]}
        or sha256_file(design) not in {r["sha256"] for r in docs["spatial"]["inputs"]}
        or not docs["spatial"]["details"]["all_prefixes_verified"]
    ):
        raise ValueError("The date, sampler or model set drifted between stages")
    map_doc = None
    if maps:
        map_doc = checked(settings, maps, "maps")
        if map_doc["details"]["models_sha256"] != sha256_file(models):
            raise ValueError("Maps come from a different fitted model set")
        inputs.append(maps)
    if mosaics:
        mosaics_doc = checked(settings, mosaics, "mosaics")
        if maps is None or mosaics_doc["details"]["map_manifest_sha256"] != sha256_file(maps):
            raise ValueError("Mosaics do not come from the verified full map manifest")
        inputs.append(mosaics)
    ready_maps = bool(
        map_doc
        and map_doc["details"]["ran_citywide"]
        and len(map_doc["details"]["products"]) == 4
        and all(r["tiles"] == len(study.phase1.tiles) for r in map_doc["details"]["products"])
    )
    root = run_dir(settings, "report", inputs, [Path(__file__)])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(settings, root / "manifest.json", "report")[
            "details"
        ]
    previous = pd.read_csv(member(settings, docs["audit"], "eligibility_strata.csv"))
    trend = {}
    for year, part in previous[previous.built_winner_only].groupby("year"):
        n = part.pixels.sum()
        trend[str(year)] = {
            "annual_winner_count": int(n),
            "eligible_count": int(part.loc[part.exclusion == 0, "pixels"].sum()),
            "quarters_ge_3": int(part.loc[part.dw_quarters >= 3, "pixels"].sum()),
            **{
                f"mean_{field}": float((part[field] * part.pixels).sum() / n)
                for field in ("dw_days", "dw_quarters", "s2_clear_days")
            },
        }
        trend[str(year)]["eligible_fraction"] = trend[str(year)]["eligible_count"] / n
    file = root / "built_proxy_eligibility.json"
    write_json(
        file,
        {
            "statistics": trend,
            "claim": "Class eligibility and temporal coverage; no urban change estimate.",
        },
    )
    source_catalog = read_json(study.phase1.sources_path)["details"]["years"]
    inventory = []
    for year, products in source_catalog.items():
        for source, item in products.items():
            if not isinstance(item, dict) or not item.get("assets"):
                continue
            if any(row["date"][:4] != year for row in item["assets"]):
                raise ValueError(
                    "Pinned predictor or Dynamic World observation spills across years"
                )
            inventory.append(
                {
                    "study_year": int(year),
                    "source": source,
                    "collection": item["collection"],
                    "start": item["start_inclusive"],
                    "end_exclusive": item["end_exclusive"],
                    "pinned_assets": item["assets"],
                }
            )
    provenance = root / "source_inventory.json"
    write_json(
        provenance,
        {
            "pinned_sources": inventory,
            "ancillary": [
                {"asset": "ESA/WorldCover/v100/2020", "use": "out-of-year context only for 2019"},
                {"asset": "ESA/WorldCover/v200/2021", "use": "out-of-year context only for 2024"},
            ],
            "frozen_source_manifest_sha256": sha256_file(study.phase1.sources_path),
        },
    )
    defects = root / "defect_register.json"
    write_json(
        defects,
        [
            {
                "id": "P3-D01",
                "classification": "CONFIRMED_BUG",
                "severity": "high provenance",
                "file": "src/bengaluru_gis/classification/models.py",
                "function": "save_model",
                "reproduction": "Two distinct input manifest.json files previously collapse to one digest.",
                "fix": "Use a relative path for colliding basenames and keep legacy singleton keys.",
                "regression": "test_model_provenance_retains_distinct_input_manifests_with_same_basename",
                "numerical_model_effect": "None; both source digests now survive.",
                "historical_outputs": "preserved",
            },
            {
                "id": "P3-D02",
                "classification": "CONFIRMED_BUG",
                "severity": "localized scientific",
                "file": "src/bengaluru_gis/labels/dynamic_world.py",
                "function": "_scores",
                "reproduction": "Frozen grouped reducer applies fractional T43PHQ masks as probability weights.",
                "fix": "New derived diagnostic uses unweighted band grouping and reconstructs daily native values; automated design retains all detected seam exclusions.",
                "regression": "test_native_mosaics_normalize_and_equal_weight_quarters; authenticated transects",
                "numerical_model_effect": "No Phase 3 labels or maps trained using quarantined sites.",
                "historical_outputs": "preserved; no rewrite of Phase 1",
            },
            {
                "id": "P3-L01",
                "classification": "SCIENTIFIC_LIMITATION",
                "finding": "Spatially held-out labels remain satellite-derived.",
            },
            {
                "id": "P3-L02",
                "classification": "DESIGN_TRADEOFF",
                "finding": "Temporal and proxy validity selections restrict inference to retained settings and targets.",
            },
            {
                "id": "P3-MASK01",
                "classification": "EXPECTED_BEHAVIOR",
                "finding": "Evaluation excludes unsupported and split-buffered centers and the quarantined or reserved reference archive.",
            },
            {
                "id": "P3-REF01",
                "classification": "UNRESOLVED",
                "finding": "Availability of independent historical human reference observations under the automated-only decision.",
            },
            {
                "id": "P3-WC01",
                "classification": "CONFIRMED_BUG",
                "finding": "Legacy out-of-year context counted unmapped and nodata entries as class disagreements.",
                "fix": "Keep unmapped class and no-data rows with explicit status and undefined context agreement.",
                "numerical_model_effect": "Context table only. Model training, evaluation and mapping do not consume WorldCover comparisons.",
            },
        ],
    )
    details = {
        "protocol": policy["protocol"],
        "phase4": decision(True, ready_maps),
        "verified_previous_phases": True,
        "real_proxy_models": docs["models"]["details"]["models_verified"],
        "evaluated_models": docs["evaluate_final"]["details"]["models_evaluated"],
        "citywide_maps_verified": ready_maps,
        "reference": HUMAN_REFERENCE,
        "map_scope": "proxy model output; comparative change still requires qualified interpretation",
        "independent_land_cover_accuracy": False,
        "caveat": STANDARD,
    }
    return finish(settings, root, "report", inputs, [file, provenance, defects], details)
