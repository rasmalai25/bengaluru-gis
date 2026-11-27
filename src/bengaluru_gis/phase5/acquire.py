"""Stage 5.1-5.2 Earth Engine acquisition with evidence-based cache & pinned AlphaEarth."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.features import geometry_mask

from ..acquisition.grid import Grid
from ..datasets import EMBEDDING_BANDS, LANDSAT_BANDS
from ..gee import _geometry, initialize_client
from ..preprocessing.embeddings import embeddings as build_pinned_embeddings
from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from ..sampling.inputs import verify_manifest
from ..thermal.composite import (
    NODATA_FLOAT,
    compute_common_support_and_anomalies,
    temporal_median_lst,
    write_float_geotiff,
    write_mask_geotiff,
)
from ..thermal.landsat import deduplicate_by_date, qa_mask_components, st_b10_to_celsius
from .common import finish_stage, load_phase5_config, run_dir, verify_stage

LOG = logging.getLogger(__name__)

# Aligned 30 m grid covering BBMP [765000..805020, 1419990..1455000], origin (0, 0).
THERMAL_WEST = 765000.0
THERMAL_NORTH = 1455000.0
THERMAL_PIXEL_M = 30.0
THERMAL_WIDTH = 1334
THERMAL_HEIGHT = 1167
THERMAL_AFFINE = Affine(THERMAL_PIXEL_M, 0.0, THERMAL_WEST, 0.0, -THERMAL_PIXEL_M, THERMAL_NORTH)

# 10 m grid matching Phase 3/4 mosaics: [765000..805000, 1420000..1455000].
LC_WEST = 765000.0
LC_NORTH = 1455000.0
LC_PIXEL_M = 10.0
LC_WIDTH = 4000
LC_HEIGHT = 3500
LC_AFFINE = Affine(LC_PIXEL_M, 0.0, LC_WEST, 0.0, -LC_PIXEL_M, LC_NORTH)

PHASE1_SOURCES = "data/interim/phase1/sources.json"


def _ee_session(settings):
    import ee

    credentials = ee.data.get_persistent_credentials()
    initialize_client(ee, settings, credentials)
    return ee


def _compute_pixels_geotiff(
    ee,
    image,
    *,
    west: float,
    north: float,
    scale_m: float,
    width: int,
    height: int,
    band_ids: list[str],
    out_path: Path,
    nodata: float = NODATA_FLOAT,
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw = ee.data.computePixels(
        {
            "expression": image.toFloat().unmask(nodata, False),
            "grid": {
                "dimensions": {"width": width, "height": height},
                "affineTransform": {
                    "scaleX": scale_m,
                    "shearX": 0.0,
                    "translateX": west,
                    "scaleY": -scale_m,
                    "shearY": 0.0,
                    "translateY": north,
                },
                "crsCode": "EPSG:32643",
            },
            "fileFormat": "GEO_TIFF",
            "bandIds": band_ids,
        }
    )
    out_path.write_bytes(raw)
    return out_path


def _aoi_mask_30m(study: Study) -> np.ndarray:
    return geometry_mask(
        [study.polygon],
        out_shape=(THERMAL_HEIGHT, THERMAL_WIDTH),
        transform=THERMAL_AFFINE,
        invert=True,
        all_touched=False,
    )


def validate_cached_landsat_scene(
    path: Path,
    *,
    expected_scene_id: str,
    expected_date: str,
    expected_collection: str,
    expected_level: str = "L2SP",
    ledger_entry: dict | None = None,
) -> dict:
    """Strictly validate a cached Landsat GeoTIFF before reuse."""
    if not path.is_file():
        raise FileNotFoundError(f"Cached Landsat scene missing: {path}")
    if expected_level != "L2SP":
        raise ValueError(f"Unsupported processing level: {expected_level}")
    if ledger_entry is not None:
        if ledger_entry.get("system_index") != expected_scene_id:
            raise ValueError(f"Ledger scene ID mismatch for {path}")
        if ledger_entry.get("date_acquired") != expected_date:
            raise ValueError(f"Ledger acquisition date mismatch for {path}")
        if ledger_entry.get("collection") != expected_collection:
            raise ValueError(f"Ledger collection mismatch for {path}")
        if ledger_entry.get("processing_level") != expected_level:
            raise ValueError(f"Ledger processing level mismatch for {path}")
        if path.stat().st_size != ledger_entry.get("bytes") or sha256_file(
            path
        ) != ledger_entry.get("sha256"):
            raise ValueError(f"Cached Landsat scene hash mismatch: {path}")

    with rasterio.open(path) as src:
        if src.crs is None or src.crs.to_epsg() != 32643:
            raise ValueError(f"Unexpected CRS in cached scene {path}: {src.crs}")
        if src.shape != (THERMAL_HEIGHT, THERMAL_WIDTH):
            raise ValueError(f"Unexpected shape in cached scene {path}: {src.shape}")
        if src.transform != THERMAL_AFFINE:
            raise ValueError(f"Unexpected affine in cached scene {path}: {src.transform}")
        if src.count != len(LANDSAT_BANDS):
            raise ValueError(f"Expected {len(LANDSAT_BANDS)} bands in {path}, got {src.count}")
        arr = src.read()
        if arr.shape != (len(LANDSAT_BANDS), THERMAL_HEIGHT, THERMAL_WIDTH):
            raise ValueError(f"Unreadable array shape in {path}")

    return {
        "system_index": expected_scene_id,
        "date_acquired": expected_date,
        "collection": expected_collection,
        "processing_level": expected_level,
        "bands": list(LANDSAT_BANDS),
        "crs": "EPSG:32643",
        "shape": [THERMAL_HEIGHT, THERMAL_WIDTH],
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def _validate_cached_angle_tile(
    path: Path, expected_w: int, expected_h: int, expected_aff: Affine
) -> np.ndarray:
    with rasterio.open(path) as src:
        if src.crs is None or src.crs.to_epsg() != 32643:
            raise ValueError(f"Invalid CRS in angle tile {path}: {src.crs}")
        if src.shape != (expected_h, expected_w) or src.transform != expected_aff:
            raise ValueError(f"Invalid geometry in angle tile {path}")
        arr = src.read(1)
    valid = arr != NODATA_FLOAT
    if np.any(valid):
        vals = arr[valid]
        if not np.all(np.isfinite(vals)) or np.min(vals) < -1e-6 or np.max(vals) > np.pi + 1e-5:
            raise ValueError(f"Invalid radian values in angle tile {path}")
    return arr


def run_landsat_smoke_check(settings, gate_manifest_path: Path) -> Path:
    """Download a 1 km² raw Landsat 8 tile per study year and verify local QA & Celsius math."""
    verify_stage(settings, gate_manifest_path, "gate")
    cfg_path, _ = load_phase5_config(settings)
    inputs = [gate_manifest_path, cfg_path]
    root = run_dir(settings, "landsat_smoke", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify_stage(settings, root / "manifest.json", "landsat_smoke")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)

    ee = _ee_session(settings)
    region = _geometry(ee, settings)
    smoke_west, smoke_north = 782010.0, 1437000.0
    smoke_w, smoke_h = 33, 33
    smoke_records = []
    outputs = []

    for year in (2019, 2024):
        start, end = settings.dates(year, "thermal")
        col = (
            ee.ImageCollection(settings.values["datasets"]["landsat8"])
            .filterBounds(region)
            .filterDate(start, end)
            .filter(ee.Filter.eq("PROCESSING_LEVEL", "L2SP"))
            .sort("system:time_start")
        )
        scenes = col.aggregate_array("system:index").getInfo()
        if not scenes:
            raise RuntimeError(f"No L2SP Landsat 8 scenes found for {year} in {start}..{end}")
        chosen_id = None
        tif_path = root / f"smoke_l8_{year}_raw.tif"
        for sid in scenes:
            img = col.filter(ee.Filter.eq("system:index", sid)).first().select(list(LANDSAT_BANDS))
            _compute_pixels_geotiff(
                ee,
                img,
                west=smoke_west,
                north=smoke_north,
                scale_m=THERMAL_PIXEL_M,
                width=smoke_w,
                height=smoke_h,
                band_ids=list(LANDSAT_BANDS),
                out_path=tif_path,
            )
            with rasterio.open(tif_path) as src:
                arr = src.read()
                qa_res = qa_mask_components(
                    arr[1],
                    arr[2],
                    arr[3],
                    arr[4],
                    arr[0],
                    native_mask=(arr[0] != NODATA_FLOAT),
                    max_uncertainty_k=float(settings.values["quality"]["lst_max_uncertainty_k"]),
                    min_cloud_distance_km=float(
                        settings.values["quality"]["lst_min_cloud_distance_km"]
                    ),
                )
                if qa_res.counts["valid_pixels"] > 0:
                    chosen_id = sid
                    chosen_date = img.get("DATE_ACQUIRED").getInfo()
                    lst_c, _ = st_b10_to_celsius(arr[0], qa_res.valid)
                    valid_vals = lst_c[qa_res.valid]
                    smoke_records.append(
                        {
                            "year": year,
                            "scene_id": chosen_id,
                            "date_acquired": chosen_date,
                            "qa_counts": qa_res.counts,
                            "min_lst_c": float(np.min(valid_vals)),
                            "mean_lst_c": float(np.mean(valid_vals)),
                            "max_lst_c": float(np.max(valid_vals)),
                        }
                    )
                    outputs.append(tif_path)
                    break
        if chosen_id is None:
            raise RuntimeError(f"No smoke scene had valid QA pixels in {year}")

    return finish_stage(
        settings, root, "landsat_smoke", inputs, outputs, {"smoke_records": smoke_records}
    )


def _fetch_sensor_year_scenes(
    ee,
    settings,
    sensor_key: str,
    year: int,
    region,
    aoi_mask: np.ndarray,
    scene_dir: Path,
    ledger: dict,
) -> tuple[list[dict], list[str], list[np.ndarray], list[np.ndarray], list[Path]]:
    start, end = settings.dates(year, "thermal")
    col_id = settings.values["datasets"][sensor_key]
    col = (
        ee.ImageCollection(col_id)
        .filterBounds(region)
        .filterDate(start, end)
        .filter(ee.Filter.eq("PROCESSING_LEVEL", "L2SP"))
        .sort("system:time_start")
    )
    meta_list = (
        col.toList(50)
        .map(
            lambda img: ee.Dictionary(
                {
                    "system_index": ee.Image(img).get("system:index"),
                    "date_acquired": ee.Image(img).get("DATE_ACQUIRED"),
                    "cloud_cover": ee.Image(img).get("CLOUD_COVER"),
                    "processing_level": ee.Image(img).get("PROCESSING_LEVEL"),
                }
            )
        )
        .getInfo()
    )

    scene_records = []
    dates = []
    celsius_list = []
    mask_list = []
    raw_paths = []

    for meta in meta_list:
        sid = meta["system_index"]
        acq_date = meta["date_acquired"]
        proc_level = meta.get("processing_level")
        if proc_level != "L2SP":
            raise ValueError(f"Expected L2SP scene for {sid}, got {proc_level}")
        raw_path = scene_dir / f"{sensor_key}_{year}_{sid}.tif"
        cache_key = f"{sensor_key}_{year}_{sid}"
        reused = False

        if raw_path.is_file():
            try:
                entry = validate_cached_landsat_scene(
                    raw_path,
                    expected_scene_id=sid,
                    expected_date=acq_date,
                    expected_collection=col_id,
                    expected_level="L2SP",
                    ledger_entry=ledger.get(cache_key),
                )
                reused = True
            except ValueError as exc:
                LOG.warning(
                    "Cached scene %s failed validation (%s); reacquiring.", raw_path.name, exc
                )

        if not reused:
            img = col.filter(ee.Filter.eq("system:index", sid)).first().select(list(LANDSAT_BANDS))
            _compute_pixels_geotiff(
                ee,
                img,
                west=THERMAL_WEST,
                north=THERMAL_NORTH,
                scale_m=THERMAL_PIXEL_M,
                width=THERMAL_WIDTH,
                height=THERMAL_HEIGHT,
                band_ids=list(LANDSAT_BANDS),
                out_path=raw_path,
            )
            entry = validate_cached_landsat_scene(
                raw_path,
                expected_scene_id=sid,
                expected_date=acq_date,
                expected_collection=col_id,
                expected_level="L2SP",
                ledger_entry=None,
            )
        ledger[cache_key] = entry

        with rasterio.open(raw_path) as src:
            arr = src.read()
        native = aoi_mask & (arr[0] != NODATA_FLOAT)
        qa_res = qa_mask_components(
            arr[1],
            arr[2],
            arr[3],
            arr[4],
            arr[0],
            native_mask=native,
            max_uncertainty_k=float(settings.values["quality"]["lst_max_uncertainty_k"]),
            min_cloud_distance_km=float(settings.values["quality"]["lst_min_cloud_distance_km"]),
        )
        lst_c, valid_c = st_b10_to_celsius(arr[0], qa_res.valid)
        scene_records.append(
            {
                "sensor": sensor_key,
                "collection": col_id,
                "processing_level": proc_level,
                "year": year,
                "system_index": sid,
                "date_acquired": acq_date,
                "cloud_cover": meta.get("cloud_cover"),
                "cache_reused": reused,
                "sha256": entry["sha256"],
                **qa_res.counts,
            }
        )
        dates.append(acq_date)
        celsius_list.append(lst_c)
        mask_list.append(valid_c)
        raw_paths.append(raw_path)

    return scene_records, dates, celsius_list, mask_list, raw_paths


def run_thermal_and_angle_acquisition(settings, gate_manifest_path: Path) -> Path:
    """Acquire full-city Landsat 8/9 and pinned AlphaEarth angular change (v2 corrected)."""
    verify_stage(settings, gate_manifest_path, "gate")
    cfg_path, cfg = load_phase5_config(settings)
    sources_path = settings.local(PHASE1_SOURCES)
    sources_doc = verify_manifest(settings, sources_path)
    inputs = [gate_manifest_path, cfg_path, sources_path]
    root = run_dir(settings, "thermal_acquire_v2", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify_stage(settings, root / "manifest.json", "thermal_acquire_v2")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)

    ee = _ee_session(settings)
    study = Study.load(settings, full_hash=False)
    region = _geometry(ee, settings)
    aoi_mask_30m = _aoi_mask_30m(study)
    scene_dir = settings.local("data/raw/phase5/landsat_scenes")
    ledger_path = scene_dir / "scene_cache_ledger.json"
    ledger = json.loads(ledger_path.read_text("utf-8")) if ledger_path.is_file() else {}

    all_scene_records = []
    year_composites = {}
    outputs = []
    min_dates = int(cfg["qa"]["min_valid_dates"])

    for key, sensor, year in (
        ("l8_2019", "landsat8", 2019),
        ("l8_2024", "landsat8", 2024),
        ("l9_2024", "landsat9", 2024),
    ):
        recs, dates, c_list, m_list, _ = _fetch_sensor_year_scenes(
            ee, settings, sensor, year, region, aoi_mask_30m, scene_dir, ledger
        )
        all_scene_records.extend(recs)
        udates, uarr, umask = deduplicate_by_date(dates, c_list, m_list)
        med, obs, valid = temporal_median_lst(uarr, umask, min_dates=min_dates)
        year_composites[key] = (udates, uarr, umask, med, obs, valid)

    write_json(ledger_path, ledger)

    # Pooled 2024 L8 + L9 using already-validated scenes
    _, d_l8, c_l8, m_l8, _ = _fetch_sensor_year_scenes(
        ee, settings, "landsat8", 2024, region, aoi_mask_30m, scene_dir, ledger
    )
    _, d_l9, c_l9, m_l9, _ = _fetch_sensor_year_scenes(
        ee, settings, "landsat9", 2024, region, aoi_mask_30m, scene_dir, ledger
    )
    ud_pool, ua_pool, um_pool = deduplicate_by_date(d_l8 + d_l9, c_l8 + c_l9, m_l8 + m_l9)
    med_pool, obs_pool, val_pool = temporal_median_lst(ua_pool, um_pool, min_dates=min_dates)

    # Primary L8 Common Support & Anomalies (written to versioned phase5_v2/)
    _, _, _, lst19, obs19, val19 = year_composites["l8_2019"]
    _, _, _, lst24, obs24, val24 = year_composites["l8_2024"]
    common = compute_common_support_and_anomalies(lst19, val19, lst24, val24)

    maps_dir = settings.local("outputs/maps/phase5_v2/thermal_primary")
    maps_dir.mkdir(parents=True, exist_ok=True)
    outputs.extend(
        [
            write_float_geotiff(
                maps_dir / "lst_2019_l8_c.tif", lst19, THERMAL_AFFINE, description="LST_2019_C"
            ),
            write_float_geotiff(
                maps_dir / "lst_2024_l8_c.tif", lst24, THERMAL_AFFINE, description="LST_2024_C"
            ),
            write_mask_geotiff(
                maps_dir / "obs_count_2019_l8.tif",
                obs19.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                maps_dir / "obs_count_2024_l8.tif",
                obs24.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                maps_dir / "valid_mask_2019_l8.tif",
                val19.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                maps_dir / "valid_mask_2024_l8.tif",
                val24.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                maps_dir / "common_valid_mask_l8.tif",
                common.common_mask.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_float_geotiff(
                maps_dir / "anomaly_2019_l8_c.tif",
                common.anomaly_2019,
                THERMAL_AFFINE,
                description="Anomaly_2019_C",
            ),
            write_float_geotiff(
                maps_dir / "anomaly_2024_l8_c.tif",
                common.anomaly_2024,
                THERMAL_AFFINE,
                description="Anomaly_2024_C",
            ),
            write_float_geotiff(
                maps_dir / "raw_lst_diff_l8_c.tif",
                common.raw_diff,
                THERMAL_AFFINE,
                description="LST_2024_minus_2019_C",
            ),
            write_float_geotiff(
                maps_dir / "anomaly_diff_l8_c.tif",
                common.anomaly_diff,
                THERMAL_AFFINE,
                description="Anomaly_2024_minus_2019_C",
            ),
        ]
    )

    sens_dir = settings.local("outputs/maps/phase5_v2/thermal_sensitivity")
    sens_dir.mkdir(parents=True, exist_ok=True)
    _, _, _, lst24_l9, obs24_l9, val24_l9 = year_composites["l9_2024"]
    common_l9 = compute_common_support_and_anomalies(lst19, val19, lst24_l9, val24_l9)
    common_pool = compute_common_support_and_anomalies(lst19, val19, med_pool, val_pool)
    outputs.extend(
        [
            write_float_geotiff(
                sens_dir / "lst_2024_l9_c.tif", lst24_l9, THERMAL_AFFINE, description="LST_2024_L9"
            ),
            write_mask_geotiff(
                sens_dir / "obs_count_2024_l9.tif",
                obs24_l9.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                sens_dir / "valid_mask_2024_l9.tif",
                val24_l9.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_float_geotiff(
                sens_dir / "anomaly_diff_l9_vs_l8_19_c.tif",
                common_l9.anomaly_diff,
                THERMAL_AFFINE,
            ),
            write_float_geotiff(
                sens_dir / "lst_2024_pooled_c.tif",
                med_pool,
                THERMAL_AFFINE,
                description="LST_2024_L8_L9_pooled",
            ),
            write_mask_geotiff(
                sens_dir / "obs_count_2024_pooled.tif",
                obs_pool.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_mask_geotiff(
                sens_dir / "valid_mask_2024_pooled.tif",
                val_pool.astype("uint8"),
                THERMAL_AFFINE,
                dtype="uint8",
                nodata=255,
            ),
            write_float_geotiff(
                sens_dir / "anomaly_diff_pooled_vs_l8_19_c.tif",
                common_pool.anomaly_diff,
                THERMAL_AFFINE,
            ),
        ]
    )

    # Pinned AlphaEarth 2019-2024 Angular Change via Phase 1 frozen sources.json & embeddings()
    grid_10m = Grid.from_settings(settings)
    proj_10m = grid_10m.projection(ee)
    ae_2019_assets = sources_doc["details"]["years"]["2019"]["alphaearth"]["assets"]
    ae_2024_assets = sources_doc["details"]["years"]["2024"]["alphaearth"]["assets"]
    u, uc = build_pinned_embeddings(ee, ae_2019_assets, proj_10m)
    v, vc = build_pinned_embeddings(ee, ae_2024_assets, proj_10m)

    dot = u.multiply(v).reduce(ee.Reducer.sum())
    nu = u.pow(2).reduce(ee.Reducer.sum()).sqrt()
    nv = v.pow(2).reduce(ee.Reducer.sum()).sqrt()
    angle_img = (
        dot.divide(nu.multiply(nv))
        .clamp(-1.0, 1.0)
        .acos()
        .updateMask(uc.gt(0).And(vc.gt(0)).And(nu.gt(0)).And(nv.gt(0)))
        .rename("angle_rad")
    )

    mask_c_path = settings.local("outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif")
    with rasterio.open(mask_c_path) as msrc:
        mask_c = msrc.read(1) == 1

    angle_full = np.full((LC_HEIGHT, LC_WIDTH), NODATA_FLOAT, dtype="float32")
    tile_dir = root / "angle_tiles"
    tile_px = 500
    for r0 in range(0, LC_HEIGHT, tile_px):
        h = min(tile_px, LC_HEIGHT - r0)
        for c0 in range(0, LC_WIDTH, tile_px):
            w = min(tile_px, LC_WIDTH - c0)
            if not np.any(mask_c[r0 : r0 + h, c0 : c0 + w]):
                continue
            t_west = LC_WEST + c0 * LC_PIXEL_M
            t_north = LC_NORTH - r0 * LC_PIXEL_M
            t_aff = Affine(LC_PIXEL_M, 0.0, t_west, 0.0, -LC_PIXEL_M, t_north)
            t_path = tile_dir / f"angle_r{r0}_c{c0}.tif"
            if t_path.is_file():
                try:
                    angle_full[r0 : r0 + h, c0 : c0 + w] = _validate_cached_angle_tile(
                        t_path, w, h, t_aff
                    )
                    continue
                except ValueError:
                    pass
            _compute_pixels_geotiff(
                ee,
                angle_img,
                west=t_west,
                north=t_north,
                scale_m=LC_PIXEL_M,
                width=w,
                height=h,
                band_ids=["angle_rad"],
                out_path=t_path,
            )
            angle_full[r0 : r0 + h, c0 : c0 + w] = _validate_cached_angle_tile(t_path, w, h, t_aff)

    angle_full[~mask_c] = NODATA_FLOAT
    angle_path = maps_dir / "alphaearth_angle_2019_2024_rad.tif"
    write_float_geotiff(
        angle_path,
        angle_full,
        LC_AFFINE,
        description="AlphaEarth_angular_change_radians",
        tags={
            "units": "radians",
            "years": "2019_2024",
            "ae_2019_asset": ae_2019_assets[0]["id"],
            "ae_2024_asset": ae_2024_assets[0]["id"],
        },
    )
    outputs.append(angle_path)

    # Independent spot-check: sample 3 interior pixels from pinned 64-D EE vectors and compare acos
    spot_checks = []
    for px_r, px_c in ((1850, 1750), (1500, 2000), (2000, 1500)):
        cx = LC_WEST + (px_c + 0.5) * LC_PIXEL_M
        cy = LC_NORTH - (px_r + 0.5) * LC_PIXEL_M
        pt = ee.Geometry.Point([cx, cy], "EPSG:32643")
        d19 = u.reduceRegion(ee.Reducer.first(), pt, 10).getInfo()
        d24 = v.reduceRegion(ee.Reducer.first(), pt, 10).getInfo()
        vec19 = np.array([d19[b] for b in EMBEDDING_BANDS], dtype="float64")
        vec24 = np.array([d24[b] for b in EMBEDDING_BANDS], dtype="float64")
        expected_ang = float(
            np.arccos(
                np.clip(
                    np.dot(vec19, vec24) / (np.linalg.norm(vec19) * np.linalg.norm(vec24)),
                    -1.0,
                    1.0,
                )
            )
        )
        exported_ang = float(angle_full[px_r, px_c])
        spot_checks.append(
            {
                "row": px_r,
                "col": px_c,
                "expected_rad": expected_ang,
                "exported_rad": exported_ang,
                "abs_diff": abs(expected_ang - exported_ang),
            }
        )

    qa_json = root / "landsat_scene_qa_audit.json"
    write_json(qa_json, {"scenes": all_scene_records})
    outputs.append(qa_json)

    details = {
        "version": "v2",
        "pinned_alphaearth_assets": {
            "2019": [a["id"] for a in ae_2019_assets],
            "2024": [a["id"] for a in ae_2024_assets],
        },
        "alphaearth_spot_checks": spot_checks,
        "aoi_pixels_30m": int(np.count_nonzero(aoi_mask_30m)),
        "l8_2019_valid_pixels": int(np.count_nonzero(val19)),
        "l8_2024_valid_pixels": int(np.count_nonzero(val24)),
        "l8_common_valid_pixels": common.valid_pixels,
        "l8_mu_2019_c": common.mu_2019,
        "l8_mu_2024_c": common.mu_2024,
        "l8_anomaly_identity_max_abs_err": common.identity_max_abs_error,
        "l9_2024_valid_pixels": int(np.count_nonzero(val24_l9)),
        "l9_common_valid_pixels": common_l9.valid_pixels,
        "pooled_2024_valid_pixels": int(np.count_nonzero(val_pool)),
        "pooled_common_valid_pixels": common_pool.valid_pixels,
        "angle_valid_pixels": int(np.count_nonzero(angle_full != NODATA_FLOAT)),
        "scene_count_total": len(all_scene_records),
    }
    return finish_stage(settings, root, "thermal_acquire_v2", inputs, outputs, details)
