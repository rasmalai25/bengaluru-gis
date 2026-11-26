"""Package independently checked tile products as aligned QGIS GeoTIFF mosaics."""

import os
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.windows import Window

from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from .common import MAP_LABEL, checked, finish, run_dir


def mosaics(settings, map_path):
    report = checked(settings, map_path, "maps")
    study = Study.load(settings, full_hash=False)
    if not report["details"]["ran_citywide"] or len(report["details"]["products"]) != 4:
        raise ValueError("QGIS mosaics require all verified tiles")
    stage_root = run_dir(settings, "mosaics", [map_path], [Path(__file__)])
    if (stage_root / "manifest.json").exists():
        return stage_root / "manifest.json", checked(
            settings, stage_root / "manifest.json", "mosaics"
        )["details"]
    output = settings.output("maps", "phase3", report["details"]["run"])
    output.mkdir(parents=True, exist_ok=True)
    meter = study.grid.pixel_m
    tiles = list(study.phase1.tiles.values())
    west, south = min(x.west for x in tiles), min(x.south for x in tiles)
    east, north = max(x.west + x.size_m for x in tiles), max(x.south + x.size_m for x in tiles)
    dims = ((north - south) // meter, (east - west) // meter)
    transform = Affine(meter, 0, west, 0, -meter, north)
    assigned = {
        t.id: Window(
            (t.west - west) // meter,
            (north - t.south - t.size_m) // meter,
            t.size_m // meter,
            t.size_m // meter,
        )
        for t in tiles
    }
    expected_paths = {settings.local(row["path"]) for row in report["outputs"]}
    map_digest = sha256_file(map_path)
    layers = []
    products = []
    for year in settings.years:
        for family, kind, fill, dtype in [
            (name, key, value, typ)
            for name in ("alphaearth", "sentinel")
            for key, value, typ in (("class", 0, "uint8"), ("confidence", -9999, "float32"))
        ] + [("paired", "disagreement", 255, "uint8")]:
            target = output / f"{year}_{family}_{kind}.tif"
            temporary = target.with_name(f".{target.stem}.part.tif")
            data = np.full(dims, fill, dtype=dtype)
            for tile in tiles:
                path = (
                    map_path.parent / f"disagreement_{year}" / f"{tile.id}.tif"
                    if family == "paired"
                    else map_path.parent / f"{year}_{family}" / f"{tile.id}_{kind}.tif"
                )
                if path not in expected_paths:
                    raise ValueError("An unregistered tile would enter the QGIS mosaic")
                w = assigned[tile.id]
                i, j = int(w.row_off), int(w.col_off)
                with rasterio.open(path) as source:
                    data[i : i + int(w.height), j : j + int(w.width)] = source.read(1)
            with rasterio.open(
                temporary,
                "w",
                driver="GTiff",
                height=dims[0],
                width=dims[1],
                count=1,
                transform=transform,
                crs=study.grid.crs,
                dtype=dtype,
                nodata=fill,
                tiled=True,
                compress="deflate",
            ) as raster:
                raster.write(data, 1)
                raster.update_tags(
                    validation_status=MAP_LABEL,
                    year=str(year),
                    family=family,
                    role=kind,
                    map_manifest_sha256=map_digest,
                )
            with rasterio.open(temporary) as reopened:
                if (
                    reopened.transform != transform
                    or reopened.crs.to_string() != study.grid.crs
                    or reopened.nodata != fill
                    or (not np.array_equal(reopened.read(1), data))
                ):
                    raise ValueError("Packed GeoTIFF differs from verified tile assembly")
            os.replace(temporary, target)
            layers.append(target)
            products.append(
                {
                    "year": year,
                    "family": family,
                    "role": kind,
                    "nodata": fill,
                    "valid_pixels": int((data != fill).sum()),
                    "path": target.relative_to(settings.root).as_posix(),
                }
            )
    index = output / "layer_index.json"
    write_json(index, {"validation_status": MAP_LABEL, "products": products})
    return finish(
        settings,
        stage_root,
        "mosaics",
        [map_path],
        layers + [index],
        {
            "layers": len(layers),
            "product_directory": output.relative_to(settings.root).as_posix(),
            "validation_status": MAP_LABEL,
            "map_manifest_sha256": map_digest,
        },
    )
