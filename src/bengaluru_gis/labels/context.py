"""Genuine RGB context and daily Dynamic World diagnostics for unreviewed candidates."""

from collections import defaultdict

import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.io import MemoryFile
from rasterio.shutil import copy as raster_copy
from rasterio.transform import rowcol
from rasterio.windows import Window

from ..acquisition.assets import group_dates
from ..acquisition.grid import Grid
from ..acquisition.workflow import _connect
from ..provenance import make_manifest, write_json
from ..sampling.inputs import PhaseOne, read_json, verify_manifest
from .dynamic_world import GROUPS, _scores

ATTRIBUTION = "Contains modified Copernicus Sentinel data (2019, 2024); seasonal median context."


def _png(path, image):
    height, width, _ = image.shape
    with rasterio.Env(GDAL_PAM_ENABLED="NO"), MemoryFile() as memory:
        with memory.open(
            driver="GTiff",
            width=width,
            height=height,
            count=3,
            dtype="uint8",
            photometric="RGB",
            transform=Affine(1, 0, 1, 0, -1, 1),
        ) as dataset:
            dataset.write(np.moveaxis(image, -1, 0))
        with memory.open() as dataset:
            raster_copy(dataset, path, driver="PNG", strict=True)


def _chips(phase1, queue, directory):
    outputs, table = [], []
    for year, part in queue.groupby("year", sort=True):
        selected = part.drop_duplicates("block_id").sort_values("review_rank")
        chips = []
        for row in selected.itertuples():
            with rasterio.open(phase1.files[year, row.tile_id]) as raster:
                i, j = rowcol(raster.transform, row.x, row.y)
                if min(i, j, raster.height - 1 - i, raster.width - 1 - j) < 7:
                    continue
                indexes = [raster.descriptions.index(band) + 1 for band in ("B4", "B3", "B2")]
                data = raster.read(indexes, window=Window(j - 7, i - 7, 15, 15)).transpose(1, 2, 0)
            displayed = (np.sqrt(np.clip(data / 0.35, 0, 1)) * 255).astype("uint8")
            displayed[(data == -9999).any(axis=2)] = [24, 30, 35]
            displayed = np.repeat(np.repeat(displayed, 6, axis=0), 6, axis=1)
            displayed[41:49, 41] = displayed[41:49, 48] = [255, 210, 0]
            displayed[41, 41:49] = displayed[48, 41:49] = [255, 210, 0]
            chips.append(displayed)
            table.append(
                {
                    "year": year,
                    "panel": len(chips),
                    "review_id": row.review_id,
                    "rank": row.review_rank,
                    "license_attribution": ATTRIBUTION,
                }
            )
            if len(chips) == 24:
                break
        layout = np.full((4 * 94, 6 * 94, 3), 247, dtype="uint8")
        for index, chip in enumerate(chips):
            y, x = divmod(index, 6)
            layout[y * 94 : y * 94 + 90, x * 94 : x * 94 + 90] = chip
        path = directory / f"sentinel_bare_context_{year}.png"
        _png(path, layout)
        outputs.append(path)
    path = directory / "sentinel_bare_context_index.csv"
    pd.DataFrame(table).to_csv(path, index=False)
    return [*outputs, path]


def _temporal(settings, phase1, queue):
    ee = _connect(settings, 240)
    grid = Grid.from_settings(settings)
    projection = grid.projection(ee)
    source = read_json(phase1.sources_path)["details"]["years"]
    data, results = [], {}
    for year, annual in queue.groupby("year", sort=True):
        chosen = (
            annual.sort_values("review_rank")
            .drop_duplicates("block_id")
            .groupby("quadrant", sort=True)
            .head(3)
        )
        coords = ee.FeatureCollection(
            [
                ee.Feature(
                    ee.Geometry.Point([row.x, row.y], proj=grid.crs), {"review_id": row.review_id}
                )
                for row in chosen.itertuples()
            ]
        )
        parts = []
        dates = group_dates(source[str(year)]["dynamic_world"]["assets"])
        for index, (_, assets) in enumerate(dates):
            mosaic = (
                ee.ImageCollection.fromImages(
                    [_scores(ee, row["id"], projection) for row in assets]
                )
                .mosaic()
                .setDefaultProjection(projection)
            )
            parts.append(
                mosaic.rename([f"d{index}_{name}" for name in GROUPS]).unmask(-9999, False)
            )
        # One sampleRegions aggregation avoids the concurrent aggregation quota
        # from evaluating an independently sampled collection for every date.
        response = (
            parts[0]
            .addBands(parts[1:])
            .sampleRegions(
                collection=coords, projection=projection, properties=["review_id"], geometries=False
            )
            .getInfo()["features"]
        )
        observations = []
        for item in response:
            properties = item["properties"]
            for index, (day, _) in enumerate(dates):
                scores = {name: properties[f"d{index}_{name}"] for name in GROUPS}
                if all(score != -9999 for score in scores.values()):
                    observations.append(
                        {"review_id": properties["review_id"], "date": day, **scores}
                    )
        rows = pd.DataFrame(observations)
        if (
            set(rows.review_id) != set(chosen.review_id)
            or rows.duplicated(["date", "review_id"]).any()
        ):
            raise ValueError("Dynamic World daily probe identity mismatch")
        rows["year"] = int(year)
        rows["quarter"] = (rows.date.str[5:7].astype(int) - 1) // 3 + 1
        rows["daily_winner"] = rows[list(GROUPS)].to_numpy().argmax(axis=1) + 1
        rows["daily_bare_margin"] = rows.bare - rows[[g for g in GROUPS if g != "bare"]].max(axis=1)
        stats = defaultdict(list)
        for uid, current in rows.groupby("review_id", sort=True):
            local = chosen.loc[chosen.review_id.eq(uid)].iloc[0]
            pooled = current.groupby("quarter").bare.mean().mean()
            if abs(pooled - local.dw_probability) > 1e-5 or len(current) != int(local.dw_days):
                raise ValueError(
                    f"Recreated annual bare scores or observation counts differ: {uid}"
                )
            stats["daily_max"].append(float(current.bare.max()))
            stats["annual"].append(float(pooled))
            stats["distinct_winner_classes"].append(int(current.daily_winner.nunique()))
        results[str(year)] = {
            "selected_sites": len(chosen),
            "daily_records": len(rows),
            "sites_daily_bare_score_at_least_0_70": sum(v >= 0.70 for v in stats["daily_max"]),
            "max_daily_bare_score": max(stats["daily_max"]),
            "max_annual_score_same_sites": max(stats["annual"]),
            "sites_multiple_daily_winning_groups": sum(
                n > 1 for n in stats["distinct_winner_classes"]
            ),
            "annual_score_and_dates_reconstruction": "VERIFIED",
        }
        data.append(rows)
    return pd.concat(data, ignore_index=True), results


def create_context(settings, prep_path, *, temporal=False):
    prepared = verify_manifest(settings, prep_path)["details"]
    phase1 = PhaseOne.load(settings, settings.local(prepared["phase1_manifest"]), verify=False)
    directory = settings.local(prepared["directory"])
    queue_path = directory / "bare_review_queue.csv"
    queue = pd.read_csv(queue_path)
    outputs = _chips(phase1, queue, directory)
    details = {"run": prepared["run"], "label_status": "PENDING_REVIEW", "imagery": ATTRIBUTION}
    if temporal:
        data, report = _temporal(settings, phase1, queue)
        file = directory / "bare_daily_temporal_probe.csv"
        data.to_csv(file, index=False)
        outputs.append(file)
        details["temporal_probe"] = report
    path = settings.output("provenance", f"phase2_bare_context_{prepared['run']}.json")
    write_json(
        path,
        make_manifest(
            settings,
            stage="phase2.bare_context",
            status="PASSED",
            data_status="real",
            inputs=[prep_path, queue_path, phase1.sources_path],
            outputs=outputs,
            details=details,
        ),
    )
    return path, details
