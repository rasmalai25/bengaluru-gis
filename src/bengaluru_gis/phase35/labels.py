"""Rebuild class-4 support directly from the frozen aligned imagery and enrollment geometry."""

from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol
from scipy.spatial import cKDTree

from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from .common import demand, file, inputs, record, stage_dir, tables

ROLES = ("train", "calibration", "final")
RAW_NAMES = (
    "aoi",
    "common_features",
    "eligible",
    "dw_candidate",
    "dw_winner",
    "dw_margin",
    "dw_homogeneous",
    "dw_days",
    "dw_quarters",
    "NDVI",
    "NDBI",
    "MNDWI",
    "B11",
    "B4",
    "B8",
    "B2",
    "s2_clear_days",
)
MAPPED = {10: 2, 20: 2, 30: 2, 40: 2, 50: 1, 60: 4, 80: 3}
WC_CODES = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare or sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}


def worldcover_group(code):
    return MAPPED.get(int(code), 0)


def context_status(code):
    if code in (0, -9999):
        return "NO_DATA"
    demand(code in WC_CODES, f"Unexpected WorldCover native code {code}")
    return "COMPARABLE" if code in MAPPED else "UNMAPPED_CLASS"


def context_year(year):
    return {2019: 2020, 2024: 2021}[year]


def bare_checks(q, e, cfg, rule):
    """Independent conjunctive implementation of the registered threshold rule."""
    dates = q["dw_days"]
    quarters = np.array([e[f"bare_q{n}"] for n in (1, 2, 3, 4)])
    criteria = {
        "winner": q["dw_winner"] == 4,
        "common": q["common_features"] == 1,
        "annual": e["annual_bare"] >= rule["annual"],
        "margin": q["dw_margin"] >= rule["margin"],
        "share": e["bare_days"] >= dates * rule["daily_fraction"],
        "dates": dates >= cfg["minimum_bare_days"],
        "quarters": q["dw_quarters"] >= cfg["minimum_bare_quarters"],
        "quarter_hits": np.count_nonzero(quarters >= rule["quarter_threshold"], axis=0)
        >= rule["quarters_hits"],
        "peak": e["bare_daily_peak"] >= rule["daily_peak"],
    }
    if rule["homogeneous"]:
        criteria["homogeneity"] = q["dw_homogeneous"] == 1
    return criteria


def geographic_support(tile, study, aoi):
    """Compute exact point-to-other-partition rectangle distance independently of the draw."""
    height, width = aoi.shape
    yy, xx = np.indices(aoi.shape)
    xx = tile.west + 10 * xx + 5
    yy = tile.bounds[3] - 10 * yy - 5
    block_x, block_y = xx // 2000, yy // 2000
    role = np.full((height, width), -1, np.int8)
    tags = np.full((height, width), "", dtype="U16")
    for bx, by in set(zip(block_x[aoi], block_y[aoi], strict=True)):
        block = study.blocks[int(bx), int(by)]
        part = (block_x == bx) & (block_y == by) & aoi
        x, y = xx[part], yy[part]
        nearby = [
            b
            for (i, j), b in study.blocks.items()
            if abs(i - bx) <= 1 and abs(j - by) <= 1 and b.split != block.split
        ]
        ok = np.ones(x.shape, bool)
        for b in nearby:
            west, south, east, north = b.bounds
            dx = np.maximum(west - x, x - east).clip(min=0)
            dy = np.maximum(south - y, y - north).clip(min=0)
            ok &= (dx * dx + dy * dy) > 250**2
        u, v = np.where(part)
        role[u[ok], v[ok]] = ROLES.index(block.split)
        tags[u[ok], v[ok]] = block.identifier
    return role, tags


def _exclusions(study, quarantine):
    # Only coordinate membership is used. The private comparison archive is never exported.
    ref = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv", usecols=["x", "y"])
    by = {}
    for year in study.settings.years:
        seam = quarantine[quarantine.year.eq(year)][["x", "y"]]
        by[year] = set(ref.itertuples(index=False, name=None)) | set(
            seam.itertuples(index=False, name=None)
        )
    return by


def spatial_audit(study, frames, selected, exclusions):
    split_rows, spacing = [], []
    counts = Counter(b.split for b in study.blocks.values())
    demand(
        counts == {"train": 128, "calibration": 43, "final": 43},
        "Unexpected frozen block allocation",
    )
    for role, frame in frames.items():
        demand(
            frame.split.eq(role).all() and not frame.duplicated(["year", "pixel_id"]).any(),
            "Wrong or repeated split point",
        )
        demand(
            all(
                study.blocks[int(x // 2000), int(y // 2000)].identifier == z
                and study.blocks[int(x // 2000), int(y // 2000)].split == role
                and pid == f"p{int(x // 10)}_{int(y // 10)}"
                and x % 10 == y % 10 == 5
                and (x, y) not in exclusions[year]
                for year, x, y, z, pid in frame[
                    ["year", "x", "y", "block_id", "pixel_id"]
                ].itertuples(index=False, name=None)
            ),
            "Wrong block, pixel ID, or seam/reference exclusion",
        )
        minimum = 10000.0
        for key, draw in selected[role].groupby(["year", "method", "seed", "label"]):
            demand(
                np.array_equal(np.sort(draw["rank"]), np.arange(1, len(draw) + 1)),
                "Non-nested ranks",
            )
            if len(draw) > 1:
                distance = float(
                    cKDTree(draw[["x", "y"]]).query(draw[["x", "y"]], k=2)[0][:, 1].min()
                )
                demand(distance >= 50, "Draw violates within-class spacing")
                minimum = min(minimum, distance)
                spacing.append(
                    dict(zip(("year", "method", "seed", "label"), key, strict=True))
                    | {"partition": role, "centers": len(draw), "minimum_m": distance}
                )
        split_rows.append(
            {
                "partition": role,
                "frozen_blocks": counts[role],
                "chosen_blocks": frame.block_id.nunique(),
                "site_years": len(frame),
                "within_class_spacing_m": minimum,
                "quarantine_or_reference_intersections": 0,
            }
        )
    distances = {}
    for a, b in combinations(ROLES, 2):
        aa, bb = frames[a], frames[b]
        demand(not set(aa.pixel_id) & set(bb.pixel_id), "Coordinates leak across splits")
        meters = float(cKDTree(aa[["x", "y"]]).query(bb[["x", "y"]])[0].min())
        demand(meters > 500, "Insufficient train/evaluation separation")
        distances[f"{a}_to_{b}"] = meters
    return split_rows, spacing, distances


def _arrays(cfg, q, e):
    base = np.where((q["eligible"] == 1) & (q["common_features"] == 1), q["dw_candidate"], 0)
    fallback = np.where(base == 4, 0, base)
    truth = {"frozen_dw": base}
    checks = {}
    for name, rule in cfg["bare_rules"].items():
        terms = bare_checks(q, e, cfg, rule)
        checks[name] = terms
        truth[name] = np.where(np.logical_and.reduce(list(terms.values())), 4, fallback)
    top = q["B11"] + q["B4"] - q["B8"] - q["B2"]
    bottom = q["B11"] + q["B4"] + q["B8"] + q["B2"]
    bsi = np.divide(top, bottom, out=np.full_like(top, np.nan), where=bottom > 1e-6)
    truth["spectral_corroborated"] = np.where(
        (truth["temporal"] == 4) & (q["NDVI"] < 0.35) & (q["MNDWI"] < -0.04) & (bsi > 0.02),
        4,
        fallback,
    )
    return truth, checks, bsi


def _tiles(settings, study, designs, evidence, frames, selected, exclusions, cfg):
    factor = {
        (role, (int(y), t)): f
        for role, frame in selected.items()
        for (y, t), f in frame.groupby(["year", "tile_id"])
    }
    holdout = {(y, t): f for (y, t), f in frames["final"].groupby(["year", "tile_id"])}
    archives = {
        (role, Path(r["path"]).stem): r
        for role, doc in designs.items()
        for r in doc["outputs"]
        if r["path"].endswith(".npz")
    }
    sources = {
        Path(row["path"]).stem: row for row in evidence["outputs"] if row["path"].endswith(".tif")
    }
    kept, block_counts, sensitivity, world, tiles = Counter(), Counter(), Counter(), [], []
    candidates = []
    track = []
    for year, tile_id in sorted(study.phase1.files):
        tile = study.phase1.tiles[tile_id]
        q = study.phase1.read(year, tile, study.grid, RAW_NAMES)
        p = settings.local(sources[f"{year}_{tile_id}"]["path"])
        demand(
            sha256_file(p) == sources[f"{year}_{tile_id}"]["sha256"], "Probability evidence changed"
        )
        with rasterio.open(p) as raster:
            demand(
                raster.transform == tile.transform(study.grid)
                and raster.crs.to_epsg() == 32643
                and raster.nodata == -9999,
                "Dynamic World and WorldCover evidence grid differs",
            )
            e = dict(zip(raster.descriptions, raster.read(), strict=True))
        track.append(p)
        truth, checks, bsi = _arrays(cfg, q, e)
        domain, blocks = geographic_support(tile, study, q["aoi"] == 1)
        w, s, east, north = tile.bounds
        for x, y in exclusions[year]:
            if w <= x < east and s <= y < north:
                i, j = rowcol(tile.transform(study.grid), x, y)
                domain[i, j] = -1
        bare = q["dw_winner"] == 4
        homogeneous = np.lib.stride_tricks.sliding_window_view(bare, (3, 3)).all(axis=(2, 3))
        complete = np.lib.stride_tricks.sliding_window_view(q["aoi"] == 1, (3, 3)).all(axis=(2, 3))
        local = complete & (truth["temporal"][1:-1, 1:-1] == 4) & (domain[1:-1, 1:-1] >= 0)
        # Ignore known quarantined source columns, whose unrepaired neighborhood is retained in the frozen QA.
        demand(
            (~local | homogeneous).all(),
            "A complete frozen neighborhood violates the class-4 winner rule",
        )
        for rid, role in enumerate(ROLES):
            use = domain == rid
            source = archives.get((role, f"pool_{year}_{tile_id}"))
            if source:
                archived = settings.local(source["path"])
                demand(sha256_file(archived) == source["sha256"], "Packed pool artifact drift")
                with np.load(archived, allow_pickle=False) as saved:
                    for meth, actual in truth.items():
                        demand(
                            np.array_equal(saved[meth], np.where(use, actual, 0)),
                            f"{role}/{year}/{tile_id}/{meth} geometry or label mismatch",
                        )
            else:
                demand(not use.any(), "Missing archive for a supported split tile")
            current = factor.get((role, (year, tile_id)))
            if current is not None:
                i, j = rowcol(tile.transform(study.grid), current.x, current.y)
                demand(np.all(domain[i, j] == rid), "Chosen point is outside spatial supports")
                for method, frame in current.groupby("method"):
                    i, j = rowcol(tile.transform(study.grid), frame.x, frame.y)
                    field = "temporal" if method == "temporal_water_pack" else method
                    demand(
                        np.array_equal(truth[field][i, j], frame.label),
                        "Chosen target differs from independent recipe",
                    )
            if role == "train":
                for method, actual in truth.items():
                    values, counts = np.unique(blocks[use & (actual == 4)], return_counts=True)
                    for block, n in zip(values, counts, strict=True):
                        block_counts[year, method, str(block)] += int(n)
                    kept[year, method] += int(counts.sum())
                crit = checks["temporal"]
                z = use & np.logical_and.reduce(list(crit.values()))
                bypass = use & (truth["frozen_dw"] == 4) & ~z
                sensitivity[year, "existing_frozen_bare_bypasses"] = sensitivity[
                    year, "existing_frozen_bare_bypasses"
                ] + int(bypass.sum())
                for rule in crit:
                    dropped = np.logical_and.reduce(
                        [value for name, value in crit.items() if name != rule]
                    )
                    sensitivity[year, "without_" + rule] += int((use & dropped).sum())
                exploratory = use & (truth["exploratory"] == 4)
                for i, j in zip(*np.where(exploratory), strict=True):
                    candidates.append(
                        {
                            "year": year,
                            "col": w // 10 + int(j),
                            "north": north // 10 - int(i) - 1,
                            "block_id": str(blocks[i, j]),
                            "primary": bool(z[i, j]),
                            "spectral_corroborated": bool(
                                truth["spectral_corroborated"][i, j] == 4
                            ),
                            "conservative": bool(truth["conservative"][i, j] == 4),
                            "annual_bare": float(e["annual_bare"][i, j]),
                            "margin": float(q["dw_margin"][i, j]),
                            "winning_date_share": float(e["bare_days"][i, j] / q["dw_days"][i, j]),
                            "ndvi": float(q["NDVI"][i, j]),
                            "bsi": float(bsi[i, j]),
                        }
                    )
        tiles.append(
            {
                "year": year,
                "tile_id": tile_id,
                "independently_checked_neighborhoods": int(local.sum()),
                "archived_spatially_ineligible_or_quarantined": int(
                    ((q["aoi"] == 1) & (domain < 0)).sum()
                ),
            }
        )
        if (year, tile_id) not in holdout:
            continue
        frame = holdout[year, tile_id]
        ii, jj = rowcol(tile.transform(study.grid), frame.x, frame.y)
        wells = context_year(year)
        for row, i, j in zip(frame.itertuples(), ii, jj, strict=True):
            wc = int(e[f"wc{wells}"][i, j])
            record = {
                "year": year,
                "pixel_id": row.pixel_id,
                "block_id": row.block_id,
                "x": row.x,
                "y": row.y,
                "target": row.label,
                "worldcover_year": wells,
                "worldcover_version": "v100" if wells == 2020 else "v200",
                "worldcover_code": wc,
                "worldcover_class": WC_CODES.get(wc, "No data"),
                "worldcover_group": worldcover_group(wc),
                "comparison_status": context_status(wc),
                "context_agreement": row.label == worldcover_group(wc),
                "dw_winner": int(q["dw_winner"][i, j]),
                "dw_margin": float(q["dw_margin"][i, j]),
                "dw_days": int(q["dw_days"][i, j]),
                "dw_quarters": int(q["dw_quarters"][i, j]),
                "bare_win_days": int(e["bare_days"][i, j]),
                "bare_peak": float(e["bare_daily_peak"][i, j]),
                "sentinel_ndvi": float(q["NDVI"][i, j]),
                "sentinel_ndbi": float(q["NDBI"][i, j]),
                "sentinel_mndwi": float(q["MNDWI"][i, j]),
                "sentinel_bsi": float(bsi[i, j]),
                "sentinel_clear_days": int(q["s2_clear_days"][i, j]),
            }
            record.update(
                {n: float(v[i, j]) for n, v in e.items() if n.startswith(("annual_", "bare_q"))}
            )
            world.append(record)
    return (
        kept,
        block_counts,
        sensitivity,
        pd.DataFrame(candidates),
        pd.DataFrame(world),
        pd.DataFrame(tiles),
        track,
    )


def analyze(settings):
    docs = inputs(settings)
    source = [docs["phase3.design_" + name][0] for name in ROLES]
    designs = {name: docs["phase3.design_" + name][1] for name in ROLES}
    ep, ev = docs["phase3.evaluate_final"]
    auditp, audit = docs["phase3.audit"]
    evidence_path = next(
        settings.local(r["path"]) for r in designs["train"]["inputs"] if "/evidence_" in r["path"]
    )
    evidence = verify_manifest(settings, evidence_path)
    cfg_path = settings.local("configs/phase3_auto_proxy_v1.json")
    source.extend([ep, auditp, evidence_path, cfg_path])
    root = stage_dir(settings, "labels", source, Path(__file__))
    if (root / "manifest.json").is_file():
        verify_manifest(settings, root / "manifest.json")
        return root / "manifest.json"
    study = Study.load(settings, full_hash=False)
    quarantine = pd.read_csv(file(settings, audit, "quarantine.csv"))
    demand(
        len(quarantine) == 948 and not quarantine.duplicated(["year", "x", "y"]).any(),
        "Invalid quarantine",
    )
    exclusions = _exclusions(study, quarantine)
    frames = {
        role: pd.read_parquet(file(settings, d, "points.parquet")) for role, d in designs.items()
    }
    selected = {
        role: pd.read_parquet(file(settings, d, "selections.parquet"))
        for role, d in designs.items()
    }
    splits, spacing, distances = spatial_audit(study, frames, selected, exclusions)
    cfg = read_json(cfg_path)
    kept, blocks, sensitivity, candidates, world, tiles, remote_frozen = _tiles(
        settings, study, designs, evidence, frames, selected, exclusions, cfg
    )
    registered = pd.read_csv(file(settings, designs["train"], "candidate_support.csv"))
    only = registered[registered.class_code.eq(4)].copy()
    for r in only.itertuples():
        meth = "temporal" if r.method == "temporal_water_pack" else r.method
        n_blocks = sum(y == r.year and m == meth for y, m, b in blocks)
        demand(
            r.candidate_count == kept[r.year, meth] and n_blocks == r.candidate_blocks,
            "Recomputed candidate support differs",
        )
    archived = pd.read_parquet(file(settings, designs["train"], "bare_candidate_evidence.parquet"))
    join = ["year", "col", "north", "block_id"]
    a = archived.merge(candidates, on=join, validate="one_to_one", suffixes=("_archive", ""))
    demand(
        len(a) == len(archived) == len(candidates) and a.temporal.eq(a.primary).all(),
        "Candidate audit membership changed",
    )
    columns = [
        "year",
        "worldcover_year",
        "pixel_id",
        "target",
        "worldcover_code",
        "worldcover_group",
        "context_agreement",
    ]
    legacy = pd.read_csv(file(settings, ev, "worldcover_context.csv"))
    demand(
        world[columns]
        .sort_values(["year", "pixel_id"])
        .reset_index(drop=True)
        .equals(legacy[columns].sort_values(["year", "pixel_id"]).reset_index(drop=True)),
        "Archived WorldCover codes or the legacy denominator changed",
    )
    world["mapped_only_agreement"] = world.context_agreement.where(
        world.comparison_status.eq("COMPARABLE"), pd.NA
    )
    world["land_cover_resolved"] = False
    summary = (
        world.assign(
            comparable=world.comparison_status.eq("COMPARABLE"),
            unmapped=world.comparison_status.eq("UNMAPPED_CLASS"),
            nodata=world.comparison_status.eq("NO_DATA"),
        )
        .groupby(["year", "worldcover_year", "target"], as_index=False)
        .agg(
            all_targets=("pixel_id", "size"),
            matches=("context_agreement", "sum"),
            mapped_only=("comparable", "sum"),
            unmapped=("unmapped", "sum"),
            nodata=("nodata", "sum"),
        )
    )
    summary["legacy_fraction"] = summary.matches / summary.all_targets
    summary["comparable_fraction"] = summary.matches / summary.mapped_only
    focus = world.query("year == 2024 and target == 4").copy()
    demand(len(focus) == 28, "2024 field frame was not reproduced")
    feasibility = pd.read_csv(file(settings, designs["train"], "feasibility.csv"))
    source.extend(
        [study.split_file, study.baseline_dir / "reference_frame_PRIVATE.csv", *remote_frozen]
    )
    out = tables(
        root,
        class4_support=only,
        class4_spatial_blocks=pd.DataFrame(
            [
                {"year": y, "method": m, "block_id": b, "candidates": n}
                for (y, m, b), n in sorted(blocks.items())
            ]
        ),
        threshold_sensitivity=pd.DataFrame(
            [{"year": y, "condition": k, "count": n} for (y, k), n in sorted(sensitivity.items())]
        ),
        class4_feasibility=feasibility.query("class_code == 4"),
        frozen_partitions=pd.DataFrame(splits),
        spacing_by_group=pd.DataFrame(spacing),
        worldcover_summary=summary,
        worldcover_sites_all=world,
        worldcover_2024_bare_sites=focus,
        checked_tiles=tiles,
        candidate_audit_sample=candidates.groupby("year").sample(n=25, random_state=3703),
    )
    return record(
        settings,
        root,
        "labels",
        source,
        out,
        {
            "coordinates": sum(len(t) for t in frames.values()),
            "minimum_between_split_distance_m": distances,
            "quarantined_site_years": len(quarantine),
            "tile_years": len(tiles),
            "frozen_blocks": len(study.blocks),
            "winner_rule_recomputed": True,
            "worldcover_2024_bare_locations": len(focus),
            "input_worldcover_assets": evidence["details"]["ancillary"],
            "corrected_fallback": "Frozen class 4 remains in the frozen comparator. Derived recipes require their own rules.",
            "no_data_and_unmapped_are_distinct": True,
        },
    )
