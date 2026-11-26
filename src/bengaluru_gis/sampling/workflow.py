"""Freeze real spatial splits, sample support and review frames."""

from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import mapping
from shapely.ops import transform

from ..acquisition.grid import Grid, study_geometry
from ..evaluation.reference import draw_reference, reviewer_templates
from ..labels.review import bare_queue, footprint_geojson, review_template
from ..provenance import fingerprint, make_manifest, sha256_file, write_json
from .blocks import SPLITS, allocate, centres, geometries, pixel_id, split_distance
from .budgets import common_budget, nested
from .inputs import PhaseOne, verify_manifest
from .scan import scan


def output_directory(settings, run):
    return settings.local(f"{settings.values['paths']['data']}/interim/phase2/{run}")


def add_coordinates(table, grid):
    table = table.copy()
    table[["x", "y"]] = centres(table[["col", "north"]], grid)
    table["pixel_id"] = [pixel_id(x, y) for x, y in zip(table.col, table.north, strict=True)]
    return table


def _selection(scan_result, reference, settings, grid):
    cfg = settings.values
    budgets = cfg["experiment"]["budgets"]
    seeds = cfg["experiment"]["seeds"]
    spacing = cfg["spatial"]["sample_spacing_m"] // grid.pixel_m
    results, development, feasibility, dev_status = [], [], [], []
    for year in settings.years:
        for label in range(1, 5):
            training = scan_result.pools.get((year, "train", label), {})
            for seed in seeds:
                selected, status = nested(training, budgets, spacing, seed)
                for budget, row in status.items():
                    feasibility.append(
                        {
                            "year": year,
                            "label": label,
                            "seed": seed,
                            "budget": budget,
                            "candidate_pixels": sum(map(len, training.values())),
                            "candidate_blocks": len(training),
                            **row,
                        }
                    )
                results.extend(
                    {
                        "year": year,
                        "seed": seed,
                        "label": label,
                        "rank": rank + 1,
                        "block_id": block,
                        "col": x,
                        "north": y,
                        "split": "train",
                        "label_source": "PROXY",
                    }
                    for rank, (block, x, y) in enumerate(selected)
                )
            dev = scan_result.pools.get((year, "calibration", label), {})
            # Reference primaries and reserves must never enter the proxy diagnostics.
            reserved = reference.loc[reference.split.eq("calibration"), ["col", "north"]].to_numpy()
            excluded = {tuple(point) for point in reserved}
            filtered = {
                block: points[[tuple(p) not in excluded for p in points]]
                for block, points in dev.items()
            }
            seed = cfg["experiment"]["split_seed"]
            sampled, status = nested(filtered, [250], spacing, seed)
            dev_status.append({"year": year, "label": label, **status[250]})
            development.extend(
                {
                    "year": year,
                    "seed": seed,
                    "label": label,
                    "rank": rank + 1,
                    "block_id": block,
                    "col": x,
                    "north": y,
                    "split": "calibration",
                    "label_source": "PROXY",
                }
                for rank, (block, x, y) in enumerate(sampled)
            )
    schema = ["year", "seed", "label", "rank", "block_id", "col", "north", "split", "label_source"]
    return (
        add_coordinates(pd.DataFrame(results, columns=schema), grid),
        add_coordinates(pd.DataFrame(development, columns=schema), grid),
        pd.DataFrame(feasibility),
        dev_status,
    )


def prepare(settings, phase1_path):
    verified = PhaseOne.load(settings, phase1_path)
    grid = Grid.from_settings(settings)
    polygon = study_geometry(settings, grid)
    protocol_path = settings.local("docs/EXPERIMENT_PROTOCOL.md")
    code_dir = Path(__file__).resolve().parents[1]
    code_paths = sorted(
        p
        for folder in ("sampling", "evaluation")
        for p in (code_dir / folder).glob("*.py")
        if p.name not in {"matched.py", "commands.py"}
    )
    code_paths.append(code_dir / "labels/review.py")
    run = fingerprint(
        {
            "phase1": sha256_file(phase1_path),
            "protocol": sha256_file(protocol_path),
            "experiment": settings.values["experiment"],
            "spatial": settings.values["spatial"],
            "code": {p.name: sha256_file(p) for p in code_paths},
        }
    )[:20]
    directory = output_directory(settings, run)
    manifest_path = settings.output("provenance", f"phase2_prepare_{run}.json")
    if manifest_path.is_file():
        return manifest_path, verify_manifest(settings, manifest_path)["details"]

    cfg = settings.values
    spatial, experiment = cfg["spatial"], cfg["experiment"]
    blocks = allocate(polygon, grid, spatial["block_m"], experiment["split_seed"])
    scanned = scan(
        verified,
        grid,
        blocks,
        settings.years,
        block_m=spatial["block_m"],
        exclusion_m=spatial["exclusion_m"],
    )
    reference = draw_reference(scanned.reference, grid, experiment["reference_seed"])
    training, development, feasibility, dev_status = _selection(scanned, reference, settings, grid)
    queue, bare = bare_queue(
        scanned.bare,
        grid,
        settings.years,
        experiment["budgets"],
        spatial["sample_spacing_m"] // grid.pixel_m,
        experiment["split_seed"],
    )
    support = pd.DataFrame(scanned.support)
    primary = reference[reference.role.eq("primary")]
    all_reference_ids = set(reference.pixel_id)
    if set(training.pixel_id) & all_reference_ids or set(development.pixel_id) & all_reference_ids:
        raise ValueError("A reference coordinate appears in proxy samples")
    actual_points = {
        split: np.concatenate(parts)
        for split, parts in {
            "train": [training[["col", "north"]].drop_duplicates().to_numpy()],
            "calibration": [
                primary.loc[primary.split.eq("calibration"), ["col", "north"]].to_numpy(),
                development[["col", "north"]].drop_duplicates().to_numpy(),
            ],
            "final": [primary.loc[primary.split.eq("final"), ["col", "north"]].to_numpy()],
        }.items()
    }
    distance = split_distance(actual_points, grid)
    if any(n <= spatial["exclusion_m"] for n in distance.values()):
        raise ValueError("Sampled split separation failed")

    directory.mkdir(parents=True, exist_ok=True)
    outputs = []

    def table(name, frame, parquet=False):
        path = directory / name
        if parquet:
            frame.to_parquet(path, index=False)
        else:
            frame.to_csv(path, index=False)
        outputs.append(path)

    def document(name, value):
        path = directory / name
        write_json(path, value)
        outputs.append(path)

    to_wgs = Transformer.from_crs(grid.crs, 4326, always_xy=True).transform
    features = [
        {
            "type": "Feature",
            "geometry": mapping(transform(to_wgs, geom)),
            "properties": {**asdict(block), "area_m2": geom.area},
        }
        for block, geom in geometries(blocks, polygon)
    ]
    document("split_blocks.geojson", {"type": "FeatureCollection", "features": features})
    table("block_class_support.csv", support)
    table("feasibility.csv", feasibility)
    table("nested_samples.parquet", training, True)
    table("development_proxy.parquet", development, True)
    table("bare_winners.parquet", scanned.bare, True)
    table("bare_review_queue.csv", queue)
    document("bare_review_footprints.geojson", footprint_geojson(queue, grid))
    table("bare_review_template.csv", review_template(queue))
    table("reference_frame_PRIVATE.csv", reference)
    annotations = reviewer_templates(reference, settings.years, grid.pixel_m)
    for slot, rows in annotations.groupby("slot"):
        table(f"reference_{slot}_BLINDED.csv", rows.drop(columns="slot"))
    table(
        "reference_replacements_TEMPLATE.csv",
        pd.DataFrame(columns=["failed_site_id", "reserve_site_id", "reason"]),
    )
    table(
        "reference_adjudication_TEMPLATE.csv",
        pd.DataFrame(
            columns=["site_id", "year", "adjudicator_id", "decision", "class_code", "rationale"]
        ),
    )

    reference_artifacts = [p for p in outputs if p.name.startswith("reference_")]
    reference_path = directory / "reference_freeze.json"
    reference_summary = {
        "status": "PENDING_REVIEW",
        "reference_seed": experiment["reference_seed"],
        "primary_by_split": primary.split.value_counts().to_dict(),
        "reserve_by_split": reference.loc[reference.role.eq("reserve"), "split"]
        .value_counts()
        .to_dict(),
        "blocks_by_split": primary.groupby("split").block_id.nunique().to_dict(),
        "second_reviewer_final_sites": int(
            (primary.split.eq("final") & primary.double_review).sum()
        ),
    }
    write_json(
        reference_path,
        make_manifest(
            settings,
            stage="phase2.reference_frame",
            status="PASSED",
            data_status="diagnostic",
            inputs=[phase1_path, protocol_path],
            outputs=reference_artifacts,
            details=reference_summary,
        ),
    )
    outputs.append(reference_path)

    common = common_budget(feasibility, settings.years, experiment["budgets"], experiment["seeds"])
    details = {
        "run": run,
        "completion": "BLOCKED" if common is None else "PREPARED",
        "reasons": ["no_common_four_class_budget"] if common is None else [],
        "mapping_budget": common,
        "mapping_seed": experiment["seeds"][0],
        "phase1_manifest": phase1_path.relative_to(settings.root).as_posix(),
        "phase1_sources": verified.sources_path.relative_to(settings.root).as_posix(),
        "directory": directory.relative_to(settings.root).as_posix(),
        "allocation": {
            split: dict(
                Counter(block.quadrant for block in blocks.values() if block.split == split)
            )
            for split in SPLITS
        },
        "pixel_support": {
            split: {key: int(scanned.counts[split, key]) for key in ("inside", "usable")}
            for split in SPLITS
        },
        "minimum_other_split_block_m": scanned.minimum_other_block_m,
        "selected_cross_split_minimum_m": distance,
        "candidate_support": support.groupby(["year", "split", "label"])[
            ["before_buffer", "usable"]
        ]
        .sum()
        .reset_index()
        .to_dict("records"),
        "development": dev_status,
        "bare_open": bare,
        "independent_reference": reference_summary,
        "sample_rows": len(training),
        "unique_training_coordinates_year": int(
            len(training.drop_duplicates(["year", "pixel_id"]))
        ),
    }
    write_json(
        manifest_path,
        make_manifest(
            settings,
            stage="phase2.prepare",
            status="PASSED",
            data_status="real",
            inputs=[settings.boundary, phase1_path, verified.sources_path, protocol_path],
            outputs=outputs,
            details=details,
        ),
    )
    return manifest_path, details
