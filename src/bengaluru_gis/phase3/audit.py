"""Re-open verified artifacts; recompute raster, spatial and label-source invariants."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol

from ..acquisition.graphs import NODATA, PRODUCT_BANDS
from ..acquisition.grid import tiles_for
from ..provenance import sha256_file
from ..recovery.common import BASELINE, MATCHED, Study
from ..recovery.evidence import ANNUAL, BANDS, frozen_discrepancy, grouped_probabilities
from ..recovery.operations import FROZEN, HISTORY, current_review_state
from ..recovery.validation import _check_sites, _pairs, budget_rows
from ..sampling.inputs import read_json, verify_manifest
from ..sampling.matched import FEATURES, route
from ..validation.raster import _check_grid, pixel_center_mask, validate_arrays
from .common import DISCOVERY, EVIDENCE, SEAM, checked, finish, member, run_dir


def raster_audit(study, evidence):
    names = PRODUCT_BANDS["analysis"]
    meters = study.grid.pixel_m
    expected_tiles = {
        r.id
        for r in tiles_for(
            study.polygon, study.grid, next(iter(study.phase1.tiles.values())).size_m
        )
    }
    if expected_tiles != set(study.phase1.tiles):
        raise ValueError("The tile inventory does not exactly cover the BBMP lattice")
    data = {
        Path(row["path"]).stem: study.settings.local(row["path"]) for row in evidence["outputs"]
    }
    totals = defaultdict(Counter)
    slices = Counter()
    maxima = defaultdict(float)
    seam = []
    for (year, tile_id), file in sorted(study.phase1.files.items()):
        tile = study.phase1.tiles[tile_id]
        inside = pixel_center_mask(study.polygon, tile, study.grid)
        with rasterio.open(file) as src:
            _check_grid(src, tile, study.grid, len(names))
            if (
                src.descriptions != names
                or src.nodata != NODATA
                or src.tags().get("year") != str(year)
                or src.tags().get("tile_id") != tile_id
            ):
                raise ValueError(f"Analysis metadata changed: {file.name}")
            matrix = src.read()
        stats = validate_arrays(matrix, names, inside, study.settings.values["quality"])
        q = dict(zip(names, matrix, strict=True))
        with rasterio.open(data[f"{year}_{tile_id}"]) as src:
            _check_grid(src, tile, study.grid, len(BANDS))
            if src.nodata != NODATA or src.descriptions != BANDS:
                raise ValueError("Evidence raster band lineage changed")
            vectors = src.read()
        if not np.isfinite(vectors).all() or np.any(vectors[:, ~inside] != NODATA):
            raise ValueError("Evidence has nonfinite or outside-boundary values")
        valid = inside & (q["dw_days"] > 0)
        a = vectors[: len(ANNUAL), valid]
        error = float(np.abs(a.sum(0, dtype="float64") - 1).max(initial=0))
        if error > 1e-4 or np.any((a < 0) | (a > 1)):
            raise ValueError("Unexpected native probability normalization")
        groups = grouped_probabilities(a)
        nbad = frozen_discrepancy(groups, q["dw_probability"][valid], q["dw_margin"][valid])
        ix = np.argwhere(valid)[nbad]
        for i, j in ix:
            x, y = tile.transform(study.grid) @ (int(j) + 0.5, int(i) + 0.5)
            seam.append((year, tile_id, int(x), int(y)))
        maxima[year, "vector_residual"] = max(error, maxima[year, "vector_residual"])
        win = inside & (q["dw_winner"] == 4)
        maxima[year, "bare_winner_max"] = max(
            float(q["dw_probability"][win].max(initial=0)), maxima[year, "bare_winner_max"]
        )
        maxima[year, "native_bare_max"] = max(
            float(vectors[ANNUAL.index("annual_bare"), valid].max(initial=0)),
            maxima[year, "native_bare_max"],
        )
        totals[year].update(
            {
                "inside": int(inside.sum()),
                "alpha": stats["alpha_valid"],
                "sentinel": stats["s2_valid"],
                "common": stats["common_features"],
                "annual_bare_winners": int(win.sum()),
                "eligible_built": stats["eligible_by_class"]["1"],
                "eligible_bare": stats["eligible_by_class"]["4"],
            }
        )
        built = q["dw_winner"] == 1
        for flag in (0, 1):
            domain = inside & (built if flag == 1 else np.ones(built.shape, dtype=bool))
            v = np.column_stack(
                [q[n][domain] for n in ("dw_days", "dw_quarters", "s2_clear_days", "dw_exclusion")]
            )
            arrays, counts = np.unique(v.astype("int16"), axis=0, return_counts=True)
            slices.update(
                {(year, flag, *map(int, t)): int(n) for t, n in zip(arrays, counts, strict=True)}
            )
        if meters != 10:
            raise ValueError("Analysis grid resolution drifted")
    records = [
        {
            "year": year,
            "built_winner_only": bool(flag),
            "dw_days": n,
            "dw_quarters": q,
            "s2_clear_days": clear,
            "exclusion": e,
            "pixels": n_pixels,
        }
        for (year, flag, n, q, clear, e), n_pixels in sorted(slices.items())
    ]
    return (
        {
            str(y): dict(c) | {k: v for (yr, k), v in maxima.items() if yr == y}
            for y, c in totals.items()
        },
        pd.DataFrame(records),
        pd.DataFrame(seam, columns=["year", "tile_id", "x", "y"]),
    )


def phase2(settings, study):
    manifest = verify_manifest(settings, settings.local(MATCHED))
    directory = study.baseline_dir
    features = pd.read_parquet(directory / "matched_supported.parquet")
    selected = pd.read_parquet(directory / "nested_samples.parquet")
    dev = pd.read_parquet(directory / "development_proxy.parquet")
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
    order = keys[:2]
    targets = pd.concat([selected[keys], dev[keys]]).drop_duplicates()
    pd.testing.assert_frame_equal(
        targets.sort_values(order).reset_index(drop=True),
        features[keys].sort_values(order).reset_index(drop=True),
    )
    batches = [
        settings.local(r["path"])
        for r in manifest["outputs"]
        if Path(r["path"]).parent.name == "matched_batches" and r["path"].endswith(".parquet")
    ]
    reconstructed = (
        pd.concat([pd.read_parquet(path) for path in batches])
        .sort_values(order)
        .reset_index(drop=True)
    )
    pd.testing.assert_frame_equal(reconstructed, features.sort_values(order).reset_index(drop=True))
    if (
        features.duplicated(order).any()
        or len(batches) != 112
        or len(features) != 26123
        or tuple(features.columns[-77:]) != FEATURES
    ):
        raise ValueError("Matched features or batch layout differ from archive")
    _check_sites(study, selected)
    pairs, _ = _pairs(settings, settings.local(BASELINE), settings.local(MATCHED))
    b = budget_rows(
        settings,
        pd.read_csv(directory / "feasibility.csv"),
        selected,
        pairs,
        ceiling=0,
        approved=False,
    )
    actual = features.copy()
    if not np.array_equal(actual.col * 10 + 5, actual.x) or not np.array_equal(
        actual.north * 10 + 5, actual.y
    ):
        raise ValueError("Matched feature centers moved")
    size = next(iter(study.phase1.tiles.values())).size_m
    actual["route"] = [route(r, study.grid, size) for r in actual.itertuples()]
    for (year, tile_id), rows in actual.groupby(["year", "route"]):
        tile = study.phase1.tiles[tile_id]
        source = study.phase1.read(
            year, tile, study.grid, (*FEATURES[64:], "common_features", "eligible", "dw_candidate")
        )
        pos = rowcol(tile.transform(study.grid), rows.x, rows.y)
        if not np.allclose(
            np.stack([source[k][pos] for k in FEATURES[64:]], axis=1),
            rows[list(FEATURES[64:])],
            atol=1e-5,
            rtol=0,
        ):
            raise ValueError("Matched Sentinel features do not agree with archived rasters")
        if not (
            (source["common_features"][pos] == 1)
            & (source["eligible"][pos] == 1)
            & (source["dw_candidate"][pos] == rows.label.to_numpy())
        ).all():
            raise ValueError("Matched proxy labels do not agree with archived rasters")
    partition = Counter(block.split for block in study.blocks.values())
    if partition != {"train": 128, "calibration": 43, "final": 43}:
        raise ValueError("Unexpected block design")
    ref = pd.read_csv(directory / "reference_frame_PRIVATE.csv")
    if set(features.pixel_id) & set(ref.pixel_id) or ref.role.value_counts().to_dict() != {
        "reserve": 320,
        "primary": 160,
    }:
        raise ValueError("Independent reference identity drift")
    return {
        "matched_rows": len(features),
        "extraction_batches": len(batches),
        "feature_count": len(FEATURES),
        "frozen_budget_combinations": len(b),
        "blocks": dict(partition),
        "minimum_training_spacing_m": float(b.minimum_spacing_m.min()),
    }, b


def verify_discovery(settings, doc, native):
    root = settings.local(doc["details"]["directory"])
    queue = pd.read_csv(root / "review_queue.csv")
    if (
        len(queue) != 5000
        or queue.duplicated(["year", "pixel_id"]).any()
        or len(queue.merge(native, on=["year", "x", "y"]))
    ):
        raise ValueError("Duplicate or quarantined Phase 2A site-year")
    if not (queue.split.eq("train") & queue.state.eq("REAL_DATA_UNREVIEWED")).all():
        raise ValueError("Candidate queue with incorrect lineage or partition")
    capacity = pd.read_csv(root / "expanded_capacity_by_seed.csv")
    if (
        len(capacity) != 400
        or not (capacity.available == capacity.selected.eq(capacity.budget)).all()
    ):
        raise ValueError("Forecast matrix changed")
    counts = Counter()
    for row in doc["outputs"]:
        path = settings.local(row["path"])
        if path.suffix != ".parquet":
            continue
        part = pd.read_parquet(path, columns=["year", "bare_reason_bits", "water_reason_bits"])
        for year, s in part.groupby("year"):
            counts[f"{year}_4"] += int(s.bare_reason_bits.gt(0).sum())
            counts[f"{year}_3"] += int(s.water_reason_bits.gt(0).sum())
    if dict(counts) != doc["details"]["raw_training_leads"]:
        raise ValueError("Candidate inventory counts disagree with published totals")
    return {"queued": len(queue), "capacity_rows": len(capacity), "raw_counts": dict(counts)}


def audit(settings, ee_report=None):
    study = Study.load(settings)
    inputs = [settings.local(name) for name in (*HISTORY, SEAM)]
    checked_history = {
        path.relative_to(settings.root).as_posix(): verify_manifest(settings, path)
        for path in inputs
    }
    frozen = {}
    for name, known in FROZEN:
        path = settings.local(name)
        if sha256_file(path) != known:
            raise ValueError(f"Frozen input changed: {name}")
        frozen[name] = known
        inputs.append(path)
    state = current_review_state(settings)
    inputs.extend([*study.inputs, *([ee_report] if ee_report else [])])
    root = run_dir(settings, "audit", inputs, [Path(__file__)], state)
    if (root / "manifest.json").exists():
        return root / "manifest.json", checked(settings, root / "manifest.json", "audit")["details"]
    evidence = checked_history[EVIDENCE]
    phase1, strata, seam = raster_audit(study, evidence)
    baseline_seam = verify_manifest(settings, settings.local(SEAM))
    expected = pd.read_csv(member(settings, baseline_seam, "quarantine.csv"))[
        list(seam.columns)
    ].astype(seam.dtypes.to_dict())
    pd.testing.assert_frame_equal(
        seam.sort_values(list(seam.columns)).reset_index(drop=True),
        expected.sort_values(list(seam.columns)).reset_index(drop=True),
    )
    p2, budgets = phase2(settings, study)
    p2a = verify_discovery(settings, checked_history[DISCOVERY], seam)
    files = []
    for name, data in [
        ("eligibility_strata.csv", strata),
        ("frozen_budget_verification.csv", budgets),
        ("quarantine.csv", seam),
    ]:
        path = root / name
        data.to_csv(path, index=False)
        files.append(path)
    cloud = {}
    if ee_report:
        report = read_json(ee_report)
        cloud = {
            "stage": report["stage"],
            "status": report["status"],
            "sha256": sha256_file(ee_report),
            "details": report["details"].get("server_verified"),
        }
        if cloud["status"] != "PASSED":
            raise ValueError("An authenticated catalog verification is required")
    details = {
        "boundary_area_km2": study.polygon.area / 1e6,
        "frozen_sha256": frozen,
        "phase1_rasters": len(study.phase1.files),
        "phase1": phase1,
        "phase2": p2,
        "phase2a": p2a,
        "quarantine_by_year": {str(k): int(v) for k, v in seam.year.value_counts().items()},
        "catalog_check": cloud,
        "local_review_state": state,
        "historical_manifests": {str(p): len(m["outputs"]) for p, m in checked_history.items()},
    }
    return finish(settings, root, "audit", inputs, files, details)
