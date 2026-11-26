"""Authenticated 2024 single-scene Sentinel context for all 28 bare/open holdout points."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from ..acquisition.workflow import _connect
from ..phase4.historical import _context, ranked_scenes
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from .common import demand, file, inputs, record, stage_dir, tables


def analyze(settings):
    docs = inputs(settings)
    fp, final = docs["phase3.design_final"]
    study = Study.load(settings, full_hash=False)
    points = file(settings, final, "points.parquet")
    depends = [fp, points, study.phase1.sources_path]
    root = stage_dir(settings, "imagery", depends, Path(__file__))
    if (root / "manifest.json").exists():
        verify_manifest(settings, root / "manifest.json")
        return root / "manifest.json"
    year = 2024
    targets = pd.read_parquet(points).query("year == @year and label == 4").sort_values("pixel_id")
    demand(len(targets) == 28 and targets.pixel_id.is_unique, "2024 class-4 sealed frame changed")
    sites = targets.assign(
        site_id=targets.pixel_id,
        target_transition=0,
        selected_family="Dynamic World evaluation proxy",
    )
    ee = _connect(settings, 180)
    p = study.grid.projection(ee)
    spec = read_json(study.phase1.sources_path)["details"]["years"][str(year)]
    image, index, qa = ranked_scenes(ee, spec, p)
    pts = ee.FeatureCollection(
        [
            ee.Feature(ee.Geometry.Point([r.x, r.y], proj=study.grid.crs), {"site_id": r.site_id})
            for r in sites.itertuples()
        ]
    )
    data = image.sampleRegions(
        collection=pts, properties=["site_id"], projection=p, geometries=False
    ).getInfo()
    chosen = {
        f["properties"]["site_id"]: int(f["properties"]["ordinal"]) - 1 for f in data["features"]
    }
    pending = []
    files = []
    records = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for site in sites.itertuples():
            if site.site_id not in chosen:
                records.append(
                    {
                        "pixel_id": site.site_id,
                        "acquired": None,
                        "assessment": "No paired cloud-QA scene at this center",
                    }
                )
                continue
            scene = index[chosen[site.site_id]]
            pending.append(
                pool.submit(_context, ee, study, root, site, year, scene, qa[scene["index"]])
            )
        for job in pending:
            raster, row = job.result()
            for col in ("target_transition", "selected_family"):
                row.pop(col)
            row["pixel_id"] = row.pop("site_id")
            row["assessment"] = "Same-year predictor context. Independent class unresolved."
            records.append(row)
            files.append(raster)
    table = pd.DataFrame(records).sort_values("pixel_id")
    if len(files):
        demand(
            pd.to_datetime(table.acquired.dropna()).dt.year.eq(2024).all(),
            "Out-of-year same-year context",
        )
    files += tables(root, sentinel_same_year=table)
    return record(
        settings,
        root,
        "imagery",
        depends,
        files,
        {
            "requested_sites": len(sites),
            "actual_scenes": len(files) - 1,
            "clear_centers": int(table.get("center_clear", pd.Series(dtype=bool)).eq(True).sum()),
            "reference_year": year,
            "authenticated": True,
            "independent_reference_labels": 0,
        },
    )
