"""Coordinate reference-only reviews, controlled reserves and a sealed freeze."""

from pathlib import Path

import numpy as np
import pandas as pd

from ..evaluation.reference import apply_replacements
from ..labels.review_ops import adjudicate
from ..provenance import sha256_file
from .common import BASELINE, Study
from .operations import _packet, artifact_dir, collect, write_stage
from .records import PUBLIC, REVIEWERS, verify

REFERENCE_ADJ = [
    "site_id",
    "year",
    "adjudicator_id",
    "decision",
    "class_code",
    "rationale",
    "capture_date_start",
    "capture_date_end",
    "imagery_provider",
    "image_reference",
    "license_or_terms",
]


def _adjudication(notes, people, conflicts):
    from datetime import date

    if not set(REFERENCE_ADJ) <= set(notes.columns) or notes.duplicated(["site_id", "year"]).any():
        raise ValueError("Invalid reference adjudication table")
    if not set(zip(notes.site_id, notes.year, strict=True)) <= conflicts:
        raise ValueError("Reference adjudication must address an actual documented conflict")
    for row in notes.itertuples():
        if (
            row.adjudicator_id.strip().casefold() in people
            or not row.adjudicator_id.strip()
            or not row.rationale.strip()
            or row.decision not in {"interpretable", "uncertain", "unusable"}
        ):
            raise ValueError("Reference adjudication requires an independent human and rationale")
        if row.decision == "interpretable":
            start, end = (
                date.fromisoformat(getattr(row, name))
                for name in ("capture_date_start", "capture_date_end")
            )
            if (
                start > end
                or start.year != row.year
                or end.year != row.year
                or str(row.class_code) not in {"1", "2", "3", "4"}
                or not all(
                    getattr(row, name).strip()
                    for name in ("imagery_provider", "image_reference", "license_or_terms")
                )
            ):
                raise ValueError(
                    "Interpretable reference adjudication requires same-year dated evidence"
                )
        elif str(row.class_code).strip():
            raise ValueError("Uncertain or unusable reference decisions cannot carry a class")


def reference(
    settings, plan, submissions=(), *, packets=(), replacements=None, decisions=None, freeze=False
):
    doc = verify(settings, plan, "phase2b.review_plan")
    extensions = []
    for path in packets:
        prior = verify(settings, path, "phase2b.reference_workflow")
        if sha256_file(plan) not in {r["sha256"] for r in prior["inputs"]}:
            raise ValueError("Reference followup packet belongs to a different review plan")
        if replacements and sha256_file(replacements) not in {r["sha256"] for r in prior["inputs"]}:
            raise ValueError("Reference followup uses a different reserve decision")
        extensions.extend(prior["details"]["followup_packets"])
    assignments = doc["details"]["packet_rows"] + extensions
    rows, identities = collect(settings, assignments, submissions, "reference")
    study = Study.load(settings, full_hash=False)
    frame = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv")
    active = (
        apply_replacements(frame, pd.read_csv(replacements, keep_default_na=False))
        if replacements
        else frame.assign(review_active=frame.role.eq("primary"))
    )
    expected = active[active.review_active].set_index("site_id")
    primary = frame[frame.role.eq("primary")]
    if primary.split.value_counts().to_dict() != {
        "calibration": 40,
        "final": 120,
    } or not np.allclose(
        primary.inclusion_probability, primary.stratum_draws / primary.stratum_pixels
    ):
        raise ValueError("Frozen reference sampling weights or allocation changed")
    entries = {
        role: {(r.site_id, r.year): r for r in rows[role].itertuples()} for role in REVIEWERS
    }
    allowed = set((r.site_id, y) for r in frame.itertuples() for y in settings.years)
    if not (set(entries["R1"]) | set(entries["R2"])) <= allowed:
        raise ValueError("Unknown site/year in reference submissions")
    files = [
        plan,
        *sorted(submissions),
        *sorted(packets),
        *([replacements] if replacements else []),
        *([decisions] if decisions else []),
    ]
    base = artifact_dir(settings, "reference", [Path(__file__), *files], {"freeze": freeze})
    if (base / "manifest.json").is_file():
        file = base / "manifest.json"
        return file, verify(settings, file, "phase2b.reference_workflow")["details"]
    followup = {slot: [] for slot in REVIEWERS}
    pending = []
    conflicts = set()
    already_assigned = {slot: _assigned_keys(settings, assignments, slot) for slot in REVIEWERS}
    for site, record in expected.iterrows():
        for year in settings.years:
            key = (site, year)
            a, b = entries["R1"].get(key), entries["R2"].get(key)
            requires_second = bool(
                record.double_review
                or (a and a.decision != "interpretable")
                or (b and b.decision != "interpretable")
            )
            if not a or (requires_second and not b):
                state = "PENDING_REVIEW"
                needed = [
                    slot
                    for slot, no_review in [("R1", not a), ("R2", requires_second and not b)]
                    if no_review
                ]
                for slot in needed:
                    packet_keys = already_assigned[slot]
                    if key not in packet_keys:
                        followup[slot].append(
                            {
                                "site_id": site,
                                "year": year,
                                "pixel_side_m": 10,
                                **{f: record[f] for f in ("x", "y", "lon", "lat")},
                            }
                        )
            elif a.decision == "interpretable" and (
                not b or b.decision == "interpretable" and a.class_code == b.class_code
            ):
                state = "REVIEW_COMPLETE"
            else:
                state = "NEEDS_ADJUDICATION"
                conflicts.add(key)
            pending.append(
                {
                    "site_id": site,
                    "year": year,
                    "split": record.split,
                    "state": state,
                    "second_required": requires_second,
                    "first_submitted": bool(a),
                    "second_submitted": bool(b),
                }
            )
    notes = (
        pd.read_csv(decisions, keep_default_na=False, dtype={"class_code": str})
        if decisions
        else pd.DataFrame(columns=REFERENCE_ADJ)
    )
    _adjudication(notes, {name.strip().casefold() for name in identities.values()}, conflicts)
    unresolved = conflicts - set(zip(notes.site_id, notes.year, strict=True))
    status = pd.DataFrame(pending)
    outputs = []
    status_path = base / "reference_progress_PRIVATE.csv"
    status.to_csv(status_path, index=False)
    outputs.append(status_path)
    template = base / "reference_adjudication_TEMPLATE.csv"
    pd.DataFrame(
        [{"site_id": site, "year": year} for site, year in sorted(unresolved)],
        columns=REFERENCE_ADJ,
    ).to_csv(template, index=False)
    outputs.append(template)
    generated = []
    for role, points in followup.items():
        if points:
            bound = identities.get(role) or _assigned_reviewer(settings, assignments, role)
            generated.append(
                _packet(
                    settings,
                    base,
                    study,
                    "reference",
                    role,
                    1,
                    pd.DataFrame(points, columns=PUBLIC),
                    {"reference": {role: bound}},
                )
            )
    outputs.extend(settings.local(meta["path"]) for meta in generated)
    finalized = None
    if freeze:
        if status.state.eq("PENDING_REVIEW").any() or unresolved:
            raise ValueError(
                "PENDING HUMAN REVIEW: complete reference obligations and adjudication before freezing"
            )
        release = []
        for role in REVIEWERS:
            csv = base / f"{role}_validated_PRIVATE.csv"
            rows[role].to_csv(csv, index=False)
            release.append((role, csv))
            outputs.append(csv)
        if decisions is None:
            decisions = base / "adjudications_empty.csv"
            notes.to_csv(decisions, index=False)
            outputs.append(decisions)
        finalized = adjudicate(settings, settings.local(BASELINE), release, decisions, replacements)
        outputs.append(finalized)
    details = {
        "state": "SEALED_REFERENCE" if finalized else "PENDING_REVIEW",
        "primary_sites": {"calibration": 40, "final": 120},
        "ranked_reserves": 320,
        "required_site_years": len(status),
        "submitted_rows": {slot: len(rows[slot]) for slot in REVIEWERS},
        "reviewers": identities,
        "unresolved": len(unresolved),
        "followup_packets": generated,
        "frozen_manifest": finalized.relative_to(settings.root).as_posix() if finalized else None,
        "counts_by_split_state": status.groupby(["split", "state"])
        .size()
        .rename("rows")
        .reset_index()
        .to_dict("records"),
    }
    return write_stage(
        settings,
        base,
        "phase2b.reference_workflow",
        files,
        outputs,
        details,
        data_status="real" if any(len(r) for r in rows.values()) else "diagnostic",
    )


def _assigned_keys(settings, assignments, slot):
    keys = set()
    for meta in assignments:
        if meta["track"] == "reference" and meta["slot"] == slot:
            from .records import RolePacket

            packet = RolePacket.load(settings, settings.local(meta["path"]))
            keys.update(packet.keys)
    return keys


def _assigned_reviewer(settings, assignments, slot):
    from .records import RolePacket

    for meta in assignments:
        if meta["track"] == "reference" and meta["slot"] == slot:
            packet = RolePacket.load(settings, settings.local(meta["path"]))
            key = packet.document.get("assigned_reviewer")
            if key:
                return key
    return None
