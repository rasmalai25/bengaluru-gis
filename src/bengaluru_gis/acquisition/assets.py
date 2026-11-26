"""Inventory and pin the assets used in each annual graph."""

from collections import defaultdict
from datetime import UTC, datetime
from itertools import groupby

from ..config import Settings
from ..datasets import EMBEDDING_BANDS, REGISTRY

_DATASETS = {d.key: d for d in REGISTRY}
SOURCE_KEYS = ("alphaearth", "sentinel2", "cloud_score", "dynamic_world")


def link_cloud_score(
    scenes: list[dict], quality: list[dict]
) -> tuple[list[tuple[dict, dict]], list[str]]:
    qa = {item["index"]: item for item in quality}
    if len(qa) != len(quality) or len({item["index"] for item in scenes}) != len(scenes):
        raise ValueError("Non-unique Sentinel-2 or Cloud Score+ system:index")
    return (
        [(scene, qa[scene["index"]]) for scene in scenes if scene["index"] in qa],
        [scene["id"] for scene in scenes if scene["index"] not in qa],
    )


def group_dates(records: list[dict]) -> list[tuple[str, list[dict]]]:
    ordered = sorted(records, key=lambda row: (row["date"], row["index"]))
    return [(day, list(group)) for day, group in groupby(ordered, key=lambda row: row["date"])]


def _read_collection(ee, dataset, start, end, aoi) -> list[dict]:
    collection = (
        ee.ImageCollection(dataset.identifier)
        .filterBounds(aoi)
        .filterDate(start, end)
        .sort("system:index")
    )

    def describe(image):
        image = ee.Image(image)
        row = {
            "id": image.id(),
            "index": image.get("system:index"),
            "time_ms": image.get("system:time_start"),
        }
        if dataset.key == "alphaearth":
            row.update(
                {
                    "bands": image.bandNames(),
                    "native_crs": image.select("A00").projection().crs(),
                    "native_transform_wkt": image.select("A00").projection().transform(),
                    "utm_zone": image.get("UTM_ZONE"),
                    "time_end_ms": image.get("system:time_end"),
                }
            )
        return image.set("phase1_record", ee.Dictionary(row))

    records = collection.map(describe).aggregate_array("phase1_record").getInfo()
    for row in records:
        row["date"] = datetime.fromtimestamp(row["time_ms"] / 1000, UTC).date().isoformat()
        if not start <= row["date"] < end or not row["id"]:
            raise ValueError(f"Unexpected source date or ID for {dataset.identifier}")
        # Some computed images expose only system:index as id().
        if "/" not in row["id"]:
            row["id"] = f"{dataset.identifier}/{row['id']}"
        if dataset.key == "alphaearth" and tuple(row["bands"]) != EMBEDDING_BANDS:
            raise ValueError(f"Unexpected AlphaEarth band schema for {row['id']}")
    return records


def inventory(ee, settings: Settings, aoi) -> dict:
    years = {}
    for year in settings.years:
        year_records = {}
        for key in SOURCE_KEYS:
            dataset = _DATASETS[key]
            start, end = settings.dates(year, dataset.window)
            rows = _read_collection(ee, dataset, start, end, aoi)
            if not rows:
                raise ValueError(f"No assets for {key} in {year}")
            year_records[key] = {
                "collection": dataset.identifier,
                "start_inclusive": start,
                "end_exclusive": end,
                "assets": rows,
            }
        matched, missing = link_cloud_score(
            year_records["sentinel2"]["assets"], year_records["cloud_score"]["assets"]
        )
        if not matched:
            raise ValueError(f"No matched Cloud Score+ assets for {year}")
        days = defaultdict(int)
        for item in year_records["dynamic_world"]["assets"]:
            days[item["date"]] += 1
        year_records["summary"] = {
            "sentinel_matched_scenes": len(matched),
            "sentinel_unmatched_ids": missing,
            "sentinel_matched_days": len({scene["date"] for scene, _ in matched}),
            "dynamic_world_days": len(days),
        }
        years[str(year)] = year_records
    return years
