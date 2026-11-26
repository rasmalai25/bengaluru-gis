"""Keep software, training labels, RF inference and independent assessment gates separate."""

import subprocess
import sys
from pathlib import Path

from ..provenance import sha256_file
from ..sampling.inputs import verify_manifest
from .governance import scoped_approval
from .operations import artifact_dir, current_review_state, write_stage
from .records import verify

COMMANDS = (
    ("pytest", "-q"),
    ("ruff", "check", "src", "tests", "scripts"),
    ("ruff", "format", "--check", "src", "tests", "scripts"),
)


def software_checks(settings):
    results = []
    reports = []
    for args in COMMANDS:
        checked = subprocess.run(
            [sys.executable, "-m", *args],
            cwd=settings.root,
            capture_output=True,
            text=True,
            check=False,
        )
        results.append({"command": "python -m " + " ".join(args), "exit": checked.returncode})
        reports.append(f"{results[-1]['command']}\n{checked.stdout}{checked.stderr}")
    scripts = sorted(
        path
        for name in ("src", "tests", "scripts")
        for path in settings.local(name).rglob("*.py")
        if "__pycache__" not in path.parts
    )
    root = artifact_dir(settings, "software", scripts, {"commands": results, "transcript": reports})
    file = root / "verification.txt"
    file.write_text("\n".join(reports), encoding="utf-8")
    return write_stage(
        settings,
        root,
        "phase2b.software",
        scripts,
        [file],
        {"checks": results},
        status="PASSED" if all(r["exit"] == 0 for r in results) else "FAILED",
    )


def _linked(report, path):
    return sha256_file(path) in {i["sha256"] for i in report["inputs"]}


def readiness(
    settings,
    *,
    integrity,
    seam,
    discovery,
    plan,
    consensus,
    budgets,
    reference,
    software=None,
    review_qa=None,
    approval=None,
    water=None,
    models=None,
):
    paths = [integrity, seam, discovery, plan, consensus, budgets, reference]
    verification = verify(settings, integrity, "phase2b.integrity")
    seaming = verify(settings, seam, "phase2b.seam")
    verify(settings, discovery, "phase2a.discovery")
    packets = verify(settings, plan, "phase2b.review_plan")
    agreement = verify_manifest(settings, consensus)
    matrix = verify(settings, budgets, "phase2b.budgets")
    reference_status = verify(settings, reference, "phase2b.reference_workflow")
    if (
        not _linked(verification, seam)
        or not _linked(packets, seam)
        or not _linked(packets, discovery)
        or agreement["stage"] != "phase2a.review_consensus"
        or not _linked(agreement, plan)
        or not _linked(agreement, discovery)
        or not _linked(reference_status, plan)
    ):
        raise ValueError("Readiness prerequisites refer to different verified runs")
    if software:
        paths.append(software)
        tested = verify_manifest(settings, software)
        if tested["stage"] != "phase2b.software":
            raise ValueError("Provide the Phase 2B software verification report")
        tests_ok = tested["status"] == "PASSED" and all(
            row["exit"] == 0 for row in tested["details"]["checks"]
        )
    else:
        tests_ok = False
    review_verified = False
    if review_qa:
        paths.append(review_qa)
        operated = verify(settings, review_qa, "phase2b.review_qa")
        review_verified = (
            _linked(operated, plan) and len(operated["details"]["workbench_smoke"]) == 4
        )
    selected = matrix["details"]["fit_permitted_budgets"]
    approval_ok = False
    if approval:
        paths.extend([approval, *([water] if water else [])])
        scoped_approval(settings, discovery, approval, water)
        approval_ok = True
    elif water:
        raise ValueError("Water scope cannot substitute for class-4 approval")
    if matrix["details"]["phase2b_approved_preparation"]:
        prepared = settings.local(matrix["inputs"][0]["path"])
        preparation = verify(settings, prepared, "phase2b.prepare_supplement")
        if (
            not approval_ok
            or not _linked(preparation, approval)
            or not _linked(preparation, consensus)
        ):
            raise ValueError("Selected training budgets use different review or decision evidence")
        if (water is not None) != (
            preparation["details"]["approval"]["water_decision"] is not None
        ):
            raise ValueError("Water decision scope differs from the prepared budget")
        if water is not None and not _linked(preparation, water):
            raise ValueError("Water decision checksum differs from prepared budget")
    first = 50 in selected
    model_state = {
        "genuine_rf": 0,
        "bounded_verified": 0,
        "citywide_verified": 0,
        "state": "BLOCKED",
    }
    if models:
        model_report = verify(settings, models, "phase2b.models")
        paths.append(models)
        if not _linked(model_report, budgets) or model_report["data_status"] != "real":
            raise ValueError("Model report does not use the verified real training budget")
        proof = model_report["details"]
        combinations = {
            (year, family) for year in settings.years for family in ("alphaearth", "sentinel")
        }
        if (
            proof["budget"] != 50
            or len(proof["models"]) != 4
            or {(r["year"], r["family"]) for r in proof["models"]} != combinations
        ):
            raise ValueError("Readiness needs the four verified first-budget RF models")
        for entry in model_report["outputs"]:
            output = settings.local(entry["path"])
            if output.name == "city_manifest.json":
                verify(settings, output, "phase2.infer")
        bounded = sum(
            row["bounded_verified"] and row["repeat_checksums_identical"]
            for row in proof["inference"]
        )
        city = sum(row["citywide_verified"] for row in proof["inference"])
        model_state = {
            "genuine_rf": len(proof["models"]),
            "bounded_verified": bounded,
            "citywide_verified": city,
            "state": "VERIFIED_WITH_REAL_DATA" if city == len(combinations) else "CITYWIDE_PENDING",
        }
    ref = reference_status["details"]
    training_ids = {name.casefold() for name in agreement["details"].get("reviewers", {}).values()}
    reference_ids = {name.casefold() for name in ref.get("reviewers", {}).values()}
    if training_ids & reference_ids:
        raise ValueError(
            "Training reviewer identities must remain separate from reference reviewers"
        )
    sealed = False
    if ref["frozen_manifest"]:
        frozen = settings.local(ref["frozen_manifest"])
        checked = verify(settings, frozen, "phase2.reference_adjudication")
        paths.append(frozen)
        sealed = (
            checked["data_status"] == "real"
            and checked["details"]["rows"] == 320
            and checked["details"]["reference_only"]
            and ref["unresolved"] == 0
            and checked["details"]["status"] == "REVIEWED"
        )
    software_state = {
        "state": (
            "VERIFIED_WITH_REAL_DATA" if tests_ok and review_verified else "QA_VERIFICATION_PENDING"
        ),
        "tests_passed": tests_ok,
        "review_workbench_verified": review_verified,
        "frozen_phase1_tiles": verification["details"]["tile_count"],
        "discrepancy": seaming["details"]["disposition"],
        "review_packet_rows": packets["details"]["train_rows"],
    }
    review = {
        "state": "VERIFIED_WITH_REAL_DATA"
        if first and approval_ok
        else (
            "PENDING_HUMAN_APPROVAL"
            if not approval_ok
            else "PENDING_HUMAN_REVIEW"
            if not agreement["details"].get("unapproved_consensus", 0)
            else "BLOCKED"
        ),
        "approval_present": approval_ok,
        "reviewer_submissions": agreement["details"].get("submissions_by_role", {}),
        "unapproved_consensus": agreement["details"].get("unapproved_consensus", 0),
        "approved_class4_sites": matrix["details"]["actual_class4_approved_sites"],
        "first_budget_seed_support": matrix["details"]["first_budget_seed_support"],
        "fit_permitted_budgets": selected,
        "baseline_pairs_verified": bool(
            matrix["details"]["complete_paired_features"]
            and not matrix["details"]["phase2b_approved_preparation"]
        ),
        "amended_pairs_verified": bool(
            matrix["details"]["complete_paired_features"]
            and matrix["details"]["phase2b_approved_preparation"]
        ),
    }
    evaluation = {
        "state": "SEALED_REFERENCE" if sealed else "PENDING_HUMAN_REVIEW",
        "counts": ref["primary_sites"],
        "reserves": ref["ranked_reserves"],
        "calibration_final_sealed": sealed,
        "new_reviews": ref["submitted_rows"],
        "unresolved": ref["unresolved"],
    }
    ready = bool(
        tests_ok
        and review_verified
        and first
        and approval_ok
        and sealed
        and model_state["bounded_verified"] == 4
        and model_state["citywide_verified"] == 4
    )
    blockers = []
    for condition, message in (
        (tests_ok, "software test and format verification"),
        (review_verified, "review packet and workbench verification"),
        (approval_ok, "human class-4 strategy approval"),
        (first, "dated consensus and paired support for a common 50-label budget"),
        (model_state["bounded_verified"] == 4, "four verified bounded first-budget predictions"),
        (model_state["citywide_verified"] == 4, "verified citywide inference"),
        (sealed, "independently reviewed and frozen assessment frame"),
    ):
        if not condition:
            blockers.append(message)
    actual = current_review_state(settings)
    details = {
        "software": software_state,
        "training_labels": review,
        "models": model_state,
        "independent_evaluation": evaluation,
        "phase3": "READY" if ready else "BLOCKED",
        "blocking_requirements": blockers,
        "existing_local_submitted_site_records": actual["local_submitted_site_records"],
    }
    root = artifact_dir(settings, "readiness", [Path(__file__), *paths], details)
    file = root / "phase3_acceptance_checklist.csv"
    file.write_text(
        "requirement,state\n"
        + "".join(
            f"{name},{'PASSED' if result else 'BLOCKED'}\n"
            for name, result in (
                ("scientific_and_software_verification", tests_ok and review_verified),
                ("class4_approval", approval_ok),
                ("paired_approved_four_class_budget_50", first),
                ("genuine_RFs_and_bounded_inference", model_state["bounded_verified"] == 4),
                ("citywide_inference", model_state["citywide_verified"] == 4),
                ("independent_calibration_and_final_freeze", sealed),
            )
        ),
        encoding="utf-8",
    )
    return write_stage(
        settings,
        root,
        "phase2b.readiness",
        paths,
        [file],
        details,
        status="PASSED" if ready else "BLOCKED",
    )
