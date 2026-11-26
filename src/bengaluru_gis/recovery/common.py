"""Read-only access to the frozen preparation, split and verified imagery."""

from dataclasses import dataclass
from pathlib import Path

from ..acquisition.grid import Grid, study_geometry
from ..provenance import fingerprint, sha256_file
from ..sampling.blocks import Block
from ..sampling.inputs import PhaseOne, read_json, verify_manifest

BASELINE = "outputs/provenance/phase2_prepare_92cb8c621d93167e3e34.json"
CONTEXT = "outputs/provenance/phase2_bare_context_92cb8c621d93167e3e34.json"
MATCHED = "outputs/provenance/phase2_matched_92cb8c621d93167e3e34_full.json"
BASELINE_SHA = "8006555e7275554d740b30fa9c42f43d62bf5dc307b126ea23815cf8f0e4e927"
PROTOCOL_SHA = "1cc06ed41c122f74594baec856390f2da251916c20bf320401e423b7eeb6ae5b"


@dataclass(frozen=True)
class Study:
    settings: object
    phase1: PhaseOne
    grid: Grid
    polygon: object
    blocks: dict
    baseline_dir: Path
    split_file: Path

    @classmethod
    def load(cls, settings, *, full_hash=True):
        baseline_file = settings.local(BASELINE)
        protocol = settings.local("docs/EXPERIMENT_PROTOCOL.md")
        if sha256_file(baseline_file) != BASELINE_SHA or sha256_file(protocol) != PROTOCOL_SHA:
            raise ValueError("Phase 2A requires the frozen baseline and protocol digests")
        baseline = verify_manifest(settings, baseline_file)
        for name in ("experiment", "spatial", "quality", "windows", "datasets", "features"):
            if settings.values[name] != baseline["config"][name]:
                raise ValueError(f"Phase 2A cannot change the frozen {name} settings")
        baseline_dir = settings.local(baseline["details"]["directory"])
        path = baseline_dir / "split_blocks.geojson"
        blocks = {}
        for feature in read_json(path)["features"]:
            p = feature["properties"]
            block = Block(
                p["identifier"], p["x"], p["y"], p["quadrant"], p["split"], tuple(p["bounds"])
            )
            blocks[block.x, block.y] = block
        grid = Grid.from_settings(settings)
        phase1 = PhaseOne.load(
            settings, settings.local(baseline["details"]["phase1_manifest"]), verify=full_hash
        )
        return cls(
            settings, phase1, grid, study_geometry(settings, grid), blocks, baseline_dir, path
        )

    @property
    def inputs(self):
        return [
            self.settings.boundary,
            self.settings.local(BASELINE),
            self.phase1.path,
            self.phase1.sources_path,
            self.split_file,
        ]

    def location(self, stage, files=()):
        code = [sha256_file(path) for path in (Path(__file__), *files)]
        identity = fingerprint({"baseline": BASELINE_SHA, "code": code, "stage": stage})[:16]
        directory = self.settings.local(f"data/interim/phase2a/{stage}_{identity}")
        directory.mkdir(parents=True, exist_ok=True)
        return directory
