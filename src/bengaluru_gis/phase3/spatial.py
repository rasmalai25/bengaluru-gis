"""Independent audit of automated sample geometry and nested draws."""

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from ..recovery.common import Study
from ..sampling.blocks import centres, pixel_id, split_distance
from .common import checked, finish, member, run_dir


def spatial(settings, train, calibration, final):
    reports = [
        checked(settings, path, "design_" + role)
        for role, path in zip(
            ("train", "calibration", "final"), (train, calibration, final), strict=True
        )
    ]
    study = Study.load(settings, full_hash=False)
    cfg = settings.values["spatial"]
    inputs = [train, calibration, final, study.split_file]
    root = run_dir(settings, "spatial", inputs, [Path(__file__)])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(settings, root / "manifest.json", "spatial")[
            "details"
        ]
    selections = {}
    minima = {}
    masks = {}
    info = []
    for role, doc in zip(("train", "calibration", "final"), reports, strict=True):
        points = pd.read_parquet(member(settings, doc, "points.parquet"))
        ranked = pd.read_parquet(member(settings, doc, "selections.parquet"))
        if not points.split.eq(role).all() or points.duplicated(["year", "pixel_id"]).any():
            raise ValueError("Duplicate or misplaced candidate IDs")
        if not np.array_equal(centres(points[["col", "north"]], study.grid), points[["x", "y"]]):
            raise ValueError("A sampling coordinate drifted from its frozen cell center")
        if list(points.pixel_id) != [pixel_id(r.col, r.north) for r in points.itertuples()]:
            raise ValueError("A sampling identity no longer encodes its projection coordinates")
        width = cfg["block_m"] // cfg["pixel_m"]
        if any(
            study.blocks[r.col // width, r.north // width].split != role
            or study.blocks[r.col // width, r.north // width].identifier != r.block_id
            for r in points.itertuples()
        ):
            raise ValueError("A point was assigned outside the frozen block partition")
        minima[role] = min(
            float(cKDTree(group[["x", "y"]]).query(group[["x", "y"]], k=2)[0][:, 1].min())
            for _, group in ranked.groupby(["year", "method", "label", "seed"])
            if len(group) > 1
        )
        if minima[role] < cfg["sample_spacing_m"]:
            raise ValueError("A draw violates 50 m within-class spacing")
        if (
            not ranked.groupby(["year", "method", "label", "seed"])["rank"]
            .apply(lambda s: sorted(s) == list(range(1, len(s) + 1)))
            .all()
        ):
            raise ValueError("An automated draw lacks nested rank containment")
        table = pd.read_csv(member(settings, doc, "feasibility.csv"))
        blocks = []
        cache = {
            k: t.sort_values("rank") for k, t in ranked.groupby(["year", "method", "label", "seed"])
        }
        for row in table.itertuples():
            f = cache.get((row.year, row.method, row.class_code, row.seed), ranked.iloc[:0]).head(
                row.budget
            )
            occupancy = Counter(f.block_id)
            if len(f) != row.selected or max(occupancy.values(), default=0) > row.max_per_block:
                raise ValueError("Recorded feasibility prefix or cap is not reproducible")
            blocks.append(len(occupancy))
        table["selected_blocks"] = blocks
        table["split"] = role
        info.append(table)
        selections[role] = points[["col", "north"]].to_numpy()
        masks[role] = set(points.pixel_id)
    if any(
        masks[first] & masks[second]
        for first, second in (
            ("train", "calibration"),
            ("train", "final"),
            ("calibration", "final"),
        )
    ):
        raise ValueError("Automated evaluation and training point sets overlap")
    distances = split_distance(selections, study.grid)
    if any(v <= 2 * cfg["exclusion_m"] for v in distances.values()):
        raise ValueError("Automatic classes fail the frozen holdout separation")
    output = root / "prefix_verification.csv"
    pd.concat(info).to_csv(output, index=False)
    return finish(
        settings,
        root,
        "spatial",
        inputs,
        [output],
        {
            "all_prefixes_verified": True,
            "rows": sum(len(t) for t in info),
            "minimum_same_class_spacing_m": minima,
            "minimum_between_split_distance_m": distances,
            "pixel_id_overlap": 0,
            "split_boundaries": "frozen",
        },
    )
