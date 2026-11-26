"""Verify the complete unreviewed queue, frozen lineage and role-packet separation."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import fingerprint, make_manifest, sha256_file, write_json
from bengaluru_gis.recovery.common import BASELINE, MATCHED, Study
from bengaluru_gis.recovery.promotion import _audit_new_points
from bengaluru_gis.recovery.records import RolePacket, verify
from bengaluru_gis.sampling.inputs import verify_manifest


def check(settings, discovery, assignments, *, smoke=False):
    study = Study.load(settings)
    doc = verify(settings, discovery, "phase2a.discovery")
    assigned = verify(settings, assignments, "phase2a.assignments")
    matched = verify_manifest(settings, settings.local(MATCHED))
    products = settings.local(doc["details"]["directory"])
    queue = pd.read_csv(products / "review_queue.csv")
    _audit_new_points(study, queue)
    if not queue.state.eq("REAL_DATA_UNREVIEWED").all() or not queue.pixel_side_m.eq(10).all():
        raise ValueError("Wrong queue state or grid size")
    minima = {}
    spatial = settings.values["spatial"]
    for (year, code), points in queue.groupby(["year", "target_class"]):
        xy = points[["x", "y"]].to_numpy()
        minimum = float(cKDTree(xy).query(xy, k=2)[0][:, 1].min()) if len(xy) > 1 else None
        if minimum is not None and minimum < spatial["sample_spacing_m"]:
            raise ValueError(f"Queue spacing failed for {year} {code}")
        minima[f"{year}_{code}"] = minimum
    matrix = pd.read_csv(products / "expanded_capacity_by_seed.csv")
    cfg = settings.values["experiment"]
    combinations = pd.MultiIndex.from_product(
        [
            ["review_queue_only", "all_queued_hypothetically_approved_plus_baseline"],
            settings.years,
            [3, 4],
            cfg["budgets"],
            cfg["seeds"],
        ],
        names=["scenario", "year", "target_class", "budget", "seed"],
    )
    dimensions = pd.MultiIndex.from_frame(matrix[list(combinations.names)])
    if (
        not dimensions.is_unique
        or set(dimensions) != set(combinations)
        or not matrix.unverified.all()
        or not matrix.available.eq(matrix.selected.eq(matrix.budget)).all()
        or not matrix.max_per_block.eq(matrix.budget // 5).all()
    ):
        raise ValueError("Missing or invalid hypothetical capacity checks")
    training = set(zip(queue.review_id, queue.year, strict=True))
    ref_details = {}
    smoke_results = {}
    for slot in ("R1", "R2"):
        for track in ("training", "reference"):
            key = f"{track}_{slot}"
            packet_path = settings.local(assigned["details"]["assignments"][key]["file"])
            role = RolePacket.load(settings, packet_path)
            if track == "training":
                if set(role.keys) != training:
                    raise ValueError("Training packet changes the queue")
            else:
                source = pd.read_csv(study.baseline_dir / f"reference_{slot}_BLINDED.csv")
                if set(role.keys) != set(zip(source.site_id, source.year, strict=True)):
                    raise ValueError("Reference packet differs from frozen assignment")
                ref_details[key] = len(role.keys)
            if smoke:
                from bengaluru_gis.recovery.workbench import launch

                workspace = settings.local(f"tmp/phase2a_qa_{role.sha256[:12]}")
                smoke_results[key] = launch(
                    settings, packet_path, workspace, f"engineering_smoke_{key}", smoke=True
                )
    reference = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv")
    primary = reference[reference.role.eq("primary")]
    if (
        reference.role.value_counts().to_dict() != {"reserve": 320, "primary": 160}
        or primary.split.value_counts().to_dict() != {"final": 120, "calibration": 40}
        or not np.allclose(
            primary.inclusion_probability, primary.stratum_draws / primary.stratum_pixels
        )
    ):
        raise ValueError("Independent reference frame size or inclusion probabilities changed")
    summary = {
        "state": "REAL_DATA_UNREVIEWED",
        "unique_queue_rows": len(queue),
        "minimum_same_class_distance_m": minima,
        "matched_baseline_rows": matched["details"]["rows"],
        "verified_baseline_batches": matched["details"]["verified_batches"],
        "phase1_verified_tiles": len(study.phase1.files),
        "frozen_reference_frame_rows": len(reference),
        "frozen_reference_packet_rows": ref_details,
        "capacity_rows": len(matrix),
        "hypothetical_budget_passes": int(matrix.available.sum()),
        "workbench_checks": smoke_results,
        "submitted_reviews": 0,
        "approval_state": "PENDING_HUMAN_APPROVAL",
    }
    run = fingerprint([sha256_file(discovery), sha256_file(assignments), smoke])[:12]
    report = settings.output("provenance", f"phase2a_real_qa_{run}.json")
    if report.exists():
        return report, verify(settings, report, "phase2a.real_qa")["details"]
    write_json(
        report,
        make_manifest(
            settings,
            stage="phase2a.real_qa",
            status="PASSED",
            data_status="real",
            inputs=[discovery, assignments, settings.local(BASELINE), settings.local(MATCHED)],
            outputs=[],
            details=summary,
        ),
    )
    return report, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discovery", required=True)
    parser.add_argument("--assignments", required=True)
    parser.add_argument("--workbench-smoke", action="store_true")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    settings = load_settings(args.root)
    report, result = check(
        settings,
        settings.local(args.discovery),
        settings.local(args.assignments),
        smoke=args.workbench_smoke,
    )
    print(json.dumps({"manifest": str(report), **result}, indent=2))


if __name__ == "__main__":
    main()
