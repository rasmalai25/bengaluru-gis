"""Phase 2A forensic, discovery, reviewer and approval commands."""

import argparse
import json
import logging
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.recovery.common import BASELINE, BASELINE_SHA


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--root", type=Path, default=Path.cwd())
    sub = root.add_subparsers(dest="action", required=True)
    sub.add_parser("audit", help="audit frozen probabilities and water packing")
    evidence = sub.add_parser(
        "evidence", help="download verified full-area probability and WorldCover diagnostics"
    )
    evidence.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    evidence.add_argument(
        "--resume-from", help="revalidate checksum-verified tiles from a prior evidence manifest"
    )
    discover = sub.add_parser(
        "discover", help="produce an unreviewed, spatially verified evidence inventory"
    )
    discover.add_argument("--audit", required=True)
    discover.add_argument("--evidence", required=True)
    slots = sub.add_parser("assign", help="create blinded training and reference role packets")
    slots.add_argument("--discovery", required=True)
    slots.add_argument("--replacements")
    for name in ("review", "export"):
        p = sub.add_parser(name, help="open one reviewer workspace or export its own records")
        p.add_argument("--assignment", required=True)
        p.add_argument("--workspace", required=True)
        p.add_argument("--reviewer", required=True)
        if name == "review":
            p.add_argument(
                "--smoke",
                action="store_true",
                help="check navigation and imagery without adding a review",
            )
    compare = sub.add_parser(
        "compare", help="reviewer coordinator only: summarize consensus and conflicts"
    )
    for arg in ("discovery", "assignments", "review1", "review2"):
        compare.add_argument(f"--{arg}", required=True)
    compare.add_argument("--adjudication")
    ref = sub.add_parser(
        "reference-handoff", help="validate separate blinded submissions for Phase 2 adjudication"
    )
    for arg in ("assignments", "review1", "review2"):
        ref.add_argument(f"--{arg}", required=True)
    ref.add_argument("--reserves", action="store_true")
    approved = sub.add_parser(
        "prepare-approved", help="promote dual human review only after explicit approval"
    )
    for arg in ("discovery", "consensus", "approval"):
        approved.add_argument(f"--{arg}", required=True)
    config = sub.add_parser(
        "approval-template", help="write a proposed-only local document tied to a discovery"
    )
    config.add_argument("--discovery", required=True)
    return root


def run(settings, args):
    def local(arg):
        return settings.local(getattr(args, arg))

    if args.action == "audit":
        from bengaluru_gis.recovery.audit import forensic

        report, details = forensic(settings)
    elif args.action == "evidence":
        from bengaluru_gis.recovery.evidence import collect

        report, details = collect(
            settings,
            workers=args.workers,
            resume_from=local("resume_from") if args.resume_from else None,
        )
    elif args.action == "discover":
        from bengaluru_gis.recovery.discovery import discover

        report, details = discover(settings, local("evidence"), local("audit"))
    elif args.action == "assign":
        from bengaluru_gis.recovery.records import assignments

        report, details = assignments(
            settings, local("discovery"), local("replacements") if args.replacements else None
        )
    elif args.action == "review":
        from bengaluru_gis.recovery.workbench import launch

        return launch(
            settings, local("assignment"), local("workspace"), args.reviewer, smoke=args.smoke
        )
    elif args.action == "export":
        from bengaluru_gis.recovery.records import Ledger, RolePacket

        role = RolePacket.load(settings, local("assignment"))
        ledger = Ledger(role, local("workspace"), args.reviewer)
        report, details = ledger.export(settings), {"saved_review_rows": len(ledger.latest())}
    elif args.action == "compare":
        from bengaluru_gis.recovery.promotion import compare

        report, details = compare(
            settings,
            local("discovery"),
            local("assignments"),
            local("review1"),
            local("review2"),
            local("adjudication") if args.adjudication else None,
        )
    elif args.action == "reference-handoff":
        from bengaluru_gis.recovery.promotion import _blinded_paths, _equals_identity, submission
        from bengaluru_gis.recovery.records import RolePacket, verify

        track = "reference_reserve" if args.reserves else "reference"
        paths = _blinded_paths(
            settings, verify(settings, local("assignments"), "phase2a.assignments"), track
        )
        row1, who1, csv1 = submission(settings, local("review1"), paths[0], "R1", track)
        row2, who2, csv2 = submission(settings, local("review2"), paths[1], "R2", track)
        if _equals_identity(who1, who2):
            raise ValueError("R1 and R2 must identify different independent humans")
        complete = all(
            len(rows) == len(RolePacket.load(settings, path).keys)
            for rows, path in zip((row1, row2), paths, strict=True)
        )
        return {
            "state": "PENDING_REFERENCE_ADJUDICATION" if complete else "PENDING_REVIEW",
            "review1": str(csv1),
            "review2": str(csv2),
            "submission_rows": [len(row1), len(row2)],
            "next": "Use Phase 2 adjudicate with coordinator records"
            if complete
            else "Collect the outstanding reviewer records",
        }
    elif args.action == "approval-template":
        from bengaluru_gis.provenance import sha256_file, write_json
        from bengaluru_gis.recovery.discovery import STRATEGY
        from bengaluru_gis.recovery.promotion import VERSION
        from bengaluru_gis.recovery.records import verify
        from bengaluru_gis.sampling.inputs import read_json

        discovery = local("discovery")
        verify(settings, discovery, "phase2a.discovery")
        details = {
            "status": "PROPOSED_ONLY",
            "strategy": STRATEGY,
            "amendment_version": VERSION,
            "baseline_sha256": BASELINE_SHA,
            "baseline_config_sha256": read_json(settings.local(BASELINE))["config_sha256"],
            "discovery_sha256": sha256_file(discovery),
            "sampling_policy": "frozen_nested_spacing_and_caps",
            "reviewed_classes": [4],
            "approved_by": "",
            "approved_at": "",
            "decision_reference": "",
        }
        report = settings.local(f"configs/phase2a_{details['discovery_sha256'][:12]}.proposed.json")
        if report.is_file() and read_json(report) != details:
            raise ValueError("Proposed-only template path has changed; preserve existing decisions")
        write_json(report, details)
    else:
        # Check explicit approval before opening or trying to use human evidence.
        from bengaluru_gis.recovery.promotion import approval_record, prepare_approved

        approval_record(settings, local("approval"), local("discovery"))
        report, details = prepare_approved(
            settings, local("discovery"), local("consensus"), local("approval")
        )
    return {"manifest": str(report), **details}


def main():
    args = parser().parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        print(json.dumps(run(load_settings(args.root), args), ensure_ascii=True, indent=2))
    except (ValueError, OSError) as exc:
        logging.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
