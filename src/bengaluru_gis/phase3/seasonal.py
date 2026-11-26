"""Bounded seasonal sensitivity using a frozen Sentinel model and pinned QA."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.io import MemoryFile

from ..acquisition.exports import compute_tile
from ..acquisition.grid import Tile, ee_geometry
from ..acquisition.workflow import _connect
from ..classification.inference import predict_array
from ..classification.models import load_model
from ..features.spectral import S2_FEATURES
from ..preprocessing.sentinel import sentinel
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from ..validation.raster import _check_grid, pixel_center_mask
from .common import MAP_LABEL, checked, finish, member, run_dir


def seasonal(settings, model_path):
    study = Study.load(settings, full_hash=False)
    models = checked(settings, model_path, "models")
    archive = settings.local("outputs/provenance/phase1_smoke_c51479276746d3396470.json")
    smoke = verify_manifest(settings, archive)
    inputs = [model_path, archive, study.phase1.sources_path]
    root = run_dir(settings, "seasonal", inputs, [Path(__file__)])
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(settings, root / "manifest.json", "seasonal")[
            "details"
        ]
    index = pd.read_csv(member(settings, models, "model_index.csv"))
    info = models["details"]
    rows = index[
        (index.year.isin(settings.years))
        & (index.method == info["mapping_strategy"])
        & (index.budget == info["mapping_budget"])
        & (index.seed == info["mapping_seed"])
        & (index.classifier == "rf")
        & (index.family == "sentinel")
    ]
    choices = {r.year: r for r in rows.itertuples()}
    catalog = read_json(study.phase1.sources_path)["details"]["years"]
    ee = _connect(settings, 240)
    p = study.grid.projection(ee)
    aoi = ee_geometry(ee, study.polygon, study.grid)
    archives = [
        settings.local(row["path"]) for row in smoke["outputs"] if "/analysis/" in row["path"]
    ]

    def fit_check(file):
        with rasterio.open(file) as src:
            y = int(src.tags()["year"])
            tile = Tile(*(int(k[1:]) for k in src.tags()["tile_id"].split("_")))
            initial = src.read([src.descriptions.index(k) + 1 for k in S2_FEATURES])
        model, meta = load_model(settings.local(choices[y].metadata).parent)
        inside = pixel_center_mask(study.polygon, tile, study.grid)
        reference = predict_array(model, initial, inside)[0]
        out = []
        paths = []
        for key, months in [("jan_feb", {"01", "02"}), ("mar_apr", {"03", "04"})]:
            selected = [
                item
                for item in catalog[str(y)]["sentinel2"]["assets"]
                if item["date"][5:7] in months
            ]
            names = {item["index"] for item in selected}
            quality = [
                item for item in catalog[str(y)]["cloud_score"]["assets"] if item["index"] in names
            ]
            features, _ = sentinel(ee, selected, quality, p, settings.values["quality"])
            raw = compute_tile(ee, features.clip(aoi), tile, study.grid, "sentinel")
            with MemoryFile(raw) as memory, memory.open() as src:
                _check_grid(src, tile, study.grid, len(S2_FEATURES))
                if any(src.descriptions) and src.descriptions != S2_FEATURES:
                    raise ValueError("Unexpected band order for seasonal sensitivity")
                values = src.read()
            labels, _ = predict_array(model, values, inside)
            valid = (labels != 0) & (reference != 0)
            changed = (labels != reference) & valid
            if not valid.any():
                raise ValueError("No common seasonal support")
            path = root / f"{y}_{key}_disagreement.tif"
            with rasterio.open(
                path,
                "w",
                driver="GTiff",
                width=labels.shape[1],
                height=labels.shape[0],
                count=1,
                dtype="uint8",
                nodata=255,
                crs=study.grid.crs,
                transform=tile.transform(study.grid),
                compress="deflate",
            ) as src:
                src.write(np.where(valid, changed, 255).astype("uint8"), 1)
                src.update_tags(validation_status=MAP_LABEL, model_id=meta["model_id"], window=key)
            paths.append(path)
            out.append(
                {
                    "year": y,
                    "window": key,
                    "pinned_assets": len(selected),
                    "matched_qa_assets": len(quality),
                    "baseline_valid": int(np.sum(reference != 0)),
                    "alternate_valid": int(np.sum(labels != 0)),
                    "paired_valid": int(valid.sum()),
                    "fraction_predictions_different": float(changed.sum() / valid.sum()),
                    "tile": tile.id,
                    "model_id": meta["model_id"],
                }
            )
        return out, paths

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = list(pool.map(fit_check, archives))
    records = [row for r, _ in jobs for row in r]
    outputs = [path for _, f in jobs for path in f]
    if len(records) != 4:
        raise ValueError("The two seasonal windows and years must all verify")
    return finish(
        settings,
        root,
        "seasonal",
        inputs,
        outputs,
        {
            "type": "same-year bounded prediction sensitivity",
            "model_retrained": False,
            "final_labels_used": False,
            "results": records,
            "caveat": MAP_LABEL,
        },
    )
