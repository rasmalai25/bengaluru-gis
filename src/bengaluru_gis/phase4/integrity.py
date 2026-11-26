"""Verify the frozen Phase 3 map lineage and replay its spatial coverage before analysis."""

import re
from contextlib import ExitStack
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.windows import Window

from ..classification.models import FAMILIES as PREDICTOR_BANDS
from ..classification.models import load_model
from ..phase3.common import MAP_LABEL
from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from ..validation.raster import pixel_center_mask
from .common import FAMILIES, YEARS, finish, linked, run_dir, verify

P3 = "data/interim/phase3"
ARCHIVE = {
    "report": f"{P3}/report_0afe86ebd8dde38e/manifest.json",
    "models": f"{P3}/models_7bdfe76d409880ba/manifest.json",
    "evaluate_final": f"{P3}/evaluate_final_81ce502b28159edf/manifest.json",
    "maps": f"{P3}/maps_7b9e16d6c2916129/manifest.json",
    "mosaics": f"{P3}/mosaics_c37b12102a17a696/manifest.json",
}
IDS = {
    (2019, "alphaearth"): "ecf9c105f7b1f6c08f091964",
    (2019, "sentinel"): "01181eb1c449dcba1374c8cc",
    (2024, "alphaearth"): "2cea528b0316e87c36c84348",
    (2024, "sentinel"): "805ebc416a1a254bc555b571",
}
EXPECTED = {
    (2019, "alphaearth"): 7115983,
    (2019, "sentinel"): 7115063,
    (2024, "alphaearth"): 7115983,
    (2024, "sentinel"): 7113879,
}
DISAGREEMENT = {2019: 1696979, 2024: 1641917}
PHASE35 = re.compile(r"phase[\s_.-]*3[\s_.-]*5(?:\b|_)", flags=re.I)


def audit_state(docs):
    """A purported completion must be explicit, checksum-bearing, and free of relevant blockers."""
    if not docs:
        return "PENDING"
    for report in docs:
        details = report.get("details", {})
        if (
            report.get("status") in {"FAILED", "BLOCKED"}
            or details.get("material_unresolved_defect")
            or details.get("blocking_requirements")
        ):
            return "BLOCKED"
    if all(
        r.get("status") == "PASSED"
        and r.get("details", {}).get("phase4_impacts_resolved") is True
        and "inputs" in r
        and "outputs" in r
        for r in docs
    ):
        return "PASSED"
    return "PENDING"


def phase35(settings):
    paths = []
    docs = []
    for directory in ("data/interim", "outputs/provenance", "outputs/reports", "docs"):
        root = settings.local(directory)
        for path in root.rglob("*.json"):
            relative = path.relative_to(root)
            if path.name not in {"manifest.json", "audit.json"} and not PHASE35.search(path.stem):
                continue
            if not PHASE35.search(relative.as_posix()):
                continue
            report = read_json(path)
            if PHASE35.search(report.get("stage", "")) or PHASE35.search(path.stem):
                docs.append(
                    verify_manifest(settings, path)
                    if {"inputs", "outputs"} <= set(report)
                    else report
                )
                paths.append(path)
    return audit_state(docs), sorted(set(paths))


def geometry(study):
    tiles = study.phase1.tiles.values()
    west, south = min(t.bounds[0] for t in tiles), min(t.bounds[1] for t in tiles)
    east, north = max(t.bounds[2] for t in tiles), max(t.bounds[3] for t in tiles)
    m = study.grid.pixel_m
    transform = Affine(m, 0, west, 0, -m, north)
    return transform, ((north - south) // m, (east - west) // m)


def tile_window(study, tile, transform):
    m = study.grid.pixel_m
    return Window(
        int((tile.west - transform.c) // m),
        int((transform.f - tile.bounds[3]) // m),
        tile.size_m // m,
        tile.size_m // m,
    )


def same_grid(src, transform, shape, nodata, dtype):
    if (
        src.crs is None
        or src.crs.to_epsg() != 32643
        or src.transform != transform
        or src.shape != shape
        or src.count != 1
        or src.nodata != nodata
        or src.dtypes != (dtype,)
    ):
        raise ValueError(f"Unexpected CRS, affine, shape or nodata in {src.name}")


def _model(meta, model, year, family):
    if (
        meta["model_id"] != IDS[year, family]
        or meta["classifier"] != "rf"
        or meta["budget"] != 100
        or meta["seed"] != 11
        or meta["year"] != year
        or meta["family"] != family
        or meta["label_strategy"] != "temporal"
        or meta["label_provenance"] != "AUTO_PROXY_TRAIN"
        or tuple(meta["bands"]) != PREDICTOR_BANDS[family]
        or (model.n_estimators, model.max_features, model.min_samples_leaf, model.random_state)
        != (500, "sqrt", 2, 11)
        or tuple(model.classes_) != (1, 2, 3, 4)
    ):
        raise ValueError(f"Wrong model or mapping configuration for {year} {family}")


def _linked(report, path, key="inputs"):
    return sha256_file(path) in {r["sha256"] for r in report[key]}


def source_gate(settings):
    status, phase35_inputs = phase35(settings)
    if status == "BLOCKED":
        raise ValueError("Phase 3.5 reported a blocking or unresolved dependency")
    source = {name: settings.local(path) for name, path in ARCHIVE.items()}
    docs = {name: verify_manifest(settings, path) for name, path in source.items()}
    for name, d in docs.items():
        if d["status"] != "PASSED" or d["stage"] != f"phase3.{name}":
            raise ValueError(f"Unexpected Phase 3 manifest {name}")
    if (
        not all(
            _linked(docs["report"], source[n])
            for n in ("models", "evaluate_final", "maps", "mosaics")
        )
        or not _linked(docs["maps"], source["models"])
        or not _linked(docs["mosaics"], source["maps"])
        or not _linked(docs["evaluate_final"], source["models"])
        or docs["report"]["details"]["protocol"] != "bbmp_auto_proxy_v1"
        or not docs["maps"]["details"]["ran_citywide"]
    ):
        raise ValueError("Frozen map, model, evaluation, and readiness lineage differs")
    study = Study.load(settings, full_hash=True)
    index = linked(settings, docs["mosaics"], "layer_index.json")
    layers = {}
    mosaic_hashmap = {row["path"]: row["sha256"] for row in docs["mosaics"]["outputs"]}
    for row in read_json(index)["products"]:
        key = (row["year"], row["family"], row["role"])
        if row["path"] not in mosaic_hashmap or key in layers:
            raise ValueError("Mosaic is unregistered or repeated")
        layers[key] = row
    needed = {(y, f, k) for y, f, k in product(YEARS, FAMILIES, ("class", "confidence"))} | {
        (y, "paired", "disagreement") for y in YEARS
    }
    if set(layers) != needed:
        raise ValueError("An expected GIS product is missing or aliased")
    models = pd.read_csv(linked(settings, docs["models"], "model_index.csv"))
    models = models[
        (models.budget == 100)
        & (models.seed == 11)
        & (models.method == "temporal")
        & (models.classifier == "rf")
    ]
    registry = {}
    parents = {}
    cities = {}
    inputs = list(source.values()) + [index, *study.inputs] + phase35_inputs
    assert len(models) == 4
    for record in models.itertuples(index=False):
        year, family = int(record.year), record.family
        meta = settings.local(record.metadata)
        job = settings.local(record.model)
        model, info = load_model(meta.parent)
        _model(info, model, year, family)
        if info["automatic_protocol_sha256"] != sha256_file(
            settings.local("configs/phase3_auto_proxy_v1.json")
        ):
            raise ValueError("Model was not trained under the frozen automated-label protocol")
        possible = [
            settings.local(r["path"])
            for r in docs["maps"]["outputs"]
            if r["path"].endswith("/city_manifest.json")
            and Path(r["path"]).parent.name == f"{year}_{family}"
        ]
        if len(possible) != 1:
            raise ValueError("Missing family/year tile lineage")
        city = verify_manifest(settings, possible[0])
        if (
            city["status"] != "PASSED"
            or city["details"]["model_id"] != info["model_id"]
            or not city["details"]["full_area"]
            or city["details"]["verified"] != 45
            or not _linked(city, meta)
            or not _linked(city, job)
        ):
            raise ValueError("Citywide tiles are from another model or incomplete")
        cities[year, family] = city
        parents[year, family] = {
            Path(r["path"]).name: settings.local(r["path"]) for r in city["outputs"]
        }
        registry[f"{year}_{family}"] = {
            "metadata": record.metadata,
            "model": record.model,
            "model_id": info["model_id"],
            "sha256": sha256_file(job),
            "city_manifest": possible[0].relative_to(settings.root).as_posix(),
        }
        inputs.extend([meta, job, possible[0]])
    for row in layers.values():
        inputs.append(settings.local(row["path"]))
    report_audit = next(
        settings.local(r["path"]) for r in docs["report"]["inputs"] if "/phase3/audit_" in r["path"]
    )
    audit = verify_manifest(settings, report_audit)
    seam = linked(settings, audit, "quarantine.csv")
    inputs.extend([report_audit, seam, settings.local("configs/phase3_auto_proxy_v1.json")])
    root = run_dir(settings, "integrity", inputs, [Path(__file__)])
    existing = root / "manifest.json"
    if existing.is_file():
        verify(settings, existing, "integrity")
        return existing
    transform, shape = geometry(study)
    mask_totals = dict.fromkeys(IDS, 0)
    codes = {k: set() for k in IDS}
    discord = dict.fromkeys(YEARS, 0)
    from hashlib import sha256

    masks = {k: sha256() for k in IDS}
    outside_count = 0
    with ExitStack() as s:
        opened = {
            key: s.enter_context(rasterio.open(settings.local(row["path"])))
            for key, row in layers.items()
        }
        for (year, fam, role), src in opened.items():
            nodata, dtype = {
                "class": (0, "uint8"),
                "confidence": (-9999, "float32"),
                "disagreement": (255, "uint8"),
            }[role]
            same_grid(src, transform, shape, nodata, dtype)
            tag = src.tags()
            if (
                tag.get("validation_status") != MAP_LABEL
                or tag.get("year") != str(year)
                or tag.get("family") != fam
                or tag.get("role") != role
                or tag.get("map_manifest_sha256") != sha256_file(source["maps"])
            ):
                raise ValueError("Mosaic tags and registered lineage do not agree")
        # Validate uncovered mosaic rectangles as well as all Phase 1 tiles.
        length = next(iter(study.phase1.tiles.values())).size_m
        for y in range(int(transform.f) - length, int(transform.f) - shape[0] * 10 - 1, -length):
            for x in range(int(transform.c), int(transform.c) + shape[1] * 10, length):
                if any(t.west == x and t.south == y for t in study.phase1.tiles.values()):
                    continue
                w = Window(
                    (x - transform.c) // 10,
                    (transform.f - y - length) // 10,
                    length // 10,
                    length // 10,
                )
                if any(np.any(src.read(1, window=w) != src.nodata) for src in opened.values()):
                    raise ValueError("Mosaic has valid pixels in a missing source tile")
                outside_count += int(w.height * w.width)
        for tile in sorted(study.phase1.tiles.values(), key=lambda t: t.id):
            w = tile_window(study, tile, transform)
            aoi = pixel_center_mask(study.polygon, tile, study.grid)
            for year in YEARS:
                qa = study.phase1.read(year, tile, study.grid, ("aoi", "alpha_valid", "s2_valid"))
                if not np.array_equal(aoi, qa["aoi"] == 1):
                    raise ValueError("Frozen boundary raster differs")
                family_values = []
                for fam, flag in (("alphaearth", "alpha_valid"), ("sentinel", "s2_valid")):
                    rr = opened[year, fam, "class"].read(1, window=w)
                    sc = opened[year, fam, "confidence"].read(1, window=w)
                    good = rr != 0
                    if (
                        not np.array_equal(good, qa[flag] == 1)
                        or not np.array_equal(good, sc != -9999)
                        or np.any(good & ~aoi)
                        or not np.isfinite(sc).all()
                        or np.any((sc[good] < 0.25) | (sc[good] > 1))
                    ):
                        raise ValueError("Mosaic coverage, score range, or boundary drift")
                    for role, arr, nodata, dtype in (
                        ("class", rr, 0, "uint8"),
                        ("confidence", sc, -9999, "float32"),
                    ):
                        with rasterio.open(
                            parents[year, fam][f"{tile.id}_{role}.tif"]
                        ) as source_tile:
                            same_grid(
                                source_tile,
                                tile.transform(study.grid),
                                tile.shape(study.grid),
                                nodata,
                                dtype,
                            )
                            if (
                                source_tile.tags().get("model_id") != IDS[year, fam]
                                or source_tile.tags().get("year") != str(year)
                                or not np.array_equal(source_tile.read(1), arr)
                            ):
                                raise ValueError(
                                    "Assembled mosaic differs from the source-model tile"
                                )
                    mask_totals[year, fam] += int(good.sum())
                    codes[year, fam].update(map(int, np.unique(rr[good])))
                    masks[year, fam].update(np.packbits(good, bitorder="little").tobytes())
                    family_values.append(rr)
                left, right = family_values
                paired = (left > 0) & (right > 0)
                diff = (left != right) & paired
                discord[year] += int(diff.sum())
                observed = opened[year, "paired", "disagreement"].read(1, window=w)
                if not np.array_equal(observed, np.where(paired, diff, 255)):
                    raise ValueError(
                        "Within-year disagreement reference differs from recomputation"
                    )
    if (
        mask_totals != EXPECTED
        or discord != DISAGREEMENT
        or any(v != {1, 2, 3, 4} for v in codes.values())
    ):
        raise ValueError(
            "Coverage, disagreements, or observed four-class domain differs from the frozen report"
        )
    root.mkdir(parents=True, exist_ok=True)
    return finish(
        settings,
        root,
        "integrity",
        inputs,
        [],
        {
            "PHASE3_5_STATUS": status,
            "PHASE4_PROVISIONAL_EXECUTION": "AUTHORIZED" if status == "PENDING" else "RECONCILED",
            "protocol": "bbmp_auto_proxy_v1",
            "model": "rf",
            "budget": 100,
            "seed": 11,
            "strategy": "temporal",
            "mosaic_shape": list(shape),
            "affine": list(transform)[:6],
            "crs": "EPSG:32643",
            "boundary_area_km2": study.polygon.area / 1e6,
            "vector_omitted_tile_centers": outside_count,
            "layers": [row | {"sha256": mosaic_hashmap[row["path"]]} for row in layers.values()],
            "registry": registry,
            "within_year_disagreement": {str(k): v for k, v in discord.items()},
            "exact_coverage": {f"{y}_{f}": n for (y, f), n in mask_totals.items()},
            "valid_mask_bit_sha256": {f"{y}_{f}": h.hexdigest() for (y, f), h in masks.items()},
            "quarantine": seam.relative_to(settings.root).as_posix(),
            "checks": [
                "phase3 stage and lineage",
                "phase3.5 artifact scan",
                "four actual mapping models",
                "mosaic hashes",
                "exact CRS affine and dimensions",
                "decoded mosaics equal their 180 tiles",
                "Phase 1 validity and boundary masks",
                "class codes and score bounds",
                "coverage counts",
                "recomputed within-year disagreement",
            ],
        },
    )


def validate_source(settings, path):
    report = verify(settings, path, "integrity")
    state, paths = phase35(settings)
    registered = {row["path"] for row in report["inputs"] if PHASE35.search(row["path"])}
    if state != report["details"]["PHASE3_5_STATUS"] or registered != {
        p.relative_to(settings.root).as_posix() for p in paths
    }:
        raise ValueError("Phase 3.5 dependencies changed; the inherited Phase 4 run is stale")
    return report
