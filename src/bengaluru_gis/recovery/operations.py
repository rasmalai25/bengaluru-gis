"""Phase 2B review packets, submission reconciliation, and a preservation audit."""

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.budgets import nested
from ..sampling.inputs import read_json, verify_manifest
from .common import BASELINE, MATCHED, Study
from .discovery import FAMILY_MASKS
from .governance import decision_template
from .promotion import compare_rows, submission
from .records import FIELDS, PUBLIC, REVIEWERS, verify

DEFAULT_EVIDENCE = "data/interim/phase2a/evidence_80a21564befe6b3d/manifest.json"
DEFAULT_DISCOVERY = "data/interim/phase2a/discovery_3e35e0124bf09201/manifest.json"
DEFAULT_ASSIGNMENTS = "data/interim/phase2a/assignments_152b2e263cda4030/manifest.json"
DEFAULT_SEAM = "data/interim/phase2a/phase2b_seam_180826038a57a5c2/manifest.json"
FROZEN = (
    (
        "data/boundaries/bbmp_2012.geojson",
        "424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349",
    ),
    (
        "src/bengaluru_gis/defaults.toml",
        "e94d4a32b2803a147e23a92627f215f2f0f2863c37984c70cfe228f8e1e2b8d4",
    ),
    (
        "docs/EXPERIMENT_PROTOCOL.md",
        "1cc06ed41c122f74594baec856390f2da251916c20bf320401e423b7eeb6ae5b",
    ),
    (
        "5_GIS_Project_Ideas_12Nov2026.pdf",
        "a25519e983bdcf4865e8d8296ae9275cf7daa747e29ae431759e4dd68bdad2cd",
    ),
    (
        "GIS_ps_bengaluru_thermal.pdf",
        "6307246e18803302c2f8b86a6bb375d0131eff63d843c0831b6f2cff2d3beb76",
    ),
)
HISTORY = (
    BASELINE,
    MATCHED,
    "outputs/provenance/phase1_smoke_c51479276746d3396470.json",
    "data/interim/phase2a/forensic_92a861a4ef22f9d6/manifest.json",
    DEFAULT_EVIDENCE,
    DEFAULT_DISCOVERY,
    DEFAULT_ASSIGNMENTS,
    "outputs/provenance/phase2a_real_qa_004a098e7db5.json",
)
WAVES = 5
FRONT = {4: 40, 3: 10}
ADJUDICATION = [
    "site_id",
    "year",
    "adjudicator_id",
    "adjudication",
    "adjudication_evidence",
    "rationale",
]
SUBMISSION = ["site_id", "year", *FIELDS]


def artifact_dir(settings, name, files, configuration=None):
    digest = fingerprint(
        {"artifacts": [sha256_file(file) for file in files], "config": configuration}
    )
    dest = settings.local(f"data/interim/phase2b/{name}_{digest[:14]}")
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def current_review_state(settings):
    paths = set()
    for name in ("data", "tmp", "outputs"):
        paths.update(settings.local(name).rglob("review.sqlite"))
    ledgers = []
    for path in sorted(paths):
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
            events = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            distinct = db.execute(
                "SELECT COUNT(*) FROM (SELECT DISTINCT site_id,year FROM events)"
            ).fetchone()[0]
            has_drafts = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='drafts'"
            ).fetchone()
            drafts = (
                db.execute(
                    "SELECT COUNT(*) FROM drafts WHERE submitted_revision IS NULL"
                ).fetchone()[0]
                if has_drafts
                else 0
            )
            ledgers.append(
                {
                    "path": path.relative_to(settings.root).as_posix(),
                    "revisions": events,
                    "distinct_submitted_sites": distinct,
                    "draft_revisions": drafts,
                }
            )
    decisions = []
    for path in sorted(settings.local("configs").rglob("*.json")):
        value = read_json(path)
        if "status" in value:
            decisions.append(
                {"path": path.relative_to(settings.root).as_posix(), "status": value["status"]}
            )
    return {
        "ledgers": ledgers,
        "decisions_in_configs": decisions,
        "local_submitted_site_records": sum(row["distinct_submitted_sites"] for row in ledgers),
    }


def integrity(settings, seam_path):
    study = Study.load(settings)
    frozen = {}
    for name, expected in FROZEN:
        path = settings.local(name)
        digest = sha256_file(path)
        if digest != expected:
            raise ValueError(f"Frozen scientific input changed: {name}")
        frozen[name] = digest
    manifests = {}
    inputs = [settings.local(name) for name in HISTORY]
    for path in inputs:
        report = verify_manifest(settings, path)
        if report["status"] != "PASSED":
            raise ValueError(f"Previously verified input is blocked: {path.name}")
        manifests[report["stage"] + "_" + path.stem] = {
            "outputs": len(report["outputs"]),
            "sha256": sha256_file(path),
        }
    seam = verify(settings, seam_path, "phase2b.seam")
    quarantined = settings.local(
        next(row["path"] for row in seam["outputs"] if Path(row["path"]).name == "quarantine.csv")
    )
    local = pd.read_csv(quarantined)
    eligibility = []
    for (year, tile_id), rows in local.groupby(["year", "tile_id"]):
        tile = study.phase1.tiles[tile_id]
        data = study.phase1.read(
            year, tile, study.grid, ("eligible", "dw_candidate", "dw_exclusion")
        )
        for row in rows.itertuples():
            i, j = row.local_row, row.local_col
            eligibility.append(
                (
                    year,
                    row.pixel_id,
                    int(data["eligible"][i, j]),
                    int(data["dw_candidate"][i, j]),
                    int(data["dw_exclusion"][i, j]),
                )
            )
    found = pd.DataFrame(
        eligibility,
        columns=["year", "pixel_id", "frozen_eligible", "frozen_candidate", "frozen_exclusion"],
    )
    impact = local.merge(found, on=["year", "pixel_id"], validate="one_to_one")
    cfg = settings.values["quality"]
    impact["crosses_probability_only"] = (impact.frozen_probability < cfg["dw_min_probability"]) & (
        impact.native_probability >= cfg["dw_min_probability"]
    )
    impact["crosses_margin_only"] = (impact.frozen_margin < cfg["dw_min_margin"]) & (
        impact.native_margin >= cfg["dw_min_margin"]
    )
    historical_use = {}
    for name in (
        "nested_samples.parquet",
        "development_proxy.parquet",
        "matched_supported.parquet",
    ):
        rows = pd.read_parquet(study.baseline_dir / name, columns=["year", "pixel_id"])
        historical_use[name] = len(
            rows.merge(impact[["year", "pixel_id"]], on=["year", "pixel_id"])
        )
    reference = pd.read_csv(
        study.baseline_dir / "reference_frame_PRIVATE.csv", usecols=["pixel_id"]
    )
    historical_use["independent_reference"] = int(reference.pixel_id.isin(impact.pixel_id).sum())
    local_state = current_review_state(settings)
    root = artifact_dir(settings, "integrity", [Path(__file__), seam_path, *inputs], local_state)
    if (root / "manifest.json").is_file():
        file = root / "manifest.json"
        return file, verify(settings, file, "phase2b.integrity")["details"]
    file = root / "seam_impact.csv"
    impact.to_csv(file, index=False)
    details = {
        "run": root.name,
        "scientific_inputs": frozen,
        "verified_history": manifests,
        "tile_count": len(study.phase1.files),
        "seam_pixels": len(impact),
        "frozen_seam_rows_eligible": int(impact.frozen_eligible.sum()),
        "probability_threshold_crossings": int(impact.crosses_probability_only.sum()),
        "margin_threshold_crossings": int(impact.crosses_margin_only.sum()),
        "historical_uses_of_quarantine": historical_use,
        "winner_changed": int(impact.frozen_winner.ne(impact.native_winner).sum()),
        "threshold_test_scope": "Only tests scores; eligibility rules remain unchanged.",
        "review_state": local_state,
    }
    return write_stage(
        settings,
        root,
        "phase2b.integrity",
        [*inputs, seam_path, *[settings.local(name) for name, _ in FROZEN]],
        [file],
        details,
        data_status="real",
    )


def write_stage(
    settings, root, stage, inputs, outputs, details, *, status="PASSED", data_status="diagnostic"
):
    file = root / "manifest.json"
    if file.exists():
        old = verify_manifest(settings, file)
        if old["stage"] != stage or old["details"] != details or old["status"] != status:
            raise ValueError("Existing Phase 2B manifest differs from the reproduced result")
        return file, old["details"]
    write_json(
        file,
        make_manifest(
            settings,
            stage=stage,
            status=status,
            data_status=data_status,
            inputs=inputs,
            outputs=outputs,
            details=details,
        ),
    )
    return file, details


def prioritize(group):
    """Round-robin geographically, favor new source and spectral categories within a block."""
    blocks = defaultdict(list)
    for row in group.itertuples():
        bits = row.bare_reason_bits if row.target_class == 4 else row.water_reason_bits
        source = tuple(name for name, code in FAMILY_MASKS[row.target_class].items() if bits & code)
        spectral = (
            int(np.digitize(row.NDVI, [0.08, 0.22, 0.40])),
            int(np.digitize(row.bsi, [0, 0.10, 0.20])),
        )
        flags = sum(
            (
                row.bright_impervious_risk,
                row.dry_or_alternating_vegetation,
                row.wet_margin_or_shadow_risk,
            )
        )
        blocks[row.block_id].append((row, source, spectral, flags))
    ordered = sorted(blocks, key=lambda block: (blocks[block][0][0].review_rank, block))
    source_seen, spectral_seen = Counter(), Counter()
    result = []
    while ordered:
        left = []
        for block in ordered:
            records = blocks[block]
            index = min(
                range(len(records)),
                key=lambda i: (
                    source_seen[records[i][1]],
                    spectral_seen[records[i][2]],
                    records[i][0].s2_clear_days < 5,
                    records[i][3],
                    records[i][0].review_rank,
                    records[i][0].review_id,
                ),
            )
            row, source, spectral, _ = records.pop(index)
            source_seen[source] += 1
            spectral_seen[spectral] += 1
            result.append(row.review_id)
            if records:
                left.append(block)
        ordered = left
    return result


def _registry(path):
    if not path:
        return {}
    roles = read_json(path)
    if set(roles) != {"training", "reference"} or any(
        set(v) != set(REVIEWERS) for v in roles.values()
    ):
        raise ValueError("Provide R1 and R2 identities separately for training and reference")
    names = [
        str(roles[track][slot]).strip() for track in ("training", "reference") for slot in REVIEWERS
    ]
    if not all(names) or len(set(name.casefold() for name in names)) != len(names):
        raise ValueError(
            "Use four distinct identities; training reviewers must not access reference labels"
        )
    return {
        track: {slot: str(value).strip() for slot, value in assignments.items()}
        for track, assignments in roles.items()
    }


def plan(settings, discovery_path, seam_path, *, registry=None):
    study = Study.load(settings, full_hash=False)
    discovery = verify(settings, discovery_path, "phase2a.discovery")
    seam = verify(settings, seam_path, "phase2b.seam")
    if seam["details"]["candidate_discovery_sha256"] != sha256_file(discovery_path):
        raise ValueError("Review planning requires the corroborated recovery population")
    queue_path = settings.local(discovery["details"]["directory"]) / "review_queue.csv"
    queue = pd.read_csv(queue_path)
    if queue.duplicated(["year", "pixel_id"]).any():
        raise ValueError("Duplicate candidate coordinates")
    scope_inputs = [Path(__file__), discovery_path, seam_path, *([registry] if registry else [])]
    dest = artifact_dir(settings, "review", scope_inputs)
    manifest_path = dest / "manifest.json"
    if manifest_path.exists():
        return manifest_path, verify(settings, manifest_path, "phase2b.review_plan")["details"]
    roles = _registry(registry)
    if not roles:
        registry_template = dest / "reviewer_roles_TEMPLATE.json"
        write_json(
            registry_template,
            {k: {slot: "" for slot in REVIEWERS} for k in ("training", "reference")},
        )
    order = {}
    for (year, code), group in queue.sort_values("review_rank").groupby(["year", "target_class"]):
        order[year, code] = prioritize(group)
    schedule = {}
    for key, items in order.items():
        take = FRONT[key[1]]
        for rank, site in enumerate(items):
            batch = (
                rank // take + 1 if rank < take * WAVES else WAVES + 1 + (rank - take * WAVES) // 25
            )
            schedule[site] = (batch, rank + 1)
    queue[["batch", "priority"]] = pd.DataFrame(
        [schedule[item] for item in queue.review_id], index=queue.index
    )
    queue["historical_imagery"] = "VERIFY_MANUALLY_AT_SITE"
    queue["assignment_state"] = "PENDING_HUMAN_REVIEW"
    queue["approval_state"] = "PENDING_HUMAN_APPROVAL"
    queue_file = dest / "coordinator_queue_PRIVATE.csv"
    queue.to_csv(queue_file, index=False)
    forecasts = []
    cfg = settings.values["experiment"]
    for through in range(1, WAVES + 1):
        for (year, code), group in queue[queue.batch <= through].groupby(["year", "target_class"]):
            pools = {
                key: values[["col", "north"]].to_numpy()
                for key, values in group.groupby("block_id")
            }
            for seed in cfg["seeds"]:
                _, feasibility = nested(pools, cfg["budgets"], 5, seed)
                for budget, result in feasibility.items():
                    forecasts.append(
                        {
                            "through_batch": through,
                            "year": year,
                            "target_class": code,
                            "seed": seed,
                            "budget": budget,
                            "candidate_sites": len(group),
                            "blocks": len(pools),
                            **result,
                            "state": "HYPOTHETICAL_ALL_SITES_ACCEPTED",
                        }
                    )
    prediction = dest / "batch_capacity_hypothetical.csv"
    pd.DataFrame(forecasts).to_csv(prediction, index=False)
    outputs = [queue_file, prediction, *([registry_template] if not roles else [])]
    packets = []
    for slot in REVIEWERS:
        for identifier, subset in queue.groupby("batch", sort=True):
            blinded = (
                subset.assign(
                    sort_key=subset.review_id.map(lambda key, role=slot: fingerprint([role, key]))
                )
                .sort_values("sort_key")
                .rename(columns={"review_id": "site_id"})
            )
            packets.append(
                _packet(settings, dest, study, "training", slot, int(identifier), blinded, roles)
            )
        ref = study.baseline_dir / f"reference_{slot}_BLINDED.csv"
        packets.append(
            _packet(settings, dest, study, "reference", slot, 0, pd.read_csv(ref), roles)
        )
    outputs.extend(settings.local(p["path"]) for p in packets)
    choices = []
    for scope in ("class4", "water"):
        file = dest / f"{scope}_decision.proposed.json"
        write_json(file, decision_template(settings, discovery_path, scope))
        outputs.append(file)
        choices.append(file.relative_to(settings.root).as_posix())
    info = {
        "run": dest.name,
        "state": "REAL_DATA_UNREVIEWED",
        "train_rows": len(queue),
        "initial_batches": WAVES,
        "registered_reviewer_ids": bool(roles),
        "prioritization": "block round-robin, source signature and BSI/NDVI bins, clear context, ambiguity, prior rank",
        "historical_availability": "PER_SITE_MANUAL_VERIFICATION_PENDING",
        "packet_rows": packets,
        "approval_templates": choices,
    }
    return write_stage(
        settings,
        dest,
        "phase2b.review_plan",
        [
            settings.local(BASELINE),
            discovery_path,
            seam_path,
            queue_path,
            *([registry] if registry else []),
        ],
        outputs,
        info,
        data_status="real",
    )


def _packet(settings, dest, study, track, slot, batch, rows, roles):
    path = dest / track / slot / f"batch_{batch:02d}" / "assignment.json"
    key = roles.get(track, {}).get(slot)
    record = {
        "schema": 1,
        "track": track,
        "slot": slot,
        "state": "PENDING_HUMAN_REVIEW",
        "batch": batch,
        "phase1_manifest": study.phase1.path.relative_to(settings.root).as_posix(),
        "phase1_manifest_sha256": sha256_file(study.phase1.path),
        "rows": rows.loc[:, list(PUBLIC)].to_dict("records"),
    }
    if key:
        record["assigned_reviewer"] = key
    write_json(path, record)
    return {
        "path": path.relative_to(settings.root).as_posix(),
        "sha256": sha256_file(path),
        "batch": batch,
        "slot": slot,
        "track": track,
        "rows": len(rows),
    }


def collect(settings, plans, submissions, track):
    """Collect one verified latest submission per assigned batch and reviewer."""
    assignment = {entry["sha256"]: entry for entry in plans if entry["track"] == track}
    identities, accepted = {}, defaultdict(list)
    seen = set()
    for path in submissions:
        record = verify(settings, path, "phase2a.review_submission")
        info = record["details"]
        packet = assignment.get(info["packet_sha256"])
        if not packet or info["packet_sha256"] in seen:
            raise ValueError("Unknown or repeated reviewer packet; provide its latest export only")
        seen.add(info["packet_sha256"])
        slot = packet["slot"]
        rows, identity, _ = submission(settings, path, settings.local(packet["path"]), slot, track)
        prior = identities.setdefault(slot, identity)
        if prior.casefold() != identity.casefold():
            raise ValueError("Inconsistent reviewer identity across batches")
        accepted[slot].append(rows)
    if len({name.casefold() for name in identities.values()}) != len(identities):
        raise ValueError("Reviewer 1 and reviewer 2 must be different humans")
    result = {}
    for role in REVIEWERS:
        rows = (
            pd.concat(accepted[role], ignore_index=True)
            if accepted[role]
            else pd.DataFrame(columns=SUBMISSION)
        )
        if rows.duplicated(["site_id", "year"]).any():
            raise ValueError(f"Duplicated site-year across {role} packets")
        result[role] = rows
    return result, identities


def reconcile(settings, discovery_path, plan_path, submissions=(), adjudication=None):
    doc = verify(settings, plan_path, "phase2b.review_plan")
    verify(settings, discovery_path, "phase2a.discovery")
    if sha256_file(discovery_path) not in {row["sha256"] for row in doc["inputs"]}:
        raise ValueError("Review plan belongs to another discovery")
    rows, identities = collect(settings, doc["details"]["packet_rows"], submissions, "training")
    queue = pd.read_csv(plan_path.parent / "coordinator_queue_PRIVATE.csv", keep_default_na=False)
    notes = (
        pd.read_csv(adjudication, keep_default_na=False)
        if adjudication
        else pd.DataFrame(columns=ADJUDICATION)
    )
    contrast, consensus = compare_rows(
        queue,
        rows["R1"],
        rows["R2"],
        notes,
        tuple(identities.get(role, f"unassigned_{role}") for role in REVIEWERS),
    )
    files = [
        discovery_path,
        plan_path,
        *sorted(submissions),
        *([adjudication] if adjudication else []),
    ]
    base = artifact_dir(settings, "reconcile", [Path(__file__), *files])
    if (base / "manifest.json").is_file():
        file = base / "manifest.json"
        old = verify_manifest(settings, file)
        if old["stage"] != "phase2a.review_consensus":
            raise ValueError("Existing report has a different reconciliation stage")
        return file, old["details"]
    ordinals = queue[["review_id", "year", "batch", "block_id", "priority"]].rename(
        columns={"review_id": "site_id"}
    )
    contrast = contrast.merge(ordinals, on=["site_id", "year"], validate="one_to_one")
    output = []
    for name, frame in {
        "comparison_PRIVATE.csv": contrast,
        "consensus_unapproved.csv": consensus,
        "review_progress.csv": contrast.groupby(["batch", "year", "target_class", "state"])
        .size()
        .rename("site_years")
        .reset_index(),
        "training_adjudication_TEMPLATE.csv": contrast.loc[
            contrast.state.eq("DISAGREEMENT_OR_UNCERTAINTY"), ADJUDICATION
        ],
    }.items():
        file = base / name
        frame.to_csv(file, index=False)
        output.append(file)
    details = {
        "state": "HUMAN_REVIEWED" if not consensus.empty else "PENDING_HUMAN_REVIEW",
        "reviewers": identities,
        "submissions_by_role": {key: len(table) for key, table in rows.items()},
        "consensus": len(consensus),
        "unapproved_consensus": len(consensus),
        "approved_labels": 0,
        "disjoint_capture_period_flags": int(contrast.evidence_intervals_disjoint.sum()),
        "review_states": contrast.state.value_counts().to_dict(),
    }
    return write_stage(
        settings,
        base,
        "phase2a.review_consensus",
        files,
        output,
        details,
        status="PASSED" if len(consensus) else "BLOCKED",
        data_status="real" if any(len(r) for r in rows.values()) else "diagnostic",
    )
