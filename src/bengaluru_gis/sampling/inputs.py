"""Checksum and schema gate for the completed Phase 1 study."""

import json
from dataclasses import dataclass
from pathlib import Path

import rasterio

from ..acquisition.graphs import PRODUCT_BANDS
from ..acquisition.grid import Grid, Tile
from ..provenance import sha256_file

DEFAULT_PHASE1 = Path("outputs/provenance/phase1_full_8d5f4ff129b5394f04a7.json")


def read_json(path):
    return json.loads(path.read_text("utf-8"))


def verify_manifest(settings, path):
    report = read_json(path)
    for entry in report["inputs"] + report["outputs"]:
        file = settings.local(entry["path"])
        if file.stat().st_size != entry["bytes"] or sha256_file(file) != entry["sha256"]:
            raise ValueError(f"Artifact checksum mismatch: {entry['path']}")
    return report


@dataclass(frozen=True)
class PhaseOne:
    path: Path
    report: dict
    plan_path: Path
    sources_path: Path
    tiles: dict
    files: dict

    @classmethod
    def load(cls, settings, report_path, *, verify=True):
        report = verify_manifest(settings, report_path) if verify else read_json(report_path)
        if report["status"] != "PASSED" or not report["details"]["validated_full_area"]:
            raise ValueError("Phase 2 requires verified full-area Phase 1 imagery")
        inputs = {Path(row["path"]).name: settings.local(row["path"]) for row in report["inputs"]}
        plan = read_json(inputs["plan.json"])
        tiles = {row["id"]: Tile(row["west"], row["south"], row["size_m"]) for row in plan["tiles"]}
        files = {}
        for row in report["outputs"]:
            file = settings.local(row["path"])
            if file.parent.name != "analysis":
                continue
            year = int(file.parent.parent.name)
            key = year, file.stem
            if key in files:
                raise ValueError(f"Duplicate Phase 1 analysis raster: {key}")
            files[key] = file
        if files.keys() != {(year, tile) for year in settings.years for tile in tiles}:
            raise ValueError("Phase 1 rasters do not exactly match the two-year tile set")
        return cls(report_path, report, inputs["plan.json"], inputs["sources.json"], tiles, files)

    def read(self, year, tile, grid: Grid, names):
        path = self.files[year, tile.id]
        with rasterio.open(path) as src:
            if (
                src.crs.to_string() != grid.crs
                or src.transform != tile.transform(grid)
                or (src.height, src.width) != tile.shape(grid)
                or src.descriptions != PRODUCT_BANDS["analysis"]
                or src.tags().get("year") != str(year)
            ):
                raise ValueError(f"Phase 1 analysis schema mismatch: {path}")
            return dict(
                zip(
                    names, src.read([src.descriptions.index(key) + 1 for key in names]), strict=True
                )
            )
