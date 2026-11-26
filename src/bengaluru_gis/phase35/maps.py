"""Read actual endpoint maps and independently reconcile the Phase 4 products."""

from collections import Counter
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.windows import Window

from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from .common import FAMILIES, demand, file, inputs, record, stage_dir, tables

IDS = {
    (2019, "alphaearth"): "ecf9c105f7b1f6c08f091964",
    (2019, "sentinel"): "01181eb1c449dcba1374c8cc",
    (2024, "alphaearth"): "2cea528b0316e87c36c84348",
    (2024, "sentinel"): "805ebc416a1a254bc555b571",
}
KEYS = list(IDS)


def register(doc, path, settings):
    relative = path.relative_to(settings.root).as_posix()
    entries = [r for r in doc["inputs"] if r["path"] == relative]
    demand(
        len(entries) == 1 and entries[0]["sha256"] == sha256_file(path),
        f"Broken persisted parent lineage: {relative}",
    )


def grid(ds, affine, shape, nodata, dtype):
    return (
        ds.crs.to_epsg() == 32643
        and ds.transform == affine
        and (ds.height, ds.width) == shape
        and ds.count == 1
        and ds.nodata == nodata
        and ds.dtypes == (dtype,)
    )


def events(a19, s19, a24, s24):
    """Explicit old/new boolean definition independent of Phase 4's emitters."""
    c = (a19 != 0) & (s19 != 0) & (a24 != 0) & (s24 != 0)
    out = {}
    for f, triple in (("alphaearth", (a19, a24)), ("sentinel", (s19, s24))):
        a, b = triple
        out[f + "_gain"] = c & (a > 1) & (b == 1)
        out[f + "_loss"] = c & (a == 1) & (b > 1)
    return c, out


def _preflight(settings, docs):
    phase4path, p4 = docs["phase4.dependency"]
    verify_manifest(settings, phase4path)
    changed = docs["phase4.change"][0]
    register(p4, changed, settings)
    verified = docs["phase4.verification"][0]
    demand(
        p4["details"]["stages"]["verification"] == verified.relative_to(settings.root).as_posix(),
        "Phase 4 recorded a different QA run",
    )
    declare = docs["phase3.report"][1]
    for stage in ("models", "evaluate_final", "maps", "mosaics"):
        register(declare, docs["phase3." + stage][0], settings)
    model_path, models = docs["phase3.models"]
    unlockpath, unlock = docs["phase3.unlock"]
    evpath, ev = docs["phase3.evaluate_final"]
    calibrationpath, cal = docs["phase3.evaluate_calibration"]
    for d, p in (
        (unlock, model_path),
        (unlock, calibrationpath),
        (cal, model_path),
        (ev, unlockpath),
        (docs["phase3.design_final"][1], unlockpath),
        (docs["phase3.maps"][1], model_path),
        (docs["phase3.mosaics"][1], docs["phase3.maps"][0]),
    ):
        register(d, p, settings)
    demand(
        not unlock["details"]["final_outcomes_used_for_recipe_selection"]
        and unlock["details"]["models_frozen_sha256"] == sha256_file(model_path)
        and unlock["details"]["map_selection"]
        == dict(classifier="rf", budget=100, method="temporal", seed=11)
        and not models["details"]["final_targets_loaded"]
        and not any("final" in r["path"] for d in (models, cal, unlock) for r in d["inputs"]),
        "Observed post-holdout model or strategy influence",
    )
    return [
        phase4path,
        changed,
        verified,
        docs["phase3.report"][0],
        model_path,
        unlockpath,
        evpath,
        calibrationpath,
    ]


def _decode(settings, study, mosaics, city, change):
    index = read_json(file(settings, mosaics, "layer_index.json"))["products"]
    names = {(r["year"], r["family"], r["role"]): settings.local(r["path"]) for r in index}
    proxies = {r["path"]: r["sha256"] for r in mosaics["outputs"]}
    demand(len(names) == len(index) == 10, "Expected ten unique original mosaics")
    north = max(t.bounds[3] for t in study.phase1.tiles.values())
    east = max(t.bounds[2] for t in study.phase1.tiles.values())
    west = min(t.west for t in study.phase1.tiles.values())
    south = min(t.south for t in study.phase1.tiles.values())
    affine = Affine(10, 0, west, 0, -10, north)
    shape = ((north - south) // 10, (east - west) // 10)
    registry = {}
    for y, f in KEYS:
        rows = [
            settings.local(r["path"])
            for r in city["outputs"]
            if r["path"].endswith("city_manifest.json")
            and Path(r["path"]).parent.name == f"{y}_{f}"
        ]
        demand(len(rows) == 1, "Missing original 45-tile city lineage")
        desc = verify_manifest(settings, rows[0])
        demand(
            desc["details"]["model_id"] == IDS[y, f] and desc["details"]["verified"] == 45,
            "Wrong original citywide model",
        )
        registry[y, f] = {Path(r["path"]).name: settings.local(r["path"]) for r in desc["outputs"]}
    city_disagreement = {
        Path(r["path"]).parent.name + "_" + Path(r["path"]).stem: settings.local(r["path"])
        for r in city["outputs"]
        if "/disagreement_" in r["path"] and r["path"].endswith(".tif")
    }
    stats = Counter()
    matrices = {f: np.zeros((4, 4), np.int64) for f in FAMILIES}
    agreement = Counter()
    samples = []
    with ExitStack() as stack:
        opened = {k: stack.enter_context(rasterio.open(v)) for k, v in names.items()}
        for (y, f, r), ds in opened.items():
            role = {
                "class": (0, "uint8"),
                "confidence": (-9999, "float32"),
                "disagreement": (255, "uint8"),
            }[r]
            name = names[y, f, r].relative_to(settings.root).as_posix()
            demand(
                grid(ds, affine, shape, *role) and sha256_file(names[y, f, r]) == proxies[name],
                "Original mosaic metadata or hash drift",
            )
            tags = ds.tags()
            demand(
                tags.get("map_manifest_sha256") == mosaics["inputs"][0]["sha256"]
                and tags.get("year") == str(y)
                and tags.get("family") == f
                and tags.get("role") == r,
                "Mosaic lineage tag drift",
            )
        phase4_names = [
            "mask_C",
            "alphaearth_transition",
            "sentinel_transition",
            "gain_agreement",
            "loss_agreement",
        ]
        p4 = {
            k: stack.enter_context(rasterio.open(file(settings, change, k + ".tif")))
            for k in phase4_names
        }
        for k, ds in p4.items():
            demand(
                grid(ds, affine, shape, 255 if k == "mask_C" else 0, "uint8"),
                "Phase 4 alignment drift",
            )
        positions = {
            (int((t.west - west) / 10), int((north - t.bounds[3]) / 10)): t
            for t in study.phase1.tiles.values()
        }
        for yy in range(0, shape[0], 500):
            for xx in range(0, shape[1], 500):
                window = Window(xx, yy, 500, 500)
                tile = positions.get((xx, yy))
                labels = []
                for year, f in KEYS:
                    lc = opened[year, f, "class"].read(1, window=window)
                    score = opened[year, f, "confidence"].read(1, window=window)
                    if tile:
                        field = "alpha_valid" if f == "alphaearth" else "s2_valid"
                        valid = study.phase1.read(year, tile, study.grid, (field,))[field] == 1
                        for key, array, role in (
                            ("class", lc, (0, "uint8")),
                            ("confidence", score, (-9999, "float32")),
                        ):
                            with rasterio.open(registry[year, f][f"{tile.id}_{key}.tif"]) as ds:
                                demand(
                                    grid(ds, tile.transform(study.grid), lc.shape, *role)
                                    and ds.tags()["model_id"] == IDS[year, f]
                                    and np.array_equal(ds.read(1), array),
                                    "Tile-to-mosaic disagreement",
                                )
                    else:
                        valid = np.zeros(lc.shape, bool)
                    demand(
                        np.isin(lc, [0, 1, 2, 3, 4]).all()
                        and np.array_equal(lc > 0, valid)
                        and np.array_equal(score != -9999, valid)
                        and np.isfinite(score).all()
                        and ((score[valid] >= 0) & (score[valid] <= 1)).all(),
                        "Phase 3 feature support or scores differ",
                    )
                    stats[year, f] += int(valid.sum())
                    labels.append(lc)
                for year, a, b in ((2019, *labels[:2]), (2024, *labels[2:])):
                    selected = (a != 0) & (b != 0)
                    different = selected & (a != b)
                    stats[year, "pair"] += int(selected.sum())
                    stats[year, "disagreement"] += int(different.sum())
                    got = np.where(selected, different, 255)
                    demand(
                        np.array_equal(
                            got, opened[year, "paired", "disagreement"].read(1, window=window)
                        ),
                        "Within-year comparison mosaic does not match endpoint maps",
                    )
                    if tile:
                        with rasterio.open(
                            city_disagreement[f"disagreement_{year}_{tile.id}"]
                        ) as ds:
                            demand(
                                np.array_equal(got, ds.read(1)),
                                "Within-year comparison tile does not match endpoint maps",
                            )
                c, result = events(*labels)
                demand(
                    np.array_equal(p4["mask_C"].read(1, window=window) == 1, c),
                    "Phase 4 common support differs",
                )
                stats["common"] += int(c.sum())
                for f, (a, b) in zip(
                    FAMILIES, ((labels[0], labels[2]), (labels[1], labels[3])), strict=True
                ):
                    src = p4[f + "_transition"].read(1, window=window)
                    own = (a != 0) & (b != 0)
                    demand(
                        np.array_equal(np.where(own, 10 * a + b, 0), src),
                        "Phase 4 transition coding differs",
                    )
                    for i in range(1, 5):
                        for j in range(1, 5):
                            matrices[f][i - 1, j - 1] += int((c & (a == i) & (b == j)).sum())
                for name in ("gain", "loss"):
                    a = result["alphaearth_" + name]
                    b = result["sentinel_" + name]
                    agree = p4[name + "_agreement"].read(1, window=window)
                    for code, mask in ((1, c & ~a & ~b), (2, a & b), (3, a & ~b), (4, b & ~a)):
                        demand(
                            np.array_equal(agree == code, mask),
                            "Phase 4 paired event coding differs",
                        )
                        agreement[name, code] += int(mask.sum())
                    demand(np.array_equal(agree == 0, ~c), "Phase 4 paired event nodata differs")
                    for f, e in zip(FAMILIES, (a, b), strict=True):
                        stats[f, name] += int(e.sum())
                if tile and c.any():
                    i, j = np.transpose(np.where(c))[int(c.sum()) // 2]
                    x, y = opened[2019, "alphaearth", "class"].xy(yy + int(i), xx + int(j))
                    samples.append(
                        dict(
                            tile=tile.id,
                            x=x,
                            y=y,
                            ae19=int(labels[0][i, j]),
                            s219=int(labels[1][i, j]),
                            ae24=int(labels[2][i, j]),
                            s224=int(labels[3][i, j]),
                        )
                    )
    return names, stats, matrices, agreement, pd.DataFrame(samples)


def analyze(settings):
    docs = inputs(settings)
    source = _preflight(settings, docs)
    mp, mosaics = docs["phase3.mosaics"]
    cp, city = docs["phase3.maps"]
    change = docs["phase4.change"][1]
    source.extend([mp, cp])
    root = stage_dir(settings, "maps", source, Path(__file__))
    old = root / "manifest.json"
    if old.is_file():
        verify_manifest(settings, old)
        return old
    study = Study.load(settings, full_hash=True)
    names, stats, matrices, agreement, sample = _decode(settings, study, mosaics, city, change)
    stored = (
        pd.read_csv(file(settings, change, "built_up.csv"))
        .query("population == 'common'")
        .set_index("family")
    )
    audit = []
    for y, f in KEYS:
        r = next(
            x
            for x in read_json(file(settings, mosaics, "layer_index.json"))["products"]
            if (x["year"], x["family"], x["role"]) == (y, f, "class")
        )
        audit.append(
            {
                "year": y,
                "family": f,
                "model_id": IDS[y, f],
                "support": stats[y, f],
                "mosaic_sha256": sha256_file(names[y, f, "class"]),
                "path": r["path"],
                "paired_pixel_support": stats[y, "pair"],
                "differing_predictions": stats[y, "disagreement"],
            }
        )
    outcomes = []
    for f in FAMILIES:
        mat = matrices[f]
        demand(
            mat.sum() == stats["common"]
            and mat.tolist() == change["details"]["matrices"][f + "_common"],
            "Phase 4 archived count matrix differs",
        )
        base = stored.loc[f]
        gain, loss = int(mat[1:, 0].sum()), int(mat[0, 1:].sum())
        demand(
            gain == base.gain_pixels == stats[f, "gain"]
            and loss == base.loss_pixels == stats[f, "loss"]
            and gain - loss == base.net_pixels
            and np.allclose(
                [gain, loss, gain - loss],
                np.array([base.gain_km2, base.loss_km2, base.net_km2]) * 10000,
                rtol=0,
                atol=1e-7,
            ),
            "Phase 4 archived gain/loss table differs",
        )
        outcomes.append(
            {
                "family": f,
                "common_pixels": stats["common"],
                "gain_pixels": gain,
                "loss_pixels": loss,
                "net_pixels": gain - loss,
                "gain_km2": gain / 10000,
                "loss_km2": loss / 10000,
                "net_km2": (gain - loss) / 10000,
            }
        )
    both = []
    for e in ("gain", "loss"):
        i = agreement[e, 2]
        u = i + agreement[e, 3] + agreement[e, 4]
        values = {
            "event": e,
            "intersection": i,
            "union": u,
            "iou": i / u if u else None,
            "dice": 2 * i / (i + u) if u else None,
            "alphaearth_only": agreement[e, 3],
            "sentinel_only": agreement[e, 4],
        }
        for k, v in values.items():
            if k != "event":
                demand(v == change["details"]["events"][e][k], f"Paired {e} {k} differs")
        both.append(values)
    demand(
        [stats[y, "disagreement"] for y in (2019, 2024)] == [1696979, 1641917],
        "Claimed disagreement differs",
    )
    rows = pd.DataFrame(
        [
            {"family": f, "old": i + 1, "new": j + 1, "pixel_count": int(v)}
            for f, t in matrices.items()
            for (i, j), v in np.ndenumerate(t)
        ]
    )
    out = tables(
        root,
        endpoint_maps=pd.DataFrame(audit),
        phase4_recomputed=pd.DataFrame(outcomes),
        phase4_recomputed_paired=pd.DataFrame(both),
        phase4_recomputed_matrices=rows,
        raster_sample=sample,
    )
    return record(
        settings,
        root,
        "maps",
        source,
        out,
        {
            "matched_population": stats["common"],
            "checked_phase3_mosaics": len(names),
            "checked_phase3_product_tiles": 4 * len(study.phase1.tiles),
            "phase4_raw_results_reproduced": True,
            "no_new_exports": True,
            "code_unchanged_since_phase4": True,
            "preserved_phase4_sha256": sha256_file(
                settings.local("Phase4_Complete_Verification.md")
            ),
        },
    )
