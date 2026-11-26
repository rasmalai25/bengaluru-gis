"""Audit real Phase 2 sample memberships, coordinates, and provenance independently."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from bengaluru_gis.acquisition.grid import Grid
from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import make_manifest, write_json
from bengaluru_gis.sampling.blocks import centres
from bengaluru_gis.sampling.inputs import verify_manifest
from bengaluru_gis.sampling.matched import FEATURES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", required=True)
    parser.add_argument("--matched", required=True)
    args = parser.parse_args()
    settings = load_settings(Path.cwd())
    prepare_path, matched_path = [settings.local(value) for value in (args.prepare, args.matched)]
    prep = verify_manifest(settings, prepare_path)["details"]
    paired = verify_manifest(settings, matched_path)
    if paired["status"] != "PASSED" or paired["details"]["run"] != prep["run"]:
        raise ValueError("Unverified or inconsistent matched run")
    phase1_path = settings.local(prep["phase1_manifest"])
    verify_manifest(settings, phase1_path)
    directory = settings.local(prep["directory"])
    chosen = pd.read_parquet(directory / "nested_samples.parquet")
    dev = pd.read_parquet(directory / "development_proxy.parquet")
    features = pd.read_parquet(directory / "matched_supported.parquet")
    frame = pd.read_csv(directory / "reference_frame_PRIVATE.csv")
    bare = pd.read_csv(directory / "bare_review_queue.csv")
    feasibility = pd.read_csv(directory / "feasibility.csv")
    keys = [
        "year",
        "pixel_id",
        "label",
        "block_id",
        "x",
        "y",
        "col",
        "north",
        "split",
        "label_source",
    ]
    wanted = (
        pd.concat([chosen[keys], dev[keys]])
        .drop_duplicates()
        .sort_values(keys[:2])
        .reset_index(drop=True)
    )
    actual = features[keys].sort_values(keys[:2]).reset_index(drop=True)
    if not wanted.equals(actual) or features.duplicated(["year", "pixel_id"]).any():
        raise ValueError("Matched rows changed coordinate metadata or membership")
    if (
        tuple(features.columns[-77:]) != FEATURES
        or not np.isfinite(features[list(FEATURES)].to_numpy()).all()
    ):
        raise ValueError("Paired feature schema or finite checks failed")
    if set(actual.pixel_id) & set(frame.pixel_id) or set(bare.pixel_id) & set(frame.pixel_id):
        raise ValueError("Independent review and training inputs share pixels")
    if chosen.duplicated(["year", "seed", "pixel_id"]).any() or not chosen.split.eq("train").all():
        raise ValueError("Training contains duplicated pixels or invalid partitions")

    grid = Grid.from_settings(settings)
    minimum = float("inf")
    for (year, seed, label), group in chosen.groupby(["year", "seed", "label"]):
        ordered = group.sort_values("rank")
        if ordered["rank"].tolist() != list(range(1, len(group) + 1)):
            raise ValueError("Training ranks are not a contiguous nested sequence")
        xy = centres(ordered[["col", "north"]].to_numpy(), grid)
        if not np.array_equal(xy, ordered[["x", "y"]].to_numpy()):
            raise ValueError("Training coordinates are not exact pixel centers")
        if len(xy) > 1:
            distances, _ = cKDTree(xy).query(xy, k=2)
            minimum = min(minimum, float(distances[:, 1].min()))
        reports = feasibility[
            (feasibility.year == year) & (feasibility.seed == seed) & (feasibility.label == label)
        ]
        for item in reports.itertuples():
            prefix = ordered.head(item.budget)
            if item.available and (
                len(prefix) != item.budget
                or prefix.groupby("block_id").size().max() > item.max_per_block
            ):
                raise ValueError("A nested prefix does not meet its stated budget or cap")
    if minimum < settings.values["spatial"]["sample_spacing_m"]:
        raise ValueError("Insufficient spacing within a real class draw")
    references = frame[frame.role.eq("primary")]
    if references.split.value_counts().to_dict() != {"final": 120, "calibration": 40}:
        raise ValueError("Unexpected reference frame revision")
    if not np.allclose(
        references.inclusion_probability, references.stratum_draws / references.stratum_pixels
    ):
        raise ValueError("Incorrect frozen primary inclusion probability")
    details = {
        "status": "PASSED",
        "phase2_completion": prep["completion"],
        "run": prep["run"],
        "minimum_within_class_draw_spacing_m": minimum,
        "verified_matched_rows": len(actual),
        "verified_nominal_feature_columns": len(FEATURES),
        "verified_feasibility_rows": len(feasibility),
        "distinct_reference_sites_in_training": 0,
        "review_state": "PENDING_REVIEW",
        "phase1_artifacts_rehashed": True,
    }
    path = settings.output("provenance", f"phase2_real_qa_{prep['run']}.json")
    write_json(
        path,
        make_manifest(
            settings,
            stage="phase2.real_artifact_qa",
            status="PASSED",
            data_status="real",
            inputs=[prepare_path, matched_path, phase1_path],
            outputs=[],
            details=details,
        ),
    )
    print(details)
    print(path)


if __name__ == "__main__":
    main()
