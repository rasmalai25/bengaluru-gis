"""Diagnose evidence, operate human reviews, and audit scientific readiness."""

import argparse
import json
import logging
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.recovery import operations as ops


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--root", type=Path, default=Path.cwd())
    sub = root.add_subparsers(dest="action", required=True)
    remote = sub.add_parser("seam", help="run bounded authenticated eastern-grid diagnostics")
    remote.add_argument("--evidence", default=ops.DEFAULT_EVIDENCE)
    remote.add_argument("--discovery", default=ops.DEFAULT_DISCOVERY)
    integrity = sub.add_parser(
        "integrity", help="rehash frozen scientific inputs and inventory real reviews"
    )
    integrity.add_argument("--seam", default=ops.DEFAULT_SEAM)
    plan = sub.add_parser(
        "plan", help="make blinded role packets, priority waves and decision templates"
    )
    plan.add_argument("--discovery", default=ops.DEFAULT_DISCOVERY)
    plan.add_argument("--seam", default=ops.DEFAULT_SEAM)
    plan.add_argument("--registry")
    qa = sub.add_parser("review-qa", help="validate every packet and smoke-test Windows review")
    qa.add_argument("--plan", required=True)
    for action in ("review", "export"):
        command = sub.add_parser(action, help=f"{action} within one reviewer role workspace")
        for name in ("assignment", "workspace", "reviewer"):
            command.add_argument(f"--{name}", required=True)
        if action == "review":
            command.add_argument("--smoke", action="store_true")
    compare = sub.add_parser("reconcile", help="privately reconcile training submissions")
    compare.add_argument("--discovery", default=ops.DEFAULT_DISCOVERY)
    compare.add_argument("--plan", required=True)
    compare.add_argument("--submission", action="append", default=[])
    compare.add_argument("--adjudication")
    ref = sub.add_parser("reference", help="audit/finalize independent reference reviews")
    ref.add_argument("--plan", required=True)
    ref.add_argument("--submission", action="append", default=[])
    ref.add_argument("--followup-manifest", action="append", default=[])
    ref.add_argument("--replacements")
    ref.add_argument("--adjudication")
    ref.add_argument("--freeze", action="store_true")
    for name in ("validate-approval", "prepare-approved"):
        check = sub.add_parser(name)
        check.add_argument("--discovery", default=ops.DEFAULT_DISCOVERY)
        check.add_argument("--approval", required=True)
        check.add_argument("--water")
        if name == "prepare-approved":
            check.add_argument("--consensus", required=True)
    matrix = sub.add_parser("budgets", help="audit all year/class/seed/budget combinations")
    matrix.add_argument("--prep")
    matrix.add_argument("--matched")
    models = sub.add_parser(
        "models", help="conditionally fit and verify both families for the two dates"
    )
    for name in ("prep", "matched", "budgets"):
        models.add_argument(f"--{name}", required=True)
    models.add_argument("--budget", type=int, default=50)
    models.add_argument("--seed", type=int, default=11)
    models.add_argument("--tile", default="e780000_n1435000_m5000")
    models.add_argument("--full", action="store_true")
    sub.add_parser("software", help="run and hash the complete tests, Ruff lint and format checks")
    gate = sub.add_parser(
        "readiness", help="audit Phase 3 prerequisites without starting evaluation"
    )
    for name in ("integrity", "plan", "consensus", "budgets", "reference"):
        gate.add_argument(f"--{name}", required=True)
    gate.add_argument("--seam", default=ops.DEFAULT_SEAM)
    gate.add_argument("--discovery", default=ops.DEFAULT_DISCOVERY)
    for name in ("software", "review-qa", "approval", "water", "models"):
        gate.add_argument(f"--{name}")
    return root


def run(settings, args):
    def local(name):
        val = getattr(args, name, None)
        return settings.local(val) if val else None

    action = args.action
    if action == "seam":
        from bengaluru_gis.recovery.seam import investigate

        return investigate(settings, local("evidence"), local("discovery"))
    if action == "integrity":
        return ops.integrity(settings, local("seam"))
    if action == "plan":
        return ops.plan(settings, local("discovery"), local("seam"), registry=local("registry"))
    if action == "review-qa":
        from bengaluru_gis.recovery.workflow_qa import check

        return check(settings, local("plan"))
    if action == "review":
        from bengaluru_gis.recovery.workbench import launch

        return None, launch(
            settings, local("assignment"), local("workspace"), args.reviewer, smoke=args.smoke
        )
    if action == "export":
        from bengaluru_gis.recovery.records import Ledger, RolePacket

        packet = RolePacket.load(settings, local("assignment"))
        ledger = Ledger(packet, local("workspace"), args.reviewer)
        return ledger.export(settings), {
            "submitted": len(ledger.latest()),
            "private_drafts": len(ledger.latest_drafts()),
        }
    if action == "reconcile":
        return ops.reconcile(
            settings,
            local("discovery"),
            local("plan"),
            submissions=[settings.local(p) for p in args.submission],
            adjudication=local("adjudication"),
        )
    if action == "reference":
        from bengaluru_gis.recovery.reference_ops import reference

        return reference(
            settings,
            local("plan"),
            [settings.local(p) for p in args.submission],
            packets=[settings.local(p) for p in args.followup_manifest],
            replacements=local("replacements"),
            decisions=local("adjudication"),
            freeze=args.freeze,
        )
    if action in {"validate-approval", "prepare-approved"}:
        from bengaluru_gis.recovery.governance import scoped_approval
        from bengaluru_gis.recovery.promotion import prepare_approved

        decision = scoped_approval(settings, local("discovery"), local("approval"), local("water"))
        if action == "validate-approval":
            return None, decision
        return prepare_approved(
            settings,
            local("discovery"),
            local("consensus"),
            local("approval"),
            phase2b=True,
            water_path=local("water"),
        )
    if action == "budgets":
        from bengaluru_gis.recovery.validation import audit_budgets

        return audit_budgets(settings, prep=local("prep"), matched=local("matched"))
    if action == "models":
        from bengaluru_gis.recovery.validation import execute_models

        return execute_models(
            settings,
            local("prep"),
            local("matched"),
            local("budgets"),
            budget=args.budget,
            seed=args.seed,
            tile=args.tile,
            full=args.full,
        )
    if action == "software":
        from bengaluru_gis.recovery.readiness import software_checks

        return software_checks(settings)
    from bengaluru_gis.recovery.readiness import readiness

    keys = (
        "integrity",
        "seam",
        "discovery",
        "plan",
        "consensus",
        "budgets",
        "reference",
        "software",
        "review_qa",
        "approval",
        "water",
        "models",
    )
    return readiness(settings, **{name: local(name) for name in keys})


def main():
    args = parser().parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        report, details = run(load_settings(args.root), args)
        if args.action == "plan":
            details = {**details, "packet_count": len(details["packet_rows"])}
            details.pop("packet_rows")
        print(json.dumps({"manifest": str(report) if report else None, **details}, indent=2))
    except (ValueError, OSError) as exc:
        logging.error("%s", exc)
        return 1
    if args.action == "software" and any(row["exit"] for row in details["checks"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
