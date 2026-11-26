"""Build proxy-label pools and fixed, nested, spatially isolated sample manifests."""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from scipy.spatial import cKDTree

from ..features.spectral import S2_FEATURES
from ..recovery.audit import spectrum
from ..recovery.common import Study
from ..recovery.evidence import BANDS
from ..recovery.water import sparse_pack
from ..sampling.blocks import block_pixels, centres, pixel_id
from ..sampling.budgets import nested
from ..sampling.inputs import read_json, verify_manifest
from .common import CONFIG, EVIDENCE, PROTOCOL, checked, finish, member, run_dir

CLASSES = (1, 2, 3, 4)
STRATEGIES = ("frozen_dw", "temporal", "spectral_corroborated", "conservative", "exploratory")
QA = (
    "aoi",
    "common_features",
    "eligible",
    "dw_candidate",
    "dw_winner",
    "dw_days",
    "dw_quarters",
    "dw_agreement",
    "dw_margin",
    "dw_probability",
    "dw_homogeneous",
    "dw_exclusion",
    "s2_clear_days",
    *S2_FEATURES,
)
SOURCES = {
    "frozen_dw": "DYNAMIC_WORLD_FROZEN",
    "temporal": "DYNAMIC_WORLD_TEMPORAL",
    "conservative": "DYNAMIC_WORLD_HIGH_CONSISTENCY",
    "exploratory": "DYNAMIC_WORLD_EXPLORATORY",
    "spectral_corroborated": "CROSS_SOURCE_CONSENSUS_DW_SENTINEL",
    "temporal_water_pack": "DYNAMIC_WORLD_TEMPORAL_ALT_WATER_PACK",
}
POINTS = ("year", "pixel_id", "col", "north", "x", "y", "tile_id", "block_id", "split", "label")
ROLE = {
    "train": "AUTO_PROXY_TRAIN",
    "calibration": "AUTO_PROXY_VALIDATION",
    "final": "AUTO_PROXY_TEST",
}


def protocol(settings):
    p = settings.local(CONFIG)
    d = read_json(p)
    if d["protocol"] != PROTOCOL or d["authorization"] != "USER_DIRECTED_AUTOMATED_EXPERIMENT":
        raise ValueError("Missing user-authorized automated protocol")
    return p, d


def label_arrays(q, e, cfg):
    base = np.where(
        (q["eligible"] == 1) & (q["common_features"] == 1), q["dw_candidate"], 0
    ).astype("uint8")
    # Derived class-4 recipes own their acceptance gates. A frozen class-4
    # candidate belongs to the frozen comparator only unless it also passes the recipe.
    fallback = np.where(base == 4, 0, base).astype("uint8")
    eligible = (
        (q["common_features"] == 1)
        & (q["dw_winner"] == 4)
        & (q["dw_days"] >= cfg["minimum_bare_days"])
        & (q["dw_quarters"] >= cfg["minimum_bare_quarters"])
    )
    fraction = e["bare_days"] / np.maximum(1, q["dw_days"])
    q_bare = np.stack([e[f"bare_q{k}"] for k in range(1, 5)])
    out = {"frozen_dw": base}
    for name, r in cfg["bare_rules"].items():
        accepted = (
            eligible
            & (e["annual_bare"] >= r["annual"])
            & (q["dw_margin"] >= r["margin"])
            & (fraction >= r["daily_fraction"])
            & (e["bare_daily_peak"] >= r["daily_peak"])
            & ((q_bare >= r["quarter_threshold"]).sum(0) >= r["quarters_hits"])
        )
        if r["homogeneous"]:
            accepted &= q["dw_homogeneous"] == 1
        out[name] = np.where(accepted, 4, fallback).astype("uint8")
    exposed = (q["NDVI"] < 0.35) & (q["MNDWI"] < -0.04) & (spectrum(q)["bsi"] > 0.02)
    out["spectral_corroborated"] = np.where((out["temporal"] == 4) & exposed, 4, fallback).astype(
        "uint8"
    )
    return {name: out[name] for name in STRATEGIES}


def improve_pack(blocks, seed):
    """Compare a deterministic 1-for-2 exchange against the older greedy packing."""
    initial = sparse_pack(blocks, 5, seed)
    names = sorted(blocks)
    pts = np.concatenate([blocks[b] for b in names], axis=0)
    owners = np.concatenate([[b] * len(blocks[b]) for b in names])
    idx = {tuple(p): i for i, p in enumerate(pts)}
    active = np.zeros(len(pts), dtype=bool)
    active[[idx[tuple(p)] for pack in initial.values() for p in pack]] = True
    near = [
        set(row) - {i}
        for i, row in enumerate(cKDTree(pts).query_ball_point(pts, np.nextafter(5.0, 0.0)))
    ]
    rng = np.random.default_rng(seed)
    for _ in range(12):
        singles = defaultdict(list)
        for ix in rng.permutation(len(pts)):
            if not active[ix]:
                blockers = [i for i in near[ix] if active[i]]
                if not blockers:
                    active[ix] = True
                elif len(blockers) == 1:
                    singles[blockers[0]].append(ix)
        improved = False
        for original, options in singles.items():
            if not active[original]:
                continue
            options = [
                i
                for i in options
                if not active[i] and {j for j in near[i] if active[j]} == {original}
            ]
            chosen = next(
                (
                    (i, j)
                    for k, i in enumerate(options)
                    for j in options[k + 1 :]
                    if j not in near[i]
                ),
                None,
            )
            if chosen:
                active[original] = False
                active[list(chosen)] = True
                improved = True
        if not improved:
            break
    result = {b: pts[active & (owners == b)] for b in names}
    assert sum(map(len, result.values())) >= sum(map(len, initial.values()))
    return result


def analysis_source(study, e_paths, year, tile):
    q = study.phase1.read(year, tile, study.grid, QA)
    with rasterio.open(e_paths[f"{year}_{tile.id}"]) as src:
        if src.transform != tile.transform(study.grid) or src.descriptions != BANDS:
            raise ValueError("Evidence and predictor grid differ")
        e = dict(zip(BANDS, src.read(), strict=True))
    return q, e


def _tiles(study, evidence, cfg, split, out, exclusions):
    paths = {
        Path(row["path"]).stem: study.settings.local(row["path"]) for row in evidence["outputs"]
    }
    retained = defaultdict(list)
    metadata = {}
    outputs = []
    spatial = study.settings.values["spatial"]
    blocks = study.blocks
    for (year, tile_id), _ in sorted(study.phase1.files.items()):
        tile = study.phase1.tiles[tile_id]
        q, e = analysis_source(study, paths, year, tile)
        labs = label_arrays(q, e, cfg)
        include = np.zeros(q["aoi"].shape, dtype=bool)
        for block, i, j, points, dist, keep in block_pixels(
            tile, q["aoi"] == 1, study.grid, blocks, spatial["block_m"], spatial["exclusion_m"]
        ):
            if block.split != split:
                continue
            reject = exclusions[year, tile_id]
            safe = keep.copy()
            if reject:
                safe &= np.array([tuple(p) not in reject for p in points])
            include[i[safe], j[safe]] = True
            for method, matrix in labs.items():
                subset = matrix[i, j]
                for code in np.unique(subset[safe]):
                    if code:
                        retained[year, method, int(code), block.identifier].append(
                            points[safe & (subset == code)]
                        )
            bare = safe & (labs["exploratory"][i, j] == 4)
            for k in np.flatnonzero(bare):
                p = tuple(map(int, points[k]))
                ii, jj = i[k], j[k]
                metadata[year, *p] = {
                    "year": year,
                    "col": p[0],
                    "north": p[1],
                    "tile_id": tile_id,
                    "block_id": block.identifier,
                    "buffer_distance_m": float(dist[k]) if np.isfinite(dist[k]) else None,
                    "annual_bare": float(e["annual_bare"][ii, jj]),
                    "dw_margin": float(q["dw_margin"][ii, jj]),
                    "daily_bare_wins": int(e["bare_days"][ii, jj]),
                    "dw_days": int(q["dw_days"][ii, jj]),
                    "dw_quarters": int(q["dw_quarters"][ii, jj]),
                    "dw_daily_peak": float(e["bare_daily_peak"][ii, jj]),
                    "sentinel_ndvi": float(q["NDVI"][ii, jj]),
                    "sentinel_mndwi": float(q["MNDWI"][ii, jj]),
                    "wc2020_context": int(e["wc2020"][ii, jj]),
                    "wc2021_context": int(e["wc2021"][ii, jj]),
                    **{f"bare_q{i + 1}": float(e[f"bare_q{i + 1}"][ii, jj]) for i in range(4)},
                    **{method: bool(m[ii, jj] == 4) for method, m in labs.items()},
                }
        if include.any():
            f = out / f"pool_{year}_{tile_id}.npz"
            np.savez_compressed(
                f, **{k: np.where(include, m, 0).astype("uint8") for k, m in labs.items()}
            )
            outputs.append(f)
    return {key: np.concatenate(parts) for key, parts in retained.items()}, metadata, outputs


def _pixel_exclusions(study, audit):
    tile_lookup = {(t.west, t.south): t.id for t in study.phase1.tiles.values()}
    size = next(iter(study.phase1.tiles.values())).size_m
    seam = pd.read_csv(member(study.settings, audit, "quarantine.csv"))
    ref = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv", usecols=["x", "y"])
    out = defaultdict(set)
    for year in study.settings.years:
        combined = pd.concat([ref, seam[seam.year == year][["x", "y"]]])
        for x, y in combined.itertuples(index=False, name=None):
            t = tile_lookup[int(x // size) * size, int(y // size) * size]
            out[year, t].add((int(x // 10), int(y // 10)))
    return out


def _draw(settings, study, capacity, split, cfg):
    experiment = settings.values["experiment"]
    methods = (
        (*STRATEGIES, "temporal_water_pack") if split == "train" else (cfg["held_out_target"],)
    )
    seeds = experiment["seeds"] if split == "train" else [experiment["statistics_seed"]]
    targets = experiment["budgets"] if split == "train" else [cfg["held_out_cap_by_class"]]
    packed = []
    counts = []
    feasibility = []
    water = []
    for year in settings.years:
        for method in methods:
            origin = "temporal" if method == "temporal_water_pack" else method
            for code in CLASSES:
                blocks = {
                    b: pts
                    for (y, m, c, b), pts in capacity.items()
                    if (y, m, c) == (year, origin, code)
                }
                counts.append(
                    {
                        "year": year,
                        "method": method,
                        "class_code": code,
                        "candidate_count": sum(map(len, blocks.values())),
                        "candidate_blocks": len(blocks),
                    }
                )
                for seed in seeds:
                    pool = blocks
                    if code == 3 and method == "temporal_water_pack" and blocks:
                        pool = improve_pack(blocks, seed)
                        water.append(
                            {
                                "year": year,
                                "seed": seed,
                                "starting_population": sum(map(len, blocks.values())),
                                "prepacked": sum(map(len, pool.values())),
                            }
                        )
                    selection, rows = nested(pool, targets, 5, seed)
                    for budget, result in rows.items():
                        feasibility.append(
                            {
                                "year": year,
                                "method": method,
                                "class_code": code,
                                "seed": seed,
                                "budget": budget,
                                **result,
                            }
                        )
                    for rank, (block, col, north) in enumerate(selection, 1):
                        x, y = centres([[col, north]], study.grid)[0]
                        tile = f"e{int(x // 5000) * 5000}_n{int(y // 5000) * 5000}_m5000"
                        packed.append(
                            {
                                "year": year,
                                "method": method,
                                "seed": seed,
                                "rank": rank,
                                "label": code,
                                "pixel_id": pixel_id(col, north),
                                "block_id": block,
                                "col": col,
                                "north": north,
                                "x": x,
                                "y": y,
                                "split": split,
                                "tile_id": tile,
                                "label_source": ROLE[split],
                                "recipe_evidence": SOURCES[method]
                                if code == 4
                                else "DYNAMIC_WORLD_FROZEN",
                            }
                        )
    return tuple(pd.DataFrame(r) for r in (packed, counts, feasibility, water))


def design(settings, audit_path, split, freeze_path=None):
    if split not in ROLE:
        raise ValueError("Invalid split")
    if split == "final":
        if not freeze_path:
            raise ValueError(
                "Final proxy labels are locked until every completed model and recipe are frozen"
            )
        checked(settings, freeze_path, "unlock")
    study = Study.load(settings, full_hash=False)
    cfg_path, cfg = protocol(settings)
    audit = checked(settings, audit_path, "audit")
    epath = settings.local(EVIDENCE)
    e = verify_manifest(settings, epath)
    inputs = [
        audit_path,
        cfg_path,
        epath,
        study.split_file,
        *([freeze_path] if freeze_path else []),
    ]
    out = run_dir(settings, "design_" + split, inputs, [Path(__file__)])
    if (out / "manifest.json").exists():
        return out / "manifest.json", checked(settings, out / "manifest.json", "design_" + split)[
            "details"
        ]
    pools, meta, outputs = _tiles(study, e, cfg, split, out, _pixel_exclusions(study, audit))
    packed, counts, feasibility, water = _draw(settings, study, pools, split, cfg)
    if packed.empty or packed.duplicated(["year", "method", "seed", "pixel_id"]).any():
        raise ValueError("No labels or duplicate targets in a draw")
    points = packed[list(POINTS)].drop_duplicates()
    for name, t in [
        ("selections.parquet", packed),
        ("points.parquet", points),
        ("bare_candidate_evidence.parquet", pd.DataFrame(meta.values())),
        ("candidate_support.csv", counts),
        ("feasibility.csv", feasibility),
    ]:
        f = out / name
        if f.suffix == ".parquet":
            t.to_parquet(f, index=False)
        else:
            t.to_csv(f, index=False)
        outputs.append(f)
    if not water.empty:
        p = out / "water_sensitivity.csv"
        water.to_csv(p, index=False)
        outputs.append(p)
    valid = feasibility.groupby(["method", "budget"]).available.all()
    common = {
        method: [int(b) for (m, b), ok in valid.items() if m == method and ok]
        for method in sorted(feasibility.method.unique())
    }
    return finish(
        settings,
        out,
        "design_" + split,
        inputs,
        outputs,
        {
            "split": split,
            "protocol": PROTOCOL,
            "primary": cfg["primary"],
            "candidate_bare_records": len(meta),
            "unique_points": len(points),
            "planned_feasibility_rows": len(feasibility),
            "common_budgets": common,
            "evidence_origin": "frozen DW for classes 1–3 and explicit same-year recipe for class 4",
        },
    )
