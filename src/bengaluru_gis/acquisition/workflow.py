"""Phase 1 commands for inventory, planning, processing, and coverage verification."""

import json
import logging
from collections import Counter
from dataclasses import asdict, replace
from functools import partial
from pathlib import Path

from ..gee import initialize_client
from ..labels.dynamic_world import EXCLUSIONS
from ..provenance import fingerprint, make_manifest, write_json
from .assets import inventory
from .exports import (
    TileLedger,
    compute_tile,
    estimate_bytes,
    execute_jobs,
    export_tile,
    graph_signature,
    tile_lease,
)
from .graphs import PRODUCT_BANDS, build_graph
from .grid import BOUNDARY_SHA256, Grid, ee_geometry, smoke_tiles, study_geometry, tiles_for

LOG = logging.getLogger(__name__)


def add_commands(subparsers):
    command = subparsers.add_parser(
        "acquire", help="Phase 1 scene inventory and local raster export"
    )
    sub = command.add_subparsers(dest="action", required=True)
    for name, help_text in (
        ("inspect", "pin actual scene IDs and export windows"),
        ("plan", "plan the full local export without contacting Earth Engine"),
        ("run", "compute, download and verify local raster tiles"),
        ("status", "read the local job journal and coverage evidence"),
    ):
        parser = sub.add_parser(name, help=help_text)
        if name in {"run", "plan", "status"}:
            parser.add_argument("--scope", choices=("smoke", "full"), default="full")
            parser.add_argument("--tile-m", type=int, default=5000)
            parser.add_argument("--smoke-rank", type=int, default=1)
            parser.add_argument("--year", type=int, choices=(2019, 2024), action="append")
            parser.add_argument("--products", choices=tuple(PRODUCT_BANDS), nargs="+")
        if name == "run":
            parser.add_argument("--workers", type=int, choices=range(1, 7), default=2)
        if name in {"inspect", "run"}:
            parser.add_argument(
                "--timeout-s", type=int, choices=range(10, 301), default=180, metavar="[10-300]"
            )
        if name == "inspect":
            parser.add_argument("--refresh", action="store_true")


def _paths(settings):
    data = Path(settings.values["paths"]["data"])
    return settings.local(str(data / "interim/phase1")), settings.local(
        str(data / "processed/phase1")
    )


def _load(path):
    return json.loads(path.read_text("utf-8"))


def _connect(settings, timeout):
    import ee

    if not settings.ee_project:
        raise ValueError("Set BENGALURU_EE_PROJECT to the authorized Earth Engine project")
    config = {
        **settings.values,
        "earth_engine": {**settings.values["earth_engine"], "timeout_s": timeout},
    }
    if not initialize_client(
        ee, replace(settings, values=config), ee.data.get_persistent_credentials()
    ):
        raise ValueError("Earth Engine computed an unexpected server response")
    ee.data.setMaxRetries(1)
    return ee


def _signature(settings):
    """Identify all scientific settings used for scene filtering and graph construction."""
    cfg = settings.values
    return {
        "boundary_sha256": BOUNDARY_SHA256,
        **{key: cfg[key] for key in ("datasets", "windows", "spatial", "features", "quality")},
    }


def _inspect(settings, grid, polygon, path, args):
    if path.is_file() and not args.refresh:
        pinned = _load(path)
        if pinned["details"]["study"] != _signature(settings):
            raise ValueError(
                "Pinned sources use different scientific settings; run acquire inspect --refresh"
            )
        return pinned
    ee = _connect(settings, args.timeout_s)
    years = inventory(ee, settings, ee_geometry(ee, polygon, grid))
    pinned = make_manifest(
        settings,
        stage="acquire.inspect",
        status="PASSED",
        data_status="diagnostic",
        inputs=[settings.boundary],
        outputs=[],
        details={"study": _signature(settings), "years": years, "server_verified": True},
    )
    if path.is_file():
        old = _load(path)
        write_json(path.with_name(f"sources_{old['run_id']}.json"), old)
    write_json(path, pinned)
    return pinned


def _plan(settings, args, grid, polygon, pinned):
    if args.smoke_rank < 1:
        raise ValueError("Smoke rank is one-based")
    if args.scope == "smoke":
        candidates = smoke_tiles(polygon, grid)
        if args.smoke_rank > len(candidates):
            raise ValueError("Smoke rank exceeds the available interior 1 km² tiles")
        tiles = [candidates[args.smoke_rank - 1]]
        products = args.products or ["alphaearth", "analysis"]
    else:
        tiles = tiles_for(polygon, grid, args.tile_m)
        products = args.products or ["analysis"]
    years = sorted(set(args.year or settings.years))
    products = list(dict.fromkeys(products))
    source_hash = fingerprint(pinned["details"])
    signature = fingerprint({"sources": source_hash, "code": graph_signature()})
    estimate = sum(estimate_bytes(tile, grid, product) for tile in tiles for product in products)
    plan = {
        "scope": args.scope,
        "tile_m": tiles[0].size_m,
        "smoke_rank": args.smoke_rank if args.scope == "smoke" else None,
        "years": years,
        "products": products,
        "grid": asdict(grid),
        "tiles": [t.record(grid) for t in tiles],
        "boundary_sha256": BOUNDARY_SHA256,
        "source_inventory_run": pinned["run_id"],
        "source_details_sha256": source_hash,
        "graph_signature": signature,
        "uncompressed_bytes": estimate * len(years),
        "requests": len(tiles) * len(products) * len(years),
        "transport": "authenticated synchronous computePixels, local GeoTIFF",
    }
    plan["plan_id"] = fingerprint(plan)[:20]
    return plan, tiles


def _aggregate(records, years, grid):
    summary = {}
    # Analysis and quality carry the same QA data. Count each grid tile once.
    unique = {
        (r["year"], r["tile"]["id"]): r
        for r in records
        if r["status"] == "VERIFIED" and r["product"] in {"analysis", "quality"}
    }
    for year in years:
        selected = [r["qa"] for (tile_year, _), r in unique.items() if tile_year == year]
        if not selected:
            continue

        def total(name, selected=selected):
            return sum(row[name] for row in selected)

        def merge(name, selected=selected):
            counts = Counter()
            for row in selected:
                counts.update(row[name])
            return dict(counts)

        size = total("aoi_pixel_centres")
        metrics = {
            key: total(key) for key in ("alpha_valid", "s2_valid", "common_features", "eligible")
        }
        by_class = merge("eligible_by_class")
        summary[str(year)] = {
            "verified_tiles_with_qa": len(selected),
            "aoi_pixel_centres": size,
            "valid_pixels": metrics,
            "valid_fraction": {k: v / size if size else None for k, v in metrics.items()},
            "alpha_overlap_pixels": total("alpha_overlap_pixels"),
            "eligible_by_class": by_class,
            "eligible_area_km2_by_class": {
                k: v * grid.pixel_m**2 / 1e6 for k, v in by_class.items()
            },
            "proxy_by_class": merge("proxy_by_class"),
            "exclusions": {EXCLUSIONS[int(k)]: v for k, v in merge("exclusion_by_code").items()},
            "observation_sums": merge("observation_sums"),
        }
    return summary


def run_command(settings, args):
    intermediate, destination = _paths(settings)
    grid = Grid.from_settings(settings)
    polygon = study_geometry(settings, grid)
    path = intermediate / "sources.json"
    if args.action == "inspect":
        pinned = _inspect(settings, grid, polygon, path, args)
        return 0, {
            "source_manifest": str(path.relative_to(settings.root)),
            "years": {
                year: {
                    **records["summary"],
                    "assets": {k: len(v["assets"]) for k, v in records.items() if "assets" in v},
                }
                for year, records in pinned["details"]["years"].items()
            },
        }
    if not path.is_file():
        raise ValueError("Run acquire inspect to pin the actual source imagery")
    pinned = _load(path)
    if pinned["details"]["study"] != _signature(settings):
        raise ValueError("Scientific settings differ from the pinned inventory")
    plan, tiles = _plan(settings, args, grid, polygon, pinned)
    job_dir = intermediate / "jobs" / plan["plan_id"]
    job_dir.mkdir(parents=True, exist_ok=True)
    plan_path = job_dir / "plan.json"
    write_json(plan_path, plan)
    if args.action == "plan":
        return 0, {"plan": str(plan_path.relative_to(settings.root)), **plan}
    ledger = TileLedger(job_dir / "tiles")
    if args.action == "status":
        records = [_load(file) for file in sorted(ledger.directory.glob("*.json"))]
        return 0, _status(plan, records, plan_path, grid, ledger)
    LOG.info(
        "Plan %s: %s local requests, %s uncompressed bytes",
        plan["plan_id"],
        plan["requests"],
        plan["uncompressed_bytes"],
    )
    ee = _connect(settings, args.timeout_s)
    aoi = ee_geometry(ee, polygon, grid)
    records, graph_years = [], []
    threshold = settings.values["quality"]
    for year in plan["years"]:
        graph = build_graph(ee, pinned["details"]["years"][str(year)], grid, aoi, threshold)
        graph_years.append(year)
        for product in plan["products"]:
            image = graph.product(product)
            fetch = partial(compute_tile, ee, image, grid=grid, product=product)
            submit = partial(
                export_tile,
                fetch=fetch,
                grid=grid,
                polygon=polygon,
                product=product,
                year=year,
                signature=plan["graph_signature"],
                threshold=threshold,
                ledger=ledger,
                destination=destination / plan["plan_id"],
            )
            records.extend(
                execute_jobs(tiles, lambda tile, send=submit: send(tile=tile), args.workers)
            )
    report = {
        **_status(plan, records, plan_path, grid, ledger),
        "server_verified": True,
        "prepared_graph_years": graph_years,
    }
    if args.scope == "smoke":
        problems = _smoke_problems(plan, records)
        report["smoke_failures"] = problems
        if problems:
            report["status"] = "FAILED"
    files = [Path(row["path"]) for row in records if row["status"] == "VERIFIED"]
    manifest = make_manifest(
        settings,
        stage="acquire.run",
        status=report["status"],
        data_status="real",
        inputs=[settings.boundary, path, plan_path],
        outputs=files,
        details=report,
    )
    report_path = settings.output("provenance", f"phase1_{args.scope}_{plan['plan_id']}.json")
    write_json(report_path, manifest)
    return int(report["status"] != "PASSED"), {"report": str(report_path), **report}


def _status(plan, records, plan_path, grid, ledger):
    counts = Counter(row["status"] for row in records)
    summary = _aggregate(records, plan["years"], grid)
    complete = counts["VERIFIED"] == plan["requests"]
    active = []
    for file in sorted(ledger.directory.glob("*.lock")):
        try:
            with tile_lease(file):
                pass
        except ValueError:
            active.append(file.stem)
    return {
        "status": "PASSED" if complete else "FAILED",
        "scope": plan["scope"],
        "plan_id": plan["plan_id"],
        "plan": str(plan_path),
        "expected_requests": plan["requests"],
        "job_status": dict(counts),
        "unstarted": max(0, plan["requests"] - len(records)),
        "active_local_leases": active,
        "validated_full_area": complete
        and plan["scope"] == "full"
        and len(summary) == len(plan["years"]),
        "coverage": summary,
        "failed": [
            {
                "year": row["year"],
                "product": row["product"],
                "tile": row["tile"]["id"],
                **row["attempts"][-1].get("diagnostic", {}),
            }
            for row in records
            if row["status"] == "FAILED"
        ],
    }


def _smoke_problems(plan, records):
    problems = []
    if not {"alphaearth", "analysis"} <= set(plan["products"]):
        return ["Primary smoke test requires alphaearth and analysis products"]
    for year in plan["years"]:
        results = {
            row["product"]: row["qa"]
            for row in records
            if row["year"] == year and row["status"] == "VERIFIED"
        }
        if not {"alphaearth", "analysis"} <= results.keys():
            problems.append(f"{year} is missing a verified product")
        else:
            analysis, alpha = results["analysis"], results["alphaearth"]
            if analysis["alpha_valid"] != alpha["alpha_valid"]:
                problems.append(f"{year} embedding coverage masks disagree")
            if not analysis["common_features"] or not analysis["eligible"]:
                problems.append(f"{year} has no common features or eligible proxy candidates")
    return problems
