"""Role-scoped assignments, append-only local review history, and strict evidence schemas."""

import csv
import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime
from hashlib import sha256
from pathlib import Path

import pandas as pd

from ..evaluation.reference import ANNOTATION_FIELDS
from ..provenance import make_manifest, sha256_file, write_json
from ..sampling.inputs import read_json, verify_manifest
from .common import BASELINE, Study

PUBLIC = ("site_id", "year", "x", "y", "lon", "lat", "pixel_side_m")
FIELDS = (*ANNOTATION_FIELDS, "surface_subtype", "mixed", "ambiguity")
REVIEWERS = ("R1", "R2")
LABELS = {1: "Built-up", 2: "Vegetation", 3: "Water", 4: "Bare/open land"}
SUBTYPES = (
    "exposed soil",
    "cleared plot",
    "bare rock",
    "exposed construction surface",
    "other bare surface",
)


def verify(settings, path, stage):
    doc = verify_manifest(settings, path)
    if doc["status"] != "PASSED" or doc["stage"] != stage:
        raise ValueError(f"Expected a verified {stage} manifest")
    return doc


def assignments(settings, discovery, replacement_manifest=None):
    study = Study.load(settings, full_hash=False)
    report = verify(settings, discovery, "phase2a.discovery")
    available = settings.local(report["details"]["directory"]) / "review_queue.csv"
    input_paths = [settings.local(BASELINE), discovery, available]
    replacement_files = {}
    if replacement_manifest:
        replacement = verify(settings, replacement_manifest, "phase2.reference_replacements")
        if not any(
            item["sha256"] == sha256_file(settings.local(BASELINE))
            for item in replacement["inputs"]
        ):
            raise ValueError("Reserves do not belong to the frozen baseline")
        for item in replacement["outputs"]:
            path = settings.local(item["path"])
            for slot in REVIEWERS:
                if path.name == f"replacement_{slot}_BLINDED.csv":
                    replacement_files[slot] = path
        input_paths.append(replacement_manifest)
    base = study.location(
        "assignments",
        [Path(__file__), discovery, *([replacement_manifest] if replacement_manifest else [])],
    )
    manifest = base / "manifest.json"
    if manifest.is_file():
        return manifest, verify(settings, manifest, "phase2a.assignments")["details"]
    queue = pd.read_csv(available, usecols=["review_id", "review_rank", *PUBLIC[1:]]).rename(
        columns={"review_id": "site_id"}
    )
    outputs, by_track = [], {}
    for slot in REVIEWERS:
        ref = study.baseline_dir / f"reference_{slot}_BLINDED.csv"
        input_paths.append(ref)
        # Keep priority cohorts without exposing the original class/year order.
        ranked = queue.assign(
            cohort=(queue.review_rank - 1) // 100,
            blind_order=queue.site_id.map(
                lambda key, role=slot: sha256(f"{role}:{key}".encode()).hexdigest()
            ),
        ).sort_values(["cohort", "blind_order"])
        frames = {"training": ranked, "reference": pd.read_csv(ref, usecols=list(PUBLIC))}
        if slot in replacement_files:
            frames["reference_reserve"] = pd.read_csv(replacement_files[slot], usecols=list(PUBLIC))
        for track, rows in frames.items():
            if len(rows) == 0 or rows.duplicated(["site_id", "year"]).any():
                raise ValueError(f"Invalid {track} assignment")
            workspace = base / track / slot
            workspace.mkdir(parents=True, exist_ok=True)
            packet = workspace / "assignment.json"
            # Only blinded coordinates. Each reviewer receives their own packet.
            blob = {
                "schema": 1,
                "track": track,
                "slot": slot,
                "state": "PENDING_HUMAN_REVIEW",
                "phase1_manifest": study.phase1.path.relative_to(settings.root).as_posix(),
                "phase1_manifest_sha256": sha256_file(study.phase1.path),
                "rows": rows.loc[:, list(PUBLIC)].to_dict("records"),
            }
            write_json(packet, blob)
            outputs.append(packet)
            by_track[f"{track}_{slot}"] = {
                "rows": len(rows),
                "file": packet.relative_to(settings.root).as_posix(),
            }
    details = {"state": "PENDING_HUMAN_REVIEW", "assignments": by_track, "review_count": 0}
    write_json(
        manifest,
        make_manifest(
            settings,
            stage="phase2a.assignments",
            status="PASSED",
            data_status="diagnostic",
            inputs=input_paths,
            outputs=outputs,
            details=details,
        ),
    )
    return manifest, details


def sanitize(record, site, track):
    """Only explicit dated human interpretations can carry a class."""
    allowed = {key: str(record.get(key) or "").strip() for key in FIELDS}
    decision = allowed["decision"]
    if decision not in {"interpretable", "uncertain", "unusable"}:
        raise ValueError("Choose interpretable, uncertain, or unusable")
    if not allowed["interpretation"]:
        raise ValueError("Add a brief interpretation")
    for flag in ("mixed", "ambiguity"):
        if allowed[flag] not in {"yes", "no"}:
            raise ValueError(f"Set the {flag} flag")
    start, end = allowed["capture_date_start"], allowed["capture_date_end"]
    if start or end or decision == "interpretable":
        try:
            a, b = date.fromisoformat(start), date.fromisoformat(end)
        except ValueError as exc:
            raise ValueError("Use both actual imagery dates in YYYY-MM-DD form") from exc
        if (a.isoformat(), b.isoformat()) != (start, end):
            raise ValueError("Use both actual imagery dates in YYYY-MM-DD form")
        if a > b or a.year != site["year"] or b.year != site["year"]:
            raise ValueError("Evidence bounds must be ordered and within the assignment year")
    if decision == "interpretable":
        if not all(allowed[k] for k in ("imagery_provider", "image_reference", "license_or_terms")):
            raise ValueError("Record imagery provider, reference and terms")
        if allowed["confidence"] not in {"low", "medium", "high"} or allowed["class_code"] not in {
            "1",
            "2",
            "3",
            "4",
        }:
            raise ValueError("Choose one class and a confidence level")
        if "yes" in (allowed["mixed"], allowed["ambiguity"]):
            raise ValueError("An unresolved mixed or ambiguous pixel must be marked uncertain")
        if (
            track == "training"
            and allowed["class_code"] == "4"
            and allowed["surface_subtype"] not in SUBTYPES
        ):
            raise ValueError("Choose the observed bare/open subtype")
    elif allowed["class_code"] or not allowed["uncertainty_reason"]:
        raise ValueError("Uncertain/unusable entries require a reason and an empty class")
    resolution = allowed["resolution_m"]
    if resolution:
        try:
            valid_resolution = 0 < float(resolution) < 100
        except ValueError:
            valid_resolution = False
        if not valid_resolution:
            raise ValueError("Enter positive imagery resolution in meters, or leave unknown")
    if allowed["class_code"] != "4":
        allowed["surface_subtype"] = ""
    return allowed


@dataclass(frozen=True)
class RolePacket:
    path: Path
    document: dict
    sha256: str

    @classmethod
    def load(cls, settings, path):
        doc = read_json(path)
        if (
            doc.get("schema") != 1
            or doc.get("slot") not in REVIEWERS
            or doc.get("track") not in {"training", "reference", "reference_reserve"}
        ):
            raise ValueError("Unknown role packet")
        if sha256_file(settings.local(doc["phase1_manifest"])) != doc["phase1_manifest_sha256"]:
            raise ValueError("The imagery manifest does not match the blinded assignment")
        keys = []
        for row in doc["rows"]:
            if (
                set(row) != set(PUBLIC)
                or row["year"] not in settings.years
                or row["pixel_side_m"] != 10
            ):
                raise ValueError("Non-blinded or misaligned assignment record")
            keys.append((row["site_id"], row["year"]))
        if not keys or len(keys) != len(set(keys)):
            raise ValueError("Missing or duplicate assignment keys")
        return cls(path, doc, sha256_file(path))

    @property
    def keys(self):
        return {(r["site_id"], r["year"]): r for r in self.document["rows"]}


class Ledger:
    """A workspace belongs to one reviewer ID, packet and slot; submissions append revisions."""

    def __init__(self, packet, workspace, reviewer):
        reviewer = str(reviewer).strip()
        if not reviewer:
            raise ValueError("Enter your separate assigned reviewer ID")
        assigned = packet.document.get("assigned_reviewer")
        if assigned is not None and assigned != reviewer:
            raise ValueError("Use the identity assigned by your review coordinator")
        self.packet, self.workspace, self.reviewer = packet, workspace, reviewer
        self.sites = packet.keys
        workspace.mkdir(parents=True, exist_ok=True)
        self.path = workspace / "review.sqlite"
        self.identity = {
            "packet_sha256": packet.sha256,
            "track": packet.document["track"],
            "slot": packet.document["slot"],
            "reviewer_id": reviewer,
        }
        with self.connection() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS binding (id INTEGER PRIMARY KEY CHECK(id=1), identity TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS events (revision INTEGER PRIMARY KEY AUTOINCREMENT, site_id TEXT NOT NULL, year INTEGER NOT NULL, submitted_at TEXT NOT NULL, content TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'Use a new review revision'); END"
            )
            db.execute(
                "CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'Submitted history is append only'); END"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS drafts (revision INTEGER PRIMARY KEY AUTOINCREMENT, "
                "site_id TEXT NOT NULL, year INTEGER NOT NULL, saved_at TEXT NOT NULL, "
                "content TEXT NOT NULL, submitted_revision INTEGER)"
            )
            db.execute(
                "CREATE TRIGGER IF NOT EXISTS draft_update BEFORE UPDATE ON drafts "
                "BEGIN SELECT RAISE(ABORT,'Save a new draft revision'); END"
            )
            db.execute(
                "CREATE TRIGGER IF NOT EXISTS draft_delete BEFORE DELETE ON drafts "
                "BEGIN SELECT RAISE(ABORT,'Draft history is append only'); END"
            )
            db.execute(
                "INSERT OR IGNORE INTO binding VALUES(1,?)",
                (json.dumps(self.identity, sort_keys=True),),
            )
            match = json.loads(db.execute("SELECT identity FROM binding WHERE id=1").fetchone()[0])
            if match != self.identity:
                raise ValueError("Choose a separate workspace for this reviewer, role and packet")

    def connection(self):
        from contextlib import closing, contextmanager

        @contextmanager
        def transaction():
            with closing(sqlite3.connect(self.path)) as db, db:
                yield db

        return transaction()

    def submit(self, site_id, year, record):
        if (site_id, year) not in self.sites:
            raise ValueError("Site or year is not assigned to this reviewer")
        clean = sanitize(record, self.sites[site_id, year], self.identity["track"])
        clean["reviewer_id"] = self.reviewer
        timestamp = datetime.now(UTC).isoformat()
        with self.connection() as db:
            revision = db.execute(
                "INSERT INTO events(site_id,year,submitted_at,content) VALUES(?,?,?,?)",
                (site_id, year, timestamp, json.dumps(clean, sort_keys=True)),
            ).lastrowid
            db.execute(
                "INSERT INTO drafts(site_id,year,saved_at,content,submitted_revision) VALUES(?,?,?,?,?)",
                (site_id, year, timestamp, "{}", revision),
            )

    def save_draft(self, site_id, year, record):
        if (site_id, year) not in self.sites:
            raise ValueError("Site or year is not assigned to this reviewer")
        values = {key: str(record.get(key) or "").strip() for key in FIELDS}
        with self.connection() as db:
            db.execute(
                "INSERT INTO drafts(site_id,year,saved_at,content) VALUES(?,?,?,?)",
                (site_id, year, datetime.now(UTC).isoformat(), json.dumps(values, sort_keys=True)),
            )

    def draft_history(self):
        with self.connection() as db:
            return [
                {
                    "site_id": site,
                    "year": year,
                    "draft_revision": rev,
                    "saved_at": at,
                    "submitted_revision": final,
                    "content": json.loads(content),
                }
                for rev, site, year, at, content, final in db.execute(
                    "SELECT revision,site_id,year,saved_at,content,submitted_revision "
                    "FROM drafts ORDER BY revision"
                )
            ]

    def latest_drafts(self):
        revisions = {(row["site_id"], row["year"]): row for row in self.draft_history()}
        return {key: row for key, row in revisions.items() if row["submitted_revision"] is None}

    def history(self):
        with self.connection() as db:
            return [
                {
                    **json.loads(content),
                    "site_id": site,
                    "year": year,
                    "revision": revision,
                    "submitted_at": ts,
                    "slot": self.identity["slot"],
                    "track": self.identity["track"],
                    "packet_sha256": self.packet.sha256,
                }
                for revision, site, year, ts, content in db.execute(
                    "SELECT revision,site_id,year,submitted_at,content FROM events ORDER BY revision"
                )
            ]

    def latest(self):
        return {(row["site_id"], row["year"]): row for row in self.history()}

    def export(self, settings):
        history = self.history()
        current = {(row["site_id"], row["year"]): row for row in history}
        number = history[-1]["revision"] if history else 0
        root = self.workspace / "submissions" / f"v{number:06d}"
        if (root / "manifest.json").is_file():
            verify(settings, root / "manifest.json", "phase2a.review_submission")
            return root / "manifest.json"
        root.mkdir(parents=True, exist_ok=True)
        file = root / "reviews.csv"
        fields = [
            "site_id",
            "year",
            "slot",
            "track",
            "packet_sha256",
            "revision",
            "submitted_at",
            *FIELDS,
        ]
        with file.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(current.values())
        trail = root / "version_history.json"
        write_json(trail, history)
        doc = make_manifest(
            settings,
            stage="phase2a.review_submission",
            status="PASSED",
            data_status="real" if history else "diagnostic",
            inputs=[self.packet.path],
            outputs=[file, trail],
            details={
                **self.identity,
                "state": "HUMAN_REVIEWED" if history else "PENDING_HUMAN_REVIEW",
                "assigned": len(self.sites),
                "submitted": len(current),
            },
        )
        write_json(root / "manifest.json", doc)
        return root / "manifest.json"
