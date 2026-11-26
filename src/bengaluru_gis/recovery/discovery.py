"""Multi-source lead inventory, spatial prioritization and hypothetical capacity."""

from collections import defaultdict
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely.ops import transform

from ..features.spectral import S2_FEATURES
from ..provenance import make_manifest, write_json
from ..sampling.blocks import block_pixels, centres, pixel_id
from ..sampling.budgets import nested
from ..sampling.inputs import verify_manifest
from .audit import QA, spectrum
from .common import Study
from .evidence import ANNUAL, BANDS, NODATA, QUARTER, frozen_discrepancy, grouped_probabilities

BARE = (
    "annual_bare_winner",
    "annual_bare_runner",
    "daily_bare_peak",
    "seasonal_bare_support",
    "bare_vegetation_alternation",
    "built_bare_ambiguity",
    "sentinel_soil_signature",
    "worldcover_bare_context",
)
WATER = (
    "annual_water_top_two",
    "daily_water_peak",
    "sentinel_water_signature",
    "worldcover_water_context",
)
FIELDS = {4: BARE, 3: WATER}
FAMILY_MASKS = {
    4: {"Dynamic World": 63, "Sentinel-2": 64, "ESA WorldCover": 128},
    3: {"Dynamic World": 3, "Sentinel-2": 4, "ESA WorldCover": 8},
}
QUEUE_QUOTAS = [50, 100, 200, 300, 500, 750, 1000, 1250]
STRATEGY = "multi_source_dated_dual_review_v2"


def _flags(flags):
    return sum(mask.astype("uint16") * (1 << i) for i, mask in enumerate(flags))


def evidence_flags(d, e):
    groups = grouped_probabilities([e[name] for name in ANNUAL])
    ranks = np.argsort(-groups, axis=0, kind="stable")
    winner, runner = ranks[0] + 1, ranks[1] + 1
    p = {name: e[f"annual_{name}"] for name in ("bare", "water")}
    sb = spectrum(d)
    ndre = np.divide(
        d["B8A"] - d["B5"],
        d["B8A"] + d["B5"],
        out=np.full_like(d["B8A"], np.nan),
        where=d["B8A"] + d["B5"] > 1e-6,
    )
    soil = (
        (d["NDVI"] < 0.28)
        & (d["MNDWI"] < -0.045)
        & (sb["bsi"] > 0.05)
        & (sb["brightness"] >= 0.075)
        & (d["B11"] >= 0.12)
        & (ndre < 0.30)
    )
    seasonal = np.stack([e[f"bare_q{i}"] for i in range(1, 5)])
    ambiguous = (((winner == 1) & (runner == 4)) | ((winner == 4) & (runner == 1))) & (
        d["dw_margin"] <= 0.18
    )
    bare = _flags(
        (
            winner == 4,
            (runner == 4) & (p["bare"] >= 0.14),
            e["bare_daily_peak"] >= 0.52,
            (seasonal.max(0) >= 0.40) & ((seasonal >= 0.22).sum(0) >= 2),
            (e["bare_days"] >= 2) & (e["vegetation_days"] >= 2) & (p["bare"] >= 0.12),
            ambiguous,
            soil,
            (e["wc2020"] == 60) | (e["wc2021"] == 60),
        )
    )
    water = _flags(
        (
            ((winner == 3) | (runner == 3)) & (p["water"] >= 0.20),
            e["water_daily_peak"] >= 0.55,
            (d["MNDWI"] > 0.12) & (d["NDVI"] < 0.35) & (d["B11"] < 0.10),
            ((e["wc2020"] == 80) | (e["wc2021"] == 80))
            & ((p["water"] >= 0.15) | (e["water_daily_peak"] >= 0.40)),
        )
    )
    valid = (e["annual_bare"] != NODATA) & (d["common_features"] == 1)
    bare[~valid] = water[~valid] = 0
    flags = {
        "built_bare_ambiguity": ambiguous,
        "bright_impervious_risk": (d["NDBI"] > 0.08)
        & (sb["brightness"] > 0.12)
        & ((winner == 1) | (e["wc2020"] == 50) | (e["wc2021"] == 50)),
        "dry_or_alternating_vegetation": (e["vegetation_days"] >= 2) & (d["NDVI"] > 0.18),
        "wet_margin_or_shadow_risk": ((runner == 3) | (winner == 3) | (d["MNDWI"] > 0.01))
        & (p["water"] < 0.55),
        "limited_clear_support": (d["s2_clear_days"] < 5) | (d["dw_quarters"] < 3),
    }
    return {4: bare, 3: water}, winner, runner, {**sb, "ndre": ndre}, flags


def order_pool(points, mask, score, label):
    """Cycle evidence combinations inside each block, sorting scores and IDs within tiers."""
    tier = sum(
        ((mask & bits) != 0).astype("int16") << i
        for i, bits in enumerate(FAMILY_MASKS[label].values())
    )
    buckets = []
    for k in sorted(set(tier)):
        ids = np.flatnonzero(tier == k)
        order = np.lexsort((points[ids, 1], points[ids, 0], -score[ids]))
        buckets.append(ids[order])
    if not len(points):
        return points
    # Interleave tier ranks deterministically without privileging one model.
    levels = np.concatenate([np.arange(len(bucket)) for bucket in buckets])
    ordered = np.concatenate(buckets)[np.argsort(levels, kind="stable")]
    return points[ordered]


def _manifest(settings, path):
    item = verify_manifest(settings, path)
    if item["status"] != "PASSED":
        raise ValueError(f"Incomplete prerequisite {path}")
    return item


def _inventory(study, evidence, root, reference_ids):
    preserved = defaultdict(list)
    source_rows, manifests, histograms = [], [], defaultdict(lambda: np.zeros(50, dtype="int64"))
    evidence_files = {
        Path(item["path"]).stem: study.settings.local(item["path"]) for item in evidence["outputs"]
    }
    spatial = study.settings.values["spatial"]
    for year in study.settings.years:
        for tile in study.phase1.tiles.values():
            d = study.phase1.read(year, tile, study.grid, (*QA, *S2_FEATURES))
            with rasterio.open(evidence_files[f"{year}_{tile.id}"]) as src:
                if src.transform != tile.transform(study.grid) or src.descriptions != BANDS:
                    raise ValueError("Evidence tile does not align to frozen analysis")
                e = dict(zip(BANDS, src.read(), strict=True))
            reasons, winner, runner, derivative, flags = evidence_flags(d, e)
            comparable = (d["aoi"] == 1) & (e["annual_bare"] != NODATA)
            disagreement = np.zeros(comparable.shape, dtype=bool)
            expected = evidence["details"]["frozen_score_seam_pixels"][str(year)].get(tile.id, 0)
            if expected:
                disagreement[comparable] = frozen_discrepancy(
                    grouped_probabilities([e[k][comparable] for k in ANNUAL]),
                    d["dw_probability"][comparable],
                    d["dw_margin"][comparable],
                )
                if int(disagreement.sum()) != expected:
                    raise ValueError("Evidence seam validation count changed")
            parts = []
            for b, iy, ix, pixels, _, keep in block_pixels(
                tile,
                d["aoi"] == 1,
                study.grid,
                study.blocks,
                spatial["block_m"],
                spatial["exclusion_m"],
            ):
                if b.split == "train":
                    mask = keep & (d["eligible"][iy, ix] == 1) & (d["dw_candidate"][iy, ix] == 3)
                    if mask.any():
                        preserved[year, b.identifier].append(pixels[mask])
                available = d["common_features"][iy, ix] == 1
                for code in np.unique(winner[iy[available], ix[available]]):
                    position = available & (winner[iy, ix] == code)
                    for field in (
                        "annual_bare",
                        "annual_water",
                        "bare_daily_peak",
                        "water_daily_peak",
                        *QUARTER,
                    ):
                        histograms[year, b.quadrant, int(code), field] += np.histogram(
                            e[field][iy[position], ix[position]], bins=np.linspace(0, 1.00001, 51)
                        )[0]
                base = (
                    available
                    & ~disagreement[iy, ix]
                    & (d["eligible"][iy, ix] != 1)
                    & keep
                    & (b.split == "train")
                )
                for label, arr in reasons.items():
                    bits = arr[iy, ix]
                    for family, flag in FAMILY_MASKS[label].items():
                        source_rows.append(
                            {
                                "year": year,
                                "target_class": label,
                                "block": b.identifier,
                                "quadrant": b.quadrant,
                                "split": b.split,
                                "family": family,
                                "all_valid_leads": int((bits & flag != 0).sum()),
                                "safe_training_leads": int((base & (bits & flag != 0)).sum()),
                            }
                        )
                ask = base & ((reasons[4][iy, ix] > 0) | (reasons[3][iy, ix] > 0))
                if not ask.any():
                    continue
                yi, xi = iy[ask], ix[ask]
                keys = [pixel_id(x, y) for x, y in pixels[ask]]
                record = pd.DataFrame(
                    {
                        "year": year,
                        "tile_id": tile.id,
                        "block_id": b.identifier,
                        "quadrant": b.quadrant,
                        "split": "train",
                        "buffer_pass": True,
                        "paired_features": True,
                        "pixel_id": keys,
                        "col": pixels[ask, 0],
                        "north": pixels[ask, 1],
                        "bare_reason_bits": reasons[4][yi, xi],
                        "water_reason_bits": reasons[3][yi, xi],
                        "winner": winner[yi, xi],
                        "runner": runner[yi, xi],
                        **{
                            k: d[k][yi, xi]
                            for k in (
                                *S2_FEATURES,
                                "dw_probability",
                                "dw_margin",
                                "dw_agreement",
                                "dw_days",
                                "dw_quarters",
                                "dw_exclusion",
                                "s2_clear_days",
                            )
                        },
                        **{k: arr[yi, xi] for k, arr in {**e, **derivative, **flags}.items()},
                    }
                )
                parts.append(record[~record.pixel_id.isin(reference_ids)])
            if parts:
                shard = root / f"leads_{year}_{tile.id}.parquet"
                pd.concat(parts, ignore_index=True).to_parquet(shard, index=False)
                manifests.append(shard)
    dist = [
        {"year": y, "quadrant": q, "winner": c, "field": k, "bin": i, "pixels": int(count)}
        for (y, q, c, k), values in histograms.items()
        for i, count in enumerate(values)
    ]
    originals = {key: np.concatenate(parts) for key, parts in preserved.items()}
    return manifests, pd.DataFrame(source_rows), pd.DataFrame(dist), originals


def _queue(shards, settings, grid, originals):
    pool_fields = [
        "year",
        "block_id",
        "col",
        "north",
        "bare_reason_bits",
        "water_reason_bits",
        "annual_bare",
        "annual_water",
        "bare_daily_peak",
        "water_daily_peak",
        "dw_agreement",
        "s2_clear_days",
    ]
    inventory = pd.concat(
        [pd.read_parquet(p, columns=pool_fields) for p in shards], ignore_index=True
    )
    if inventory.duplicated(["year", "col", "north"]).any():
        raise ValueError("Raw inventory has overlapping year and pixel keys")
    picks, counts, capacities = [], {}, []
    seeds = settings.values["experiment"]["seeds"]
    budgets = settings.values["experiment"]["budgets"]
    for year, part in inventory.groupby("year", sort=True):
        used = set()
        for label in (4, 3):
            name = "bare" if label == 4 else "water"
            mask_key = f"{name}_reason_bits"
            subset = part[part[mask_key] > 0]
            counts[f"{year}_{label}"] = int(len(subset))
            if used:
                keys = pd.MultiIndex.from_frame(subset[["col", "north"]])
                subset = subset[~keys.isin(used)]
            pools = {}
            for b, group in subset.groupby("block_id", sort=True):
                s = (
                    0.5 * group[f"annual_{name}"]
                    + 0.3 * group[f"{name}_daily_peak"]
                    + 0.1 * group.dw_agreement
                    + 0.1 * np.minimum(group.s2_clear_days, 10) / 10
                )
                pools[b] = order_pool(
                    group[["col", "north"]].to_numpy(),
                    group[mask_key].to_numpy(),
                    s.to_numpy(),
                    label,
                )
            chosen, _ = nested(pools, QUEUE_QUOTAS, 5, 703, priority=True)
            locations = defaultdict(list)
            for j, (b, x, y) in enumerate(chosen, 1):
                picks.append(
                    {
                        "year": year,
                        "block_id": b,
                        "col": x,
                        "north": y,
                        "target_class": label,
                        "review_rank": j,
                        "queue_tier": "primary" if j <= 1000 else "alternate",
                    }
                )
                used.add((x, y))
                locations[b].append((x, y))
            pack = {b: np.asarray(v, dtype="int32") for b, v in locations.items()}
            frozen = {b: v for (yr, b), v in originals.items() if yr == year} if label == 3 else {}
            combined = {
                b: np.concatenate(
                    [part for part in (pack.get(b), frozen.get(b)) if part is not None]
                )
                for b in sorted(pack.keys() | frozen.keys())
            }
            for seed in seeds:
                for scenario, group in (
                    ("review_queue_only", pack),
                    ("all_queued_hypothetically_approved_plus_baseline", combined),
                ):
                    _, checks = nested(group, budgets, 5, seed)
                    capacities.extend(
                        {
                            "year": year,
                            "target_class": label,
                            "seed": seed,
                            "budget": n,
                            "scenario": scenario,
                            "unverified": True,
                            **row,
                        }
                        for n, row in checks.items()
                    )
    del inventory
    index = pd.DataFrame(picks)
    columns = ["year", "block_id", "col", "north"]
    selected = []
    for path in shards:
        part = pd.read_parquet(path)
        rows = index.merge(part, on=columns, validate="one_to_one")
        if len(rows):
            selected.append(rows)
    queue = pd.concat(selected, ignore_index=True).sort_values(
        ["year", "target_class", "review_rank"]
    )
    if len(queue) != len(index) or queue.duplicated(["year", "pixel_id"]).any():
        raise ValueError("Review queue could not reproduce unique source rows")
    queue[["x", "y"]] = centres(queue[["col", "north"]], grid)
    queue["pixel_side_m"] = grid.pixel_m
    converter = Transformer.from_crs(grid.crs, 4326, always_xy=True)
    queue["lon"], queue["lat"] = converter.transform(queue.x.to_numpy(), queue.y.to_numpy())
    queue["review_id"] = [f"p2a_{r.year}_{r.pixel_id}" for r in queue.itertuples()]
    queue["state"] = "REAL_DATA_UNREVIEWED"
    queue["evidence_gap"] = "Dated independent imagery and two human interpretations required"
    queue["retrieval_reasons"] = [
        "|".join(
            name
            for i, name in enumerate(FIELDS[r.target_class])
            if int(r.bare_reason_bits if r.target_class == 4 else r.water_reason_bits) & (1 << i)
        )
        for r in queue.itertuples()
    ]
    queue["viewer_url"] = [
        f"https://earth.google.com/web/search/{r.lat:.8f},{r.lon:.8f}" for r in queue.itertuples()
    ]
    return queue, counts, pd.DataFrame(capacities)


def discover(settings, evidence_path, forensic_path):
    study = Study.load(settings)
    evidence = _manifest(settings, evidence_path)
    _manifest(settings, forensic_path)
    root = study.location("discovery", [Path(__file__), evidence_path, forensic_path])
    report = root / "manifest.json"
    if report.is_file():
        return report, verify_manifest(settings, report)["details"]
    frame = pd.read_csv(study.baseline_dir / "reference_frame_PRIVATE.csv")
    shards, density, hist, originals = _inventory(study, evidence, root, set(frame.pixel_id))
    queue, counts, capacity = _queue(shards, settings, study.grid, originals)
    summaries = (
        queue.groupby(["year", "target_class"])
        .agg(unreviewed_sites=("review_id", "size"), blocks=("block_id", "nunique"))
        .reset_index()
    )
    scenarios = []
    for row in summaries.itertuples():
        for budget in settings.values["experiment"]["budgets"]:
            for rate in (0.25, 0.50, 0.75, 1.0):
                needed = ceil(budget / rate)
                scenarios.append(
                    {
                        "year": row.year,
                        "target_class": row.target_class,
                        "label_budget": budget,
                        "hypothetical_acceptance": rate,
                        "review_sites_required": needed,
                        "queue_size": row.unreviewed_sites,
                        "count_sufficient_only": needed <= row.unreviewed_sites,
                    }
                )
    tables = {
        "review_queue.csv": queue,
        "expanded_capacity_by_seed.csv": capacity,
        "candidate_density_by_source.csv": density.groupby(
            ["year", "target_class", "block", "quadrant", "split", "family"], as_index=False
        ).sum(),
        "seasonal_probability_histograms.csv": hist,
        "hypothetical_acceptance.csv": pd.DataFrame(scenarios),
        "queue_by_block.csv": queue.groupby(
            ["year", "target_class", "block_id", "quadrant", "retrieval_reasons"]
        )
        .size()
        .rename("sites")
        .reset_index(),
        "queue_by_source.csv": pd.DataFrame(
            [
                {
                    "year": row.year,
                    "target_class": row.target_class,
                    "block_id": row.block_id,
                    "family": family,
                }
                for row in queue.itertuples()
                for family, bits in FAMILY_MASKS[row.target_class].items()
                if bits & (row.bare_reason_bits if row.target_class == 4 else row.water_reason_bits)
            ]
        )
        .value_counts()
        .rename("sites")
        .reset_index(),
        "confusion_risk_in_queue.csv": queue.groupby(["year", "target_class"])[
            [
                "built_bare_ambiguity",
                "bright_impervious_risk",
                "dry_or_alternating_vegetation",
                "wet_margin_or_shadow_risk",
                "limited_clear_support",
            ]
        ]
        .sum()
        .reset_index(),
    }
    paths = []
    for name, table in tables.items():
        path = root / name
        table.to_csv(path, index=False)
        paths.append(path)
    to_wgs = Transformer.from_crs(study.grid.crs, 4326, always_xy=True).transform
    half = study.grid.pixel_m / 2
    footprint = root / "unreviewed_footprints.geojson"
    write_json(
        footprint,
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": mapping(
                        transform(to_wgs, box(r.x - half, r.y - half, r.x + half, r.y + half))
                    ),
                    "properties": {
                        "review_id": r.review_id,
                        "year": r.year,
                        "retrieval_target": r.target_class,
                        "state": r.state,
                        "block": r.block_id,
                    },
                }
                for r in queue.itertuples()
            ],
        },
    )
    details = {
        "state": "REAL_DATA_UNREVIEWED",
        "strategy": STRATEGY,
        "scanned_analysis_tiles": len(study.phase1.files),
        "raw_training_leads": counts,
        "queue": summaries.to_dict("records"),
        "reviewed_training_labels": 0,
        "source_note": "WorldCover 2020 and 2021 provide out-of-year, correlated contextual leads only",
        "thresholds_role": "retrieval only",
        "directory": root.relative_to(settings.root).as_posix(),
    }
    write_json(
        report,
        make_manifest(
            settings,
            stage="phase2a.discovery",
            status="PASSED",
            data_status="real",
            inputs=[*study.inputs, evidence_path, forensic_path],
            outputs=[*paths, footprint, *shards],
            details=details,
        ),
    )
    return report, details
