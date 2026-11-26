"""Retrieve actual dated Sentinel-2 neighborhoods as unresolved historical context."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.io import MemoryFile

from ..acquisition.grid import Tile
from ..acquisition.workflow import _connect
from ..recovery.common import Study
from ..sampling.inputs import read_json
from .common import CAVEAT, YEARS, finish, linked, run_dir, verify
from .integrity import validate_source

BANDS = ("B4", "B3", "B2", "SCL", "cs_cdf")
CLEAR_SCL = (4, 5, 6, 7)
CLOUD_THRESHOLD = 0.60
FILL = -9999
RADIUS = 10


def evaluate_context(values):
    rgb, scl, cs = values[:3], values[3], values[4]
    observed = (rgb != FILL).all(axis=0) & (scl != FILL) & (cs != FILL)
    clear = observed & np.isin(scl, CLEAR_SCL) & (cs >= CLOUD_THRESHOLD)
    return observed, clear


def ranked_scenes(ee, inventory, projection):
    cloud = {x["index"]: x["id"] for x in inventory["cloud_score"]["assets"]}
    scenes = [item for item in inventory["sentinel2"]["assets"] if item["index"] in cloud]
    images = []
    for i, item in enumerate(scenes):
        original = ee.Image(item["id"])
        score = ee.Image(cloud[item["index"]]).select("cs_cdf")
        scl = original.select("SCL")
        eligible = scl.remap(list(CLEAR_SCL), [1] * len(CLEAR_SCL), 0).eq(1)
        quality = score.add(eligible.multiply(2)).add((i + 1) * 1e-7).rename("selection")
        images.append(ee.Image.constant(i + 1).rename("ordinal").addBands(quality).toFloat())
    if not images:
        raise ValueError("No dated scene with a paired QA asset")
    return (
        ee.ImageCollection.fromImages(images)
        .qualityMosaic("selection")
        .select("ordinal")
        .setDefaultProjection(projection),
        scenes,
        cloud,
    )


def _context(ee, study, root, site, year, scene, cloud_id):
    tile = Tile(int(site.x) - 105, int(site.y) - 105, 210)
    bands = (
        ee.Image(scene["id"]).select(list(BANDS[:4])).addBands(ee.Image(cloud_id).select("cs_cdf"))
    )
    raw = ee.data.computePixels(
        {
            "expression": bands.toFloat().unmask(FILL, False),
            "grid": tile.request_grid(study.grid),
            "fileFormat": "GEO_TIFF",
            "bandIds": list(BANDS),
        }
    )
    with MemoryFile(raw) as mem, mem.open() as src:
        if (
            src.count != len(BANDS)
            or src.transform != tile.transform(study.grid)
            or src.crs.to_epsg() != 32643
        ):
            raise ValueError("Historical context is not at its requested center")
        if any(src.descriptions) and src.descriptions != BANDS:
            raise ValueError("Unexpected historical band order")
        values = src.read()
        prof = src.profile
    observed, clear = evaluate_context(values)
    center = values[:, RADIUS, RADIUS]
    stem = f"{site.site_id}_{year}"
    path = root / f"{stem}.tif"
    temp = root / f"{stem}.partial.tif"
    with rasterio.open(temp, "w", **(prof | {"nodata": FILL, "compress": "deflate"})) as out:
        out.write(values)
        for i, band in enumerate(BANDS, start=1):
            out.set_band_description(i, band)
        out.update_tags(
            scientific_wording=CAVEAT,
            scene_id=scene["id"],
            acquired=scene["date"][:10],
            cloud_asset=cloud_id,
            site_id=site.site_id,
        )
    with rasterio.open(temp) as got:
        if not np.array_equal(got.read(), values):
            raise ValueError("Historical context failed persistence check")
    temp.replace(path)
    return path, {
        "site_id": site.site_id,
        "year": year,
        "target_transition": site.target_transition,
        "selected_family": site.selected_family,
        "x": site.x,
        "y": site.y,
        "acquired": scene["date"][:10],
        "sentinel_asset": scene["id"],
        "cloud_asset": cloud_id,
        "center_scl": int(center[3]),
        "center_cs_cdf": float(center[4]),
        "center_clear": bool(clear[RADIUS, RADIUS]),
        "valid_centers": int(observed.sum()),
        "clear_centers": int(clear.sum()),
        "neighborhood_centers": int(observed.size),
        "clear_fraction_of_observed": float(clear.sum() / observed.sum())
        if observed.any()
        else None,
        "assessment": "unresolved model-predicted transition",
        "file": path.name,
    }


def analyze(settings, integrity_path, robust_path):
    validate_source(settings, integrity_path)
    robust = verify(settings, robust_path, "robustness")
    study = Study.load(settings, full_hash=False)
    points_path = linked(settings, robust, "historical_sites.csv")
    inputs = [integrity_path, robust_path, study.phase1.sources_path, points_path]
    root = run_dir(settings, "historical", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify(settings, root / "manifest.json", "historical")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)
    sites = pd.read_csv(points_path)
    ee = _connect(settings, 180)
    projection = study.grid.projection(ee)
    collection = ee.FeatureCollection(
        [
            ee.Feature(ee.Geometry.Point([r.x, r.y], proj=study.grid.crs), {"site_id": r.site_id})
            for r in sites.itertuples()
        ]
    )
    rows, outputs = [], []
    by_year = read_json(study.phase1.sources_path)["details"]["years"]
    with ThreadPoolExecutor(max_workers=3) as executor:
        for year in YEARS:
            image, scenes, cloud = ranked_scenes(ee, by_year[str(year)], projection)
            data = image.sampleRegions(
                collection=collection,
                properties=["site_id"],
                projection=projection,
                geometries=False,
            ).getInfo()
            chosen = {
                f["properties"]["site_id"]: int(f["properties"]["ordinal"]) - 1
                for f in data["features"]
            }
            pending = []
            for site in sites.itertuples():
                if site.site_id not in chosen:
                    rows.append(
                        {
                            "site_id": site.site_id,
                            "year": year,
                            "target_transition": site.target_transition,
                            "assessment": "no paired valid dated imagery at requested center",
                        }
                    )
                    continue
                scene = scenes[chosen[site.site_id]]
                pending.append(
                    executor.submit(
                        _context, ee, study, root, site, year, scene, cloud[scene["index"]]
                    )
                )
            for future in pending:
                path, row = future.result()
                rows.append(row)
                outputs.append(path)
    table = pd.DataFrame(rows).sort_values(["site_id", "year"])
    path = root / "historical_context.csv"
    table.assign(scientific_wording=CAVEAT).to_csv(path, index=False)
    return finish(
        settings,
        root,
        "historical",
        inputs,
        [path, *outputs],
        {
            "sites": len(sites),
            "requested_site_years": 2 * len(sites),
            "actual_contexts": len(outputs),
            "clear_center_contexts": int(table.center_clear.eq(True).sum())
            if "center_clear" in table
            else 0,
            "scope": "paired actual single-scene pinned Jan–Apr Sentinel-2 RGB, SCL and Cloud Score+",
            "clear_rule": "SCL in 4,5,6,7 and cs_cdf >= 0.60",
            "reference_observations": 0,
        },
    )
