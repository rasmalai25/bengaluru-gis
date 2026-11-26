"""Compare real reviewer submissions and gate supplementary sampling on approval."""

from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.blocks import block_pixels, centres, pixel_id
from ..sampling.budgets import common_budget, nested
from ..sampling.inputs import read_json, verify_manifest
from .common import BASELINE, BASELINE_SHA, MATCHED, Study
from .discovery import STRATEGY
from .records import FIELDS, RolePacket, sanitize, verify

VERSION = "2.0"


def _member(settings, doc, name, *, inputs=False):
    for entry in doc["inputs" if inputs else "outputs"]:
        if Path(entry["path"]).name == name:
            return settings.local(entry["path"])
    raise ValueError(f"Missing verified {name}")


def approval_record(settings, file, discovery):
    doc = read_json(file)
    config_sha = read_json(settings.local(BASELINE))["config_sha256"]
    exact = {
        "status": "APPROVED",
        "strategy": STRATEGY,
        "amendment_version": VERSION,
        "baseline_sha256": BASELINE_SHA,
        "baseline_config_sha256": config_sha,
        "discovery_sha256": sha256_file(discovery),
        "sampling_policy": "frozen_nested_spacing_and_caps",
    }
    if any(doc.get(key) != val for key, val in exact.items()) or not all(
        str(doc.get(k, "")).strip() for k in ("approved_by", "approved_at", "decision_reference")
    ):
        raise ValueError(
            "PENDING HUMAN APPROVAL: provide explicit approval bound to this baseline and evidence"
        )
    classes = doc.get("reviewed_classes")
    if classes not in ([4], [3, 4]):
        raise ValueError(
            "Approve class 4 and optionally water explicitly, without changing sampling rules"
        )
    date.fromisoformat(doc["approved_at"])
    return doc


def submission(settings, path, assignment, slot, track):
    doc = verify(settings, path, "phase2a.review_submission")
    packet = RolePacket.load(settings, assignment)
    info = doc["details"]
    if (
        info["slot"] != slot
        or info["track"] != track
        or info["packet_sha256"] != packet.sha256
        or _member(settings, doc, "assignment.json", inputs=True) != assignment
        or not info["reviewer_id"].strip()
        or packet.document.get("assigned_reviewer", info["reviewer_id"]) != info["reviewer_id"]
    ):
        raise ValueError("Reviewer subscription has the wrong frozen track, packet or slot")
    file = _member(settings, doc, "reviews.csv")
    rows = pd.read_csv(file, keep_default_na=False, dtype=str)
    rows["year"] = rows.year.astype(int)
    rows["revision"] = rows.revision.astype(int)
    if rows.duplicated(["site_id", "year"]).any() or len(rows) != info["submitted"]:
        raise ValueError("Duplicate or incomplete reviewer export")
    keys = packet.keys
    trail = read_json(_member(settings, doc, "version_history.json"))
    historical = {}
    for revision, row in enumerate(trail, 1):
        identity = (row["site_id"], int(row["year"]))
        if (
            identity not in keys
            or row["slot"] != slot
            or row["track"] != track
            or row["reviewer_id"] != info["reviewer_id"]
            or row["packet_sha256"] != packet.sha256
            or int(row["revision"]) != revision
            or datetime.fromisoformat(row["submitted_at"]).tzinfo is None
        ):
            raise ValueError(
                "Review belongs to a different reviewer/assignment or lacks a revision"
            )
        sanitize(row, keys[identity], track)
        historical[identity] = row
    fields = {
        *FIELDS,
        "site_id",
        "year",
        "slot",
        "track",
        "packet_sha256",
        "revision",
        "submitted_at",
    }
    exported = {(row["site_id"], row["year"]): row for row in rows.to_dict("records")}
    if set(rows.columns) != fields or exported != historical:
        raise ValueError("Released rows do not match latest immutable review revisions")
    return rows, info["reviewer_id"], file


def _blinded_paths(settings, assignment_doc, track):
    keys = assignment_doc["details"]["assignments"]
    return [settings.local(keys[f"{track}_{slot}"]["file"]) for slot in ("R1", "R2")]


def _equals_identity(a, b):
    return str(a).strip().casefold() == str(b).strip().casefold()


def compare_rows(queue, first, second, adjudications, reviewers):
    if _equals_identity(*reviewers):
        raise ValueError("R1 and R2 must identify different independent humans")
    if adjudications.duplicated(["site_id", "year"]).any():
        raise ValueError("Duplicate adjudication")
    r1 = {(r.site_id, int(r.year)): r for r in first.itertuples()}
    r2 = {(r.site_id, int(r.year)): r for r in second.itertuples()}
    decisions = {(r.site_id, int(r.year)): r for r in adjudications.itertuples()}
    comparison = []
    conflicts = set()
    for item in queue.itertuples():
        key = item.review_id, int(item.year)
        a, b = r1.get(key), r2.get(key)
        if a is None or b is None:
            state = "PENDING_HUMAN_REVIEW"
        elif a.decision == b.decision == "interpretable" and a.class_code == b.class_code:
            state = (
                "HUMAN_REVIEWED"
                if int(a.class_code) == item.target_class
                else "EXCLUDED_OTHER_CLASS"
            )
        else:
            state = "DISAGREEMENT_OR_UNCERTAINTY"
            conflicts.add(key)
        row = {
            "site_id": key[0],
            "year": key[1],
            "target_class": item.target_class,
            "state": state,
            "r1_class": a.class_code if a else "",
            "r2_class": b.class_code if b else "",
            "r1_decision": a.decision if a else "",
            "r2_decision": b.decision if b else "",
            "evidence_intervals_disjoint": bool(
                a
                and b
                and all(
                    getattr(item, key, "")
                    for item in (a, b)
                    for key in ("capture_date_start", "capture_date_end")
                )
                and max(a.capture_date_start, b.capture_date_start)
                > min(a.capture_date_end, b.capture_date_end)
            ),
            "adjudicator_id": "",
            "adjudication": "",
            "adjudication_evidence": "",
            "rationale": "",
        }
        if key in decisions:
            dec = decisions[key]
            if (
                key not in conflicts
                or not str(dec.adjudicator_id).strip()
                or any(_equals_identity(dec.adjudicator_id, r) for r in reviewers)
                or dec.adjudication
                not in {"exclude", "unresolved", "request_new_independent_review"}
                or not str(dec.adjudication_evidence).strip()
                or not str(dec.rationale).strip()
            ):
                raise ValueError(
                    "Adjudication requires an independent third reviewer, evidence and a disposition"
                )
            row.update(
                {
                    k: getattr(dec, k)
                    for k in (
                        "adjudicator_id",
                        "adjudication",
                        "adjudication_evidence",
                        "rationale",
                    )
                }
            )
            if dec.adjudication == "exclude":
                row["state"] = "ADJUDICATED_EXCLUDED"
        comparison.append(row)
    if not decisions.keys() <= conflicts:
        raise ValueError("Adjudication targets an unknown or nonconflicting record")
    combined = pd.DataFrame(comparison)
    accepted = queue.merge(
        combined.loc[combined.state.eq("HUMAN_REVIEWED"), ["site_id", "year", "target_class"]],
        left_on=["review_id", "year", "target_class"],
        right_on=["site_id", "year", "target_class"],
        validate="one_to_one",
    )
    accepted["state"] = "HUMAN_REVIEWED"
    accepted["class_code"] = accepted.target_class
    return combined, accepted


def compare(settings, discovery, packets, one, two, adjudication=None):
    study = Study.load(settings, full_hash=False)
    disc = verify(settings, discovery, "phase2a.discovery")
    packet_doc = verify(settings, packets, "phase2a.assignments")
    linked = any(x["sha256"] == sha256_file(discovery) for x in packet_doc["inputs"])
    if not linked:
        raise ValueError("Blinded assignments do not belong to this discovery")
    roles = _blinded_paths(settings, packet_doc, "training")
    a, id1, _ = submission(settings, one, roles[0], "R1", "training")
    b, id2, _ = submission(settings, two, roles[1], "R2", "training")
    if a.empty or b.empty:
        raise ValueError("PENDING HUMAN REVIEW: two separate reviewer submissions are required")
    queue_file = _member(settings, disc, "review_queue.csv")
    queue = pd.read_csv(queue_file, keep_default_na=False)
    fields = [
        "site_id",
        "year",
        "adjudicator_id",
        "adjudication",
        "adjudication_evidence",
        "rationale",
    ]
    notes = (
        pd.read_csv(adjudication, keep_default_na=False)
        if adjudication
        else pd.DataFrame(columns=fields)
    )
    contrasted, consensus = compare_rows(queue, a, b, notes, (id1, id2))
    inputs = [discovery, packets, one, two, *([adjudication] if adjudication else [])]
    root = study.location("review_compare", [Path(__file__), *inputs])
    path = root / "manifest.json"
    if path.is_file():
        return path, verify(settings, path, "phase2a.review_consensus")["details"]
    out = [
        root / file
        for file in (
            "comparison_private.csv",
            "consensus_unapproved.csv",
            "adjudication_TEMPLATE.csv",
            "class_support.csv",
        )
    ]
    contrasted.to_csv(out[0], index=False)
    consensus.to_csv(out[1], index=False)
    contrasted.loc[contrasted.state.eq("DISAGREEMENT_OR_UNCERTAINTY"), fields].to_csv(
        out[2], index=False
    )
    support = (
        consensus.groupby(["year", "class_code"]).size().rename("reviewed_consensus").reset_index()
    )
    support.to_csv(out[3], index=False)
    details = {
        "state": "HUMAN_REVIEWED",
        "approved_labels": 0,
        "unapproved_consensus": len(consensus),
        "review_states": contrasted.state.value_counts().to_dict(),
        "reviewers": [id1, id2],
        "training_only": True,
    }
    write_json(
        path,
        make_manifest(
            settings,
            stage="phase2a.review_consensus",
            status="PASSED",
            data_status="real",
            inputs=inputs,
            outputs=out,
            details=details,
        ),
    )
    return path, details


def _existing_water(study, year):
    grid = study.grid
    spatial = study.settings.values["spatial"]
    pools = defaultdict(list)
    for tile in study.phase1.tiles.values():
        bands = study.phase1.read(year, tile, grid, ("aoi", "eligible", "dw_candidate"))
        for b, iy, ix, pixels, _, keep in block_pixels(
            tile, bands["aoi"] == 1, grid, study.blocks, spatial["block_m"], spatial["exclusion_m"]
        ):
            if b.split != "train":
                continue
            valid = keep & (bands["eligible"][iy, ix] == 1) & (bands["dw_candidate"][iy, ix] == 3)
            if valid.any():
                pools[b.identifier].append(pixels[valid])
    return {key: np.concatenate(items) for key, items in pools.items()}


def _audit_new_points(study, confirmed):
    grid = study.grid
    reference = pd.read_csv(
        study.baseline_dir / "reference_frame_PRIVATE.csv", usecols=["pixel_id"]
    )
    if (
        set(confirmed.pixel_id) & set(reference.pixel_id)
        or confirmed.duplicated(["year", "pixel_id"]).any()
    ):
        raise ValueError("A reviewed candidate overlaps the reference frame or repeats a location")
    spatial = study.settings.values["spatial"]
    for (year, tile_id), parts in confirmed.groupby(["year", "tile_id"], sort=True):
        tile = study.phase1.tiles[tile_id]
        d = study.phase1.read(year, tile, grid, ("aoi", "eligible", "common_features"))
        expected = {(r.col, r.north): r for r in parts.itertuples()}
        for b, iy, ix, pixels, _, keep in block_pixels(
            tile, d["aoi"] == 1, grid, study.blocks, spatial["block_m"], spatial["exclusion_m"]
        ):
            if b.split != "train":
                continue
            valid = keep & (d["common_features"][iy, ix] == 1) & (d["eligible"][iy, ix] != 1)
            for x, y in pixels[valid]:
                found = expected.pop((x, y), None)
                if found and (
                    found.block_id != b.identifier
                    or found.pixel_id != pixel_id(x, y)
                    or not np.allclose(
                        [found.x, found.y], centres([[x, y]], grid)[0], atol=1e-7, rtol=0
                    )
                ):
                    raise ValueError("Reviewed pixel ID, exact center, or block changed")
        if expected:
            raise ValueError("Reviewed point is outside the buffered eligible recovery domain")


def prepare_approved(
    settings, discovery, consensus_path, approval_path, *, phase2b=False, water_path=None
):
    study = Study.load(settings)
    verify(settings, discovery, "phase2a.discovery")
    if phase2b:
        from .governance import scoped_approval

        approved = scoped_approval(settings, discovery, approval_path, water_path)
    else:
        approved = approval_record(settings, approval_path, discovery)
    if phase2b:
        summary = verify_manifest(settings, consensus_path)
        if (
            summary["stage"] == "phase2a.review_consensus"
            and summary["status"] == "BLOCKED"
            and summary["details"]["unapproved_consensus"] == 0
        ):
            raise ValueError("PENDING HUMAN REVIEW: no validated independent training consensus")
    evidence = verify(settings, consensus_path, "phase2a.review_consensus")
    if not any(x["sha256"] == sha256_file(discovery) for x in evidence["inputs"]):
        raise ValueError("Reviews belong to another discovery run")
    confirmed = pd.read_csv(_member(settings, evidence, "consensus_unapproved.csv"))
    confirmed = confirmed[confirmed.class_code.isin(approved["reviewed_classes"])].copy()
    if phase2b:
        scopes = approved["class_scopes"]
        within_scope = [
            row.year in scopes[row.class_code]["years"] for row in confirmed.itertuples()
        ]
        confirmed = confirmed[np.asarray(within_scope, dtype=bool)]
    if not confirmed.class_code.eq(4).any():
        raise ValueError("PENDING HUMAN REVIEW: no verified bare/open consensus")
    if not confirmed.state.eq("HUMAN_REVIEWED").all():
        raise ValueError("Only actual verified consensus may be included")
    _audit_new_points(study, confirmed)
    proxy = pd.read_parquet(study.baseline_dir / "nested_samples.parquet")
    original_checks = pd.read_csv(study.baseline_dir / "feasibility.csv")
    baseline = read_json(settings.local(BASELINE))["details"]
    new_rows, new_checks = [], []
    cfg = settings.values["experiment"]
    recomputed = {4}
    if confirmed.class_code.eq(3).any():
        recomputed.add(3)
    for year in settings.years:
        for label in sorted(recomputed):
            available = confirmed[(confirmed.year == year) & (confirmed.class_code == label)]
            lookup = {(r.col, r.north): r for r in available.itertuples()}
            recovered = {
                b: g[["col", "north"]].to_numpy() for b, g in available.groupby("block_id")
            }
            original = _existing_water(study, year) if label == 3 else {}
            all_pools = {
                b: np.concatenate([x for x in (original.get(b), recovered.get(b)) if x is not None])
                for b in sorted(original.keys() | recovered.keys())
            }
            if label == 3 and not len(available):
                # Preserve original memberships when no supplementary rows exist in this year.
                new_rows.extend(
                    proxy.loc[(proxy.year == year) & (proxy.label == label)].to_dict("records")
                )
                new_checks.extend(
                    original_checks.loc[
                        (original_checks.year == year) & (original_checks.label == label)
                    ].to_dict("records")
                )
                continue
            for seed in cfg["seeds"]:
                picked, status = nested(all_pools, cfg["budgets"], 5, seed)
                for budget, check in status.items():
                    new_checks.append(
                        {
                            "year": year,
                            "label": label,
                            "seed": seed,
                            "budget": budget,
                            "candidate_pixels": sum(map(len, all_pools.values())),
                            "candidate_blocks": len(all_pools),
                            **check,
                        }
                    )
                for rank, (b, x, y) in enumerate(picked, 1):
                    e, n = centres([[x, y]], study.grid)[0]
                    new_rows.append(
                        {
                            "year": year,
                            "label": label,
                            "seed": seed,
                            "rank": rank,
                            "block_id": b,
                            "col": x,
                            "north": y,
                            "x": e,
                            "y": n,
                            "pixel_id": pixel_id(x, y),
                            "split": "train",
                            "label_source": "REVIEWED_TRAIN" if (x, y) in lookup else "PROXY",
                        }
                    )
    nested_samples = pd.concat([proxy[~proxy.label.isin(recomputed)], pd.DataFrame(new_rows)])
    checks = pd.concat(
        [original_checks[~original_checks.label.isin(recomputed)], pd.DataFrame(new_checks)]
    )
    if nested_samples.duplicated(["year", "seed", "pixel_id"]).any():
        raise ValueError("Approved sample contains duplicate year, seed and coordinate")
    budget = common_budget(checks, settings.years, cfg["budgets"], cfg["seeds"])
    ceiling = max(cfg["budgets"])
    if phase2b:
        ceiling = min(
            approved["class_scopes"][code]["budget"] for code in set(confirmed.class_code)
        )
        budget = common_budget(
            checks, settings.years, [b for b in cfg["budgets"] if b <= ceiling], cfg["seeds"]
        )
    inputs = [
        settings.local(BASELINE),
        settings.local(MATCHED),
        discovery,
        consensus_path,
        approval_path,
        *([water_path] if water_path else []),
    ]
    identity = fingerprint([sha256_file(item) for item in inputs])[:20]
    phase = "phase2b" if phase2b else "phase2a"
    run = f"{phase}_approved_{identity}"
    root = settings.local(f"data/interim/{phase}/{run}")
    root.mkdir(parents=True, exist_ok=True)
    report = root / "manifest.json"
    if report.is_file():
        return report, verify(settings, report, f"{phase}.prepare_supplement")["details"]
    paths = [
        root / name
        for name in (
            "feasibility.csv",
            "nested_samples.parquet",
            "development_proxy.parquet",
            "approved_training_evidence.parquet",
        )
    ]
    checks.to_csv(paths[0], index=False)
    nested_samples.to_parquet(paths[1], index=False)
    pd.read_parquet(study.baseline_dir / "development_proxy.parquet").to_parquet(
        paths[2], index=False
    )
    confirmed.assign(state="APPROVED").to_parquet(paths[3], index=False)
    details = {
        **baseline,
        "run": run,
        "state": "APPROVED",
        "completion": "PREPARED" if budget else "BLOCKED",
        "reasons": [] if budget else ["no_common_four_class_budget_after_real_review"],
        "mapping_budget": budget,
        "directory": root.relative_to(settings.root).as_posix(),
        "approved_amendment": sha256_file(approval_path),
        "approval": approved,
        "approved_reviewed_classes": approved["reviewed_classes"],
        "approved_budget_ceiling": ceiling,
        "baseline_matched": MATCHED,
        "review_evidence_sha256": sha256_file(consensus_path),
    }
    write_json(
        report,
        make_manifest(
            settings,
            stage=f"{phase}.prepare_supplement",
            status="PASSED",
            data_status="real",
            inputs=inputs,
            outputs=paths,
            details=details,
        ),
    )
    return report, details
