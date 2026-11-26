"""Verify real role packets and exercise the Windows workbench without human records."""

from pathlib import Path

import pandas as pd
from scipy.spatial import cKDTree

from .common import Study
from .operations import artifact_dir, write_stage
from .promotion import _audit_new_points, submission
from .records import PUBLIC, REVIEWERS, Ledger, RolePacket, verify
from .workbench import launch


def check(settings, plan):
    doc = verify(settings, plan, "phase2b.review_plan")
    study = Study.load(settings, full_hash=False)
    queue = pd.read_csv(plan.parent / "coordinator_queue_PRIVATE.csv")
    _audit_new_points(study, queue)
    minima = {}
    for (year, code), rows in queue.groupby(["year", "target_class"]):
        xy = rows[["x", "y"]].to_numpy()
        minimum = float(cKDTree(xy).query(xy, k=2)[0][:, 1].min())
        if minimum < settings.values["spatial"]["sample_spacing_m"]:
            raise ValueError("Review queue lost required spacing")
        minima[f"{year}_{code}"] = minimum
    q = queue.rename(columns={"review_id": "site_id"})
    smoke = {}
    for entry in doc["details"]["packet_rows"]:
        slot, track, batch = entry["slot"], entry["track"], entry["batch"]
        file = settings.local(entry["path"])
        packet = RolePacket.load(settings, file)
        if (
            entry["sha256"] != packet.sha256
            or len(packet.keys) != entry["rows"]
            or (track, slot, batch) != tuple(packet.document[k] for k in ("track", "slot", "batch"))
        ):
            raise ValueError("Packet metadata does not match published reviewer assignment")
        if track == "training":
            expected = q[q.batch.eq(batch)][list(PUBLIC)]
        else:
            expected = pd.read_csv(
                study.baseline_dir / f"reference_{slot}_BLINDED.csv", usecols=list(PUBLIC)
            )
        expected = expected.sort_values(["year", "site_id"]).reset_index(drop=True)
        received = (
            pd.DataFrame(packet.document["rows"])[list(PUBLIC)]
            .sort_values(["year", "site_id"])
            .reset_index(drop=True)
        )
        location = ["lon", "lat"]
        pd.testing.assert_frame_equal(
            received.drop(columns=location),
            expected.drop(columns=location),
            check_dtype=False,
            check_exact=True,
        )
        pd.testing.assert_frame_equal(
            received[location],
            expected[location],
            check_dtype=False,
            check_exact=False,
            rtol=0,
            atol=1e-12,
        )
        if (track == "training" and batch == 1) or track == "reference":
            workspace = settings.local(f"tmp/phase2b_verify_{packet.sha256[:12]}")
            who = packet.document.get("assigned_reviewer", f"engineering_{track}_{slot}")
            outcome = launch(settings, file, workspace, who, smoke=True)
            ledger = Ledger(packet, workspace, who)
            exported = ledger.export(settings)
            rows, _, _ = submission(settings, exported, file, slot, track)
            if len(rows) or ledger.latest_drafts():
                raise ValueError("Engineering smoke test cannot create or reuse annotations")
            smoke[f"{track}_{slot}"] = outcome
    if set(smoke) != {
        f"{track}_{role}" for track in ("training", "reference") for role in REVIEWERS
    }:
        raise ValueError("Expected four independent workbench smoke cases")
    details = {
        "state": "VERIFIED_WITH_REAL_DATA",
        "site_years": len(queue),
        "packets": len(doc["details"]["packet_rows"]),
        "minimum_same_class_distance_m": minima,
        "workbench_smoke": smoke,
    }
    dest = artifact_dir(
        settings, "review_qa", [Path(__file__), Path(__file__).with_name("workbench.py"), plan]
    )
    return write_stage(settings, dest, "phase2b.review_qa", [plan], [], details, data_status="real")
