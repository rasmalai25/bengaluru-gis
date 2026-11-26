"""Manage human-only evidence, reference adjudication and approved supplementation."""

from datetime import UTC, date, datetime

import pandas as pd

from ..acquisition.grid import Grid
from ..evaluation.reference import apply_replacements, reviewer_templates, validate_reviews
from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from ..sampling.budgets import common_budget, nested
from ..sampling.inputs import read_json, verify_manifest


def _read_csv(path):
    frame = pd.read_csv(path, keep_default_na=False)
    if "class_code" in frame:
        frame["class_code"] = pd.to_numeric(frame.class_code, errors="coerce")
    return frame


def _reference(settings, prep_path, replacements=None):
    prep = verify_manifest(settings, prep_path)["details"]
    root = settings.local(prep["directory"])
    frame_path = root / "reference_frame_PRIVATE.csv"
    frame = _read_csv(frame_path)
    if replacements:
        frame = apply_replacements(frame, _read_csv(replacements))
    return frame, frame_path, prep


def assign_replacements(settings, prep_path, replacements):
    frame, frame_path, prep = _reference(settings, prep_path, replacements)
    active = frame[frame.review_active & frame.role.eq("reserve")].copy()
    active.loc[:, "role"] = "primary"
    out = settings.local(f"{settings.values['paths']['data']}/reference_labels/{prep['run']}")
    out.mkdir(parents=True, exist_ok=True)
    assignment = reviewer_templates(active, settings.years, Grid.from_settings(settings).pixel_m)
    outputs = []
    if len(assignment):
        for slot, rows in assignment.groupby("slot", sort=True):
            file = out / f"replacement_{slot}_BLINDED.csv"
            rows.drop(columns="slot").to_csv(file, index=False)
            outputs.append(file)
    state = out / "replacement_assignments.json"
    write_json(
        state,
        make_manifest(
            settings,
            stage="phase2.reference_replacements",
            status="PASSED",
            data_status="diagnostic",
            inputs=[prep_path, frame_path, replacements],
            outputs=outputs,
            details={"status": "PENDING_REVIEW", "active_replacements": len(active)},
        ),
    )
    return state


def adjudicate(settings, prep_path, reviewers, decisions, replacements=None):
    frame, frame_path, prep = _reference(settings, prep_path, replacements)
    if not reviewers:
        raise ValueError("Human reviewer files are required")
    labels = pd.concat(
        [_read_csv(file).assign(slot=slot) for slot, file in reviewers], ignore_index=True
    )
    decisions_frame = _read_csv(decisions)
    reviewed = validate_reviews(frame, labels, decisions_frame, settings.years)
    reviewed["review_frozen_at_utc"] = datetime.now(UTC).isoformat()
    index = frame[
        [
            "site_id",
            "pixel_id",
            "block_id",
            "x",
            "y",
            "lon",
            "lat",
            "role",
            "stratum",
            "inclusion_probability",
        ]
    ].copy()
    reviewed = reviewed.merge(index, on="site_id", validate="many_to_one")
    if replacements:
        reviewed = reviewed.merge(
            frame[["site_id", "replacement_for", "replacement_reason"]],
            on="site_id",
            validate="many_to_one",
        )
    inputs = [prep_path, frame_path, decisions, *(file for _, file in reviewers)]
    if replacements:
        inputs.append(replacements)
    signature = fingerprint(
        {p.relative_to(settings.root).as_posix(): sha256_file(p) for p in inputs}
    )[:20]
    out = settings.local(
        f"{settings.values['paths']['data']}/reference_labels/{prep['run']}/{signature}"
    )
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / "frozen_reference.json"
    if report_path.is_file():
        verify_manifest(settings, report_path)
        return report_path
    records = out / "adjudicated_reference.parquet"
    reviewed.to_parquet(records, index=False)
    audit = out / "reference_nonresponse.csv"
    columns = ["site_id", "split", "role"] + (
        ["review_active", "replacement_for", "replacement_reason"] if replacements else []
    )
    frame[columns].to_csv(audit, index=False)
    details = {
        "status": "REVIEWED",
        "rows": len(reviewed),
        "by_split_review_status": reviewed.groupby(["split", "status"])
        .size()
        .rename("rows")
        .reset_index()
        .to_dict("records"),
        "double_review_rows": int((reviewed.reviewer_count == 2).sum()),
        "double_agreement_rows": int(reviewed.reviewers_agree.eq(True).sum()),
        "replacements": int(frame.replacement_for.ne("").sum()) if replacements else 0,
        "reference_only": True,
    }
    write_json(
        report_path,
        make_manifest(
            settings,
            stage="phase2.reference_adjudication",
            status="PASSED",
            data_status="real",
            inputs=inputs,
            outputs=[records, audit],
            details=details,
        ),
    )
    return report_path


def _confirmed_bare(queue, reviewed):
    if reviewed.empty or reviewed.duplicated(["review_id", "slot"]).any():
        raise ValueError("Review evidence must contain unique identified reviewer slots")
    records = queue.set_index("review_id")
    if not set(reviewed.review_id) <= set(records.index):
        raise ValueError("Reviewed location is outside the frozen review queue")
    confirmed = []
    for uid, pair in reviewed.groupby("review_id", sort=True):
        site = records.loc[uid]
        if (
            set(pair.slot) != {"R1", "R2"}
            or len(pair) != 2
            or pair.reviewer_id.astype(str).str.strip().eq("").any()
            or pair.reviewer_id.nunique() != 2
            or not pair.year.eq(site.year).all()
        ):
            raise ValueError(
                "Each reviewed candidate needs two different reviewers for the correct year"
            )
        for row in pair.itertuples():
            if row.decision not in {"interpretable", "uncertain", "unusable"}:
                raise ValueError("Missing reviewer decision")
            if not str(row.interpretation).strip():
                raise ValueError("Reviewer interpretation is required")
            if row.decision == "interpretable":
                first, last = [
                    date.fromisoformat(str(getattr(row, key)))
                    for key in ("capture_date_start", "capture_date_end")
                ]
                if (
                    first > last
                    or first.year != site.year
                    or last.year != site.year
                    or row.class_code not in (1, 2, 3, 4)
                    or not all(
                        str(val).strip()
                        for val in (
                            row.imagery_provider,
                            row.image_reference,
                            row.license_or_terms,
                            row.confidence,
                        )
                    )
                ):
                    raise ValueError("Reviewed training evidence needs dated, licensed imagery")
            elif not str(row.uncertainty_reason).strip() or pd.notna(row.class_code):
                raise ValueError("Unusable or uncertain training review cannot assign a class")
        if pair.decision.eq("interpretable").all() and pair.class_code.eq(4).all():
            observed = pair.surface_subtype.astype(str).str.strip()
            if observed.eq("").any():
                raise ValueError(
                    "Confirmed bare/open records require a documented observed subtype"
                )
            confirmed.append(uid)
    return queue[queue.review_id.isin(confirmed)].copy()


def prepare_supplement(settings, baseline_path, approved_file, reviewer_file):
    baseline = verify_manifest(settings, baseline_path)["details"]
    if baseline.get("approved_amendment"):
        raise ValueError("Supplementation must start from the frozen baseline")
    approval = read_json(approved_file)
    if (
        approval.get("status") != "APPROVED"
        or approval.get("strategy") != "bare_annual_winner_double_review_v1"
        or approval.get("baseline_sha256") != sha256_file(baseline_path)
        or not all(
            str(approval.get(k, "")).strip()
            for k in ("approved_by", "approved_at", "decision_reference")
        )
    ):
        raise ValueError(
            "PENDING HUMAN APPROVAL: an approved amendment bound to this baseline is required"
        )
    source = settings.local(baseline["directory"])
    queue = _read_csv(source / "bare_review_queue.csv")
    reviewed = _read_csv(reviewer_file)
    confirmed = _confirmed_bare(queue, reviewed)
    if confirmed.empty:
        raise ValueError("PENDING HUMAN REVIEW: no independently confirmed class-4 training sites")
    frame = _read_csv(source / "reference_frame_PRIVATE.csv")
    if (
        not confirmed.split.eq("train").all()
        or not confirmed.buffer_pass.all()
        or not confirmed.paired_features.all()
        or set(confirmed.pixel_id) & set(frame.pixel_id)
    ):
        raise ValueError("Reviewed class-4 examples fail training split isolation")
    plans = pd.read_csv(source / "feasibility.csv")
    proxy = pd.read_parquet(source / "nested_samples.parquet")
    cfg = settings.values["experiment"]
    selections, planned = [], []
    by_key = confirmed.set_index(["year", "col", "north"])
    for year in settings.years:
        part = confirmed[confirmed.year.eq(year)]
        pools = {key: group[["col", "north"]].to_numpy() for key, group in part.groupby("block_id")}
        for seed in cfg["seeds"]:
            rows, checks = nested(
                pools, cfg["budgets"], settings.values["spatial"]["sample_spacing_m"] // 10, seed
            )
            for n, check in checks.items():
                planned.append(
                    {
                        "year": year,
                        "label": 4,
                        "seed": seed,
                        "budget": n,
                        "candidate_pixels": len(part),
                        "candidate_blocks": len(pools),
                        **check,
                    }
                )
            for rank, (block, x, y) in enumerate(rows, 1):
                item = by_key.loc[year, x, y]
                selections.append(
                    {
                        "year": year,
                        "seed": seed,
                        "label": 4,
                        "rank": rank,
                        "block_id": block,
                        "col": x,
                        "north": y,
                        "x": item.x,
                        "y": item.y,
                        "pixel_id": item.pixel_id,
                        "split": "train",
                        "label_source": "REVIEWED_TRAIN",
                    }
                )
    budget_table = pd.concat([plans[plans.label.ne(4)], pd.DataFrame(planned)], ignore_index=True)
    combined = pd.concat(
        [proxy, pd.DataFrame(selections, columns=proxy.columns)], ignore_index=True
    )
    if combined.duplicated(["year", "seed", "pixel_id"]).any():
        raise ValueError("Reviewed and proxy coordinate pools overlap")
    budget = common_budget(budget_table, settings.years, cfg["budgets"], cfg["seeds"])
    code = fingerprint([sha256_file(p) for p in [baseline_path, approved_file, reviewer_file]])[:20]
    run = f"supplement_{code}"
    location = settings.local(f"{settings.values['paths']['data']}/interim/phase2/{run}")
    location.mkdir(parents=True, exist_ok=True)
    paths = [
        location / "feasibility.csv",
        location / "nested_samples.parquet",
        location / "development_proxy.parquet",
        location / "reviewed_bare.parquet",
    ]
    budget_table.to_csv(paths[0], index=False)
    combined.to_parquet(paths[1], index=False)
    pd.read_parquet(source / paths[2].name).to_parquet(paths[2], index=False)
    confirmed.to_parquet(paths[3], index=False)
    details = {
        **baseline,
        "run": run,
        "directory": location.relative_to(settings.root).as_posix(),
        "completion": "PREPARED" if budget else "BLOCKED",
        "reasons": [] if budget else ["no_common_four_class_budget_after_review"],
        "mapping_budget": budget,
        "approved_amendment": sha256_file(approved_file),
        "confirmed_bare": confirmed.year.value_counts().to_dict(),
    }
    report = settings.output("provenance", f"phase2_prepare_{run}.json")
    write_json(
        report,
        make_manifest(
            settings,
            stage="phase2.prepare_supplement",
            status="PASSED",
            data_status="real",
            inputs=[baseline_path, approved_file, reviewer_file],
            outputs=paths,
            details=details,
        ),
    )
    return report, details
