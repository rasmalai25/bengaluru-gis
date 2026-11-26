"""Independent transition arithmetic, decoded GIS audit, and future invalidation."""

from collections import Counter, defaultdict
from contextlib import ExitStack
from itertools import product
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.windows import Window

from ..provenance import fingerprint, sha256_file, write_json
from ..recovery.common import Study
from ..sampling.inputs import read_json
from ..validation.raster import pixel_center_mask
from .common import CAVEAT, FAMILIES, finish, linked, run_dir, verify
from .core import AREA, CODES, _source_files, settings_config, specifications
from .integrity import IDS, phase35, tile_window, validate_source


def reference_pixel(a, b, c, d, inside):
    """Scalar truth table, including unsupported epochs and six categorical states."""
    result = {}
    a_ok = a in (1, 2, 3, 4) and b in (1, 2, 3, 4)
    b_ok = c in (1, 2, 3, 4) and d in (1, 2, 3, 4)
    pair = a_ok and b_ok
    result.update(
        mask_A=int(a_ok) if inside else 255,
        mask_B=int(b_ok) if inside else 255,
        mask_C=int(pair) if inside else 255,
        invalid_footprint=sum(
            weight for x, weight in zip((a, b, c, d), (1, 2, 4, 8), strict=True) if x == 0
        )
        if inside
        else 255,
    )
    for f, x, y, supported in (("alphaearth", a, b, a_ok), ("sentinel", c, d, b_ok)):
        result[f + "_transition"] = int(str(x) + str(y)) if supported else 0
        result[f + "_gain"] = int(x > 1 and y == 1) if supported else 255
        result[f + "_loss"] = int(x == 1 and y > 1) if supported else 255
        result[f + "_change"] = int(x != y) if supported else 255
    category = 0
    if pair:
        if a == b and c == d:
            category = 1 if a == c else 6
        elif a != b and c != d:
            category = 2 if a == c and b == d else 3
        else:
            category = 4 if a != b else 5
    result["transition_agreement"] = category
    for event in ("gain", "loss"):
        selected = (result["alphaearth_" + event], result["sentinel_" + event])
        result[event + "_agreement"] = (
            {(0, 0): 1, (1, 1): 2, (1, 0): 3, (0, 1): 4}[selected] if pair else 0
        )
    result["class_disagreement_2019"] = int(a != c) if a and c else 255
    result["class_disagreement_2024"] = int(b != d) if b and d else 255
    return result


def reference_counts(old, new, allowed):
    """Explicit bounded scalar counts, separate from raster histogram logic."""
    counts = [[0] * 4 for _ in range(4)]
    for a, b, use in zip(old, new, allowed, strict=True):
        if use and 1 <= a <= 4 and 1 <= b <= 4:
            counts[a - 1][b - 1] += 1
    return counts


def _truth_table(names):
    table = np.zeros((1250, len(names)), np.uint8)
    for a, b, c, d, inside in product(range(5), range(5), range(5), range(5), (False, True)):
        state = reference_pixel(a, b, c, d, inside)
        table[2 * (125 * a + 25 * b + 5 * c + d) + inside] = [state[name] for name in names]
    return table


def insist(valid, message):
    if not valid:
        raise ValueError(message)


def _raster_audit(settings, gate, change):
    study = Study.load(settings, full_hash=False)
    aff = Affine(*gate["details"]["affine"])
    shape = tuple(gate["details"]["mosaic_shape"])
    spec = specifications()
    names = list(spec)
    lookup = _truth_table(names)
    model_ids = set(IDS.values())
    matrices = {f"{f}_{s}": np.zeros((4, 4), np.int64) for f in FAMILIES for s in ("own", "common")}
    dates = defaultdict(Counter)
    hist = defaultdict(Counter)
    population = Counter()
    samples = []
    rng = np.random.default_rng(6681)
    with ExitStack() as stack:
        srcs = [stack.enter_context(rasterio.open(p)) for p in _source_files(settings, gate)]
        scores = [
            stack.enter_context(rasterio.open(p))
            for p in _source_files(settings, gate, scores=True)
        ]
        maps = {
            n: stack.enter_context(rasterio.open(linked(settings, change, n + ".tif")))
            for n in names
        }
        for n, ds in maps.items():
            tags = ds.tags()
            insist(
                ds.count == 1
                and ds.dtypes == ("uint8",)
                and (ds.height, ds.width) == shape
                and ds.crs.to_epsg() == 32643
                and ds.transform == aff
                and ds.nodata == spec[n][0]
                and ds.compression.value.lower() == "deflate"
                and bool(ds.descriptions[0])
                and tags["scientific_wording"] == CAVEAT
                and set(tags["source_model_ids"].split(",")) == model_ids,
                f"GIS metadata mismatch for {n}",
            )
        registered = {
            tuple(map(int, tile_window(study, t, aff).flatten())): t
            for t in study.phase1.tiles.values()
        }
        for yy in range(0, shape[0], 500):
            for xx in range(0, shape[1], 500):
                window = Window(xx, yy, 500, 500)
                tile = registered.get((xx, yy, 500, 500))
                inside = (
                    pixel_center_mask(study.polygon, tile, study.grid)
                    if tile
                    else np.zeros((500, 500), bool)
                )
                a, b, c, d = [ds.read(1, window=window).astype(np.int16) for ds in srcs]
                keys = 2 * (125 * a + 25 * b + 5 * c + d) + inside
                expected = lookup[keys]
                for n, ds in maps.items():
                    actual = ds.read(1, window=window)
                    insist(
                        np.array_equal(actual, expected[:, :, names.index(n)]),
                        f"{n} differs at {window}",
                    )
                    v, counts = np.unique(actual, return_counts=True)
                    hist[n].update(dict(zip(map(int, v), map(int, counts), strict=True)))
                a_mask = (a != 0) & (b != 0)
                b_mask = (c != 0) & (d != 0)
                both = a_mask & b_mask
                population.update(
                    A=int(a_mask.sum()),
                    B=int(b_mask.sum()),
                    C=int(both.sum()),
                    AOI=int(inside.sum()),
                )
                for fam, old, new, own in (
                    ("alphaearth", a, b, a_mask),
                    ("sentinel", c, d, b_mask),
                ):
                    for scope, mask in (("own", own), ("common", both)):
                        M = matrices[fam + "_" + scope]
                        for i in range(1, 5):
                            o = mask & (old == i)
                            n = mask & (new == i)
                            dates[fam, scope, 2019][i] += int(o.sum())
                            dates[fam, scope, 2024][i] += int(n.sum())
                            for j in range(1, 5):
                                M[i - 1, j - 1] += int((o & (new == j)).sum())
                if tile:
                    options = np.flatnonzero(inside)
                    edge = np.flatnonzero(inside & ~both)
                    positions = list(rng.choice(options, min(4, len(options)), replace=False))
                    if len(edge):
                        positions.append(rng.choice(edge))
                    ss = [src.read(1, window=window) for src in scores]
                    for r, cidx in zip(*np.unravel_index(positions, inside.shape), strict=True):
                        xy = srcs[0].xy(yy + r, xx + cidx)
                        p = int(keys[r, cidx])
                        samples.append(
                            {
                                "row": yy + r,
                                "col": xx + cidx,
                                "x": xy[0],
                                "y": xy[1],
                                "ae19": int(a[r, cidx]),
                                "ae24": int(b[r, cidx]),
                                "s219": int(c[r, cidx]),
                                "s224": int(d[r, cidx]),
                                **{
                                    k: float(z[r, cidx])
                                    for k, z in zip(
                                        ("ae19_score", "ae24_score", "s219_score", "s224_score"),
                                        ss,
                                        strict=True,
                                    )
                                },
                                **dict(zip(names, map(int, lookup[p]), strict=True)),
                            }
                        )
    insist(
        {k: dict(v) for k, v in hist.items()}
        == {
            name: {int(k): n for k, n in v.items()}
            for name, v in change["details"]["rasters"].items()
        },
        "Decoded raster histograms differ",
    )
    return matrices, dates, hist, population, pd.DataFrame(samples)


def _tabular_audit(
    settings, change, spatial, robust, variants, history, matrices, dates, hist, pop
):
    detail = change["details"]
    t = pd.read_csv(linked(settings, change, "transitions.csv"))
    ca = pd.read_csv(linked(settings, change, "class_area.csv"))
    scores = pd.read_csv(linked(settings, change, "score_transitions.csv"))
    scores["transition"] = 10 * scores.source_code + scores.destination_code
    insist(len(t) == 64 and len(ca) == 16, "Incomplete fabricated transition or area table")
    for (fam, scope), rows in t.groupby(["family", "population"]):
        m = matrices[fam + "_" + scope]
        expected = pop["C" if scope == "common" else "A" if fam == "alphaearth" else "B"]
        insist(
            m.tolist() == detail["matrices"][fam + "_" + scope] and int(m.sum()) == expected,
            "Matrix total or values differ from the independently decoded sources",
        )
        insist(
            np.array_equal(rows.pixels.to_numpy(), m.ravel())
            and np.allclose(rows.km2, m.ravel() * AREA),
            "Transition table differs from the independently counted raster",
        )
        current = ca[ca.family.eq(fam) & ca.population.eq(scope)].sort_values("class_code")
        aa = np.array([dates[fam, scope, 2019][i] for i in range(1, 5)])
        bb = np.array([dates[fam, scope, 2024][i] for i in range(1, 5)])
        insist(
            np.array_equal(m.sum(axis=1), aa)
            and np.array_equal(m.sum(axis=0), bb)
            and np.array_equal(current.pixels_2019, aa)
            and np.array_equal(current.pixels_2024, bb)
            and np.allclose(current.km2_2019, aa * AREA)
            and np.allclose(current.km2_2024, bb * AREA),
            "Class marginal or area drift",
        )
        diag = m.diagonal()
        insist(
            np.array_equal(current.gain_pixels, bb - diag)
            and np.array_equal(current.loss_pixels, aa - diag)
            and np.array_equal(current.persistence_pixels, diag)
            and np.array_equal(current.net_pixels, bb - aa)
            and int(current.net_pixels.sum()) == 0,
            "Gain, loss, persistence and net do not balance",
        )
        strata = (
            scores[scores.family.eq(fam) & scores.population.eq(scope)]
            .groupby("transition")
            .pixels.sum()
        )
        insist(
            np.array_equal(strata.reindex(CODES, fill_value=0), m.ravel()),
            "Score strata fail to partition transitions",
        )
    insist(
        dict(zip(("A", "B", "C"), (pop["A"], pop["B"], pop["C"]), strict=True)) == detail["masks"],
        "Temporal masks differ from the recorded denominators",
    )
    insist(
        sum(hist["transition_agreement"][i] for i in range(1, 7)) == pop["C"],
        "Joint map not exhaustive",
    )
    for label in ("gain", "loss"):
        both, only_a, only_s = (hist[label + "_agreement"][i] for i in (2, 3, 4))
        union = both + only_a + only_s
        p = detail["events"][label]
        insist(
            p["intersection"] == both
            and p["union"] == union
            and p["alphaearth_only"] == only_a
            and p["sentinel_only"] == only_s
            and p["iou"] == both / union
            and p["dice"] == 2 * both / (both + union),
            "Spatial event set or overlap ratio differs",
        )
    rays = pd.read_csv(linked(settings, spatial, "directional_summary.csv"))
    hots = pd.read_csv(linked(settings, spatial, "hotspot_sensitivity.csv"))
    gpkg = linked(settings, spatial, "spatial_summary.gpkg")
    for sz, layer in ((500, "grid_500m"), (2000, "blocks_2km")):
        grid = pd.read_csv(linked(settings, spatial, f"grid_{sz}m.csv"))
        vector = gpd.read_file(gpkg, layer=layer)
        insist(
            len(grid) == len(vector)
            and vector.crs.to_epsg() == 32643
            and vector.geometry.is_valid.all()
            and np.array_equal(grid.valid, vector.valid)
            and grid.valid.sum() == pop["C"]
            and (
                grid.valid + grid.missing_inside_footprint + grid.outside_footprint
                == grid.nominal_centers
            ).all(),
            "GIS grid counts or geometry differ",
        )
        for fam in FAMILIES:
            m = matrices[fam + "_common"]
            gain = m[1:, 0].sum()
            loss = m[0, 1:].sum()
            insist(
                grid[fam + "_gain"].sum() == gain
                and grid[fam + "_loss"].sum() == loss
                and grid[fam + "_change"].sum() == m.sum() - m.trace(),
                "Block totals fail conservation",
            )
            for row in hots[hots.cell_size_m.eq(sz) & hots.family.eq(fam)].itertuples():
                elig = 2 * grid.valid >= grid.nominal_centers
                eligible = elig & (grid[fam + "_gain"] >= row.threshold_gain_fraction * grid.valid)
                insist(
                    row.eligible_units == elig.sum()
                    and row.hotspots == eligible.sum()
                    and row.total_hotspot_valid_pixels == grid.loc[eligible, "valid"].sum(),
                    "Hotspot's threshold, eligible unit count or denominator is incorrect",
                )
    for (fam, scope), rows in rays.groupby(["family", "population"]):
        m = matrices[fam + "_" + scope]
        for selection in (
            rows.sector_or_radius.str.contains("km"),
            ~rows.sector_or_radius.str.contains("km"),
        ):
            d = rows[selection]
            insist(
                d.gain.sum() == m[1:, 0].sum()
                and d.loss.sum() == m[0, 1:].sum()
                and d.valid.sum() == m.sum(),
                "Directional/radial sums differ from transitions",
            )
    patches = pd.read_csv(linked(settings, robust, "patch_size.csv"))
    for fam in FAMILIES:
        with rasterio.open(linked(settings, robust, fam + "_minimum_mapping_unit.tif")) as out:
            codes = Counter(out.read(1).ravel())
            insist(
                codes[255] + pop["C"] == out.width * out.height and set(codes) <= {0, 1, 2, 3, 255},
                "Patch exclusion raster leaks outside common support",
            )
        rows = patches[patches.family.eq(fam)]
        for i, minimum in enumerate((1, 4, 9), start=1):
            insist(
                codes[i] == rows.loc[rows.minimum_pixels.eq(minimum), "pixels"].sum(),
                "Patch-size map count differs",
            )
        for j, row in enumerate(matrices[fam + "_common"], start=1):
            for k, n in enumerate(row, start=1):
                if j != k:
                    got = rows.loc[rows.transition.eq(10 * j + k), "pixels"].sum()
                    insist(
                        n == got, "Patch-size distribution fails to partition a changed transition"
                    )
    v = pd.read_csv(linked(settings, variants, "variant_metrics.csv"))
    v0 = v[v.strategy.eq("temporal") & v.seed.eq(11) & v.group.eq("all")]
    insist(
        len(v0) == 2
        and v0.exact_transition_differences.eq(0).all()
        and variants["details"]["baseline_verified_pixel_endpoints"]
        == 4 * variants["details"]["sites"],
        "Bounded alternative model support differs from the pinned baseline",
    )
    for _, part in v.groupby(["family", "seed", "strategy"]):
        for column in (
            "sites",
            "exact_transition_differences",
            "baseline_gain",
            "variant_gain",
            "baseline_loss",
            "variant_loss",
        ):
            insist(
                part.loc[part.group.eq("all"), column].iloc[0]
                == part.loc[~part.group.eq("all"), column].sum(),
                "Bare/open sensitivity partition differs",
            )
    dated = pd.read_csv(linked(settings, history, "historical_context.csv"))
    actual = dated[dated.file.notna()]
    insist(
        len(actual) == history["details"]["actual_contexts"]
        and dated[["site_id", "year"]].duplicated().sum() == 0
        and (pd.to_datetime(actual.acquired).dt.year == actual.year).all()
        and history["details"]["reference_observations"] == 0,
        "Dated context lineage or evidence characterization differs",
    )
    for row in actual.itertuples():
        with rasterio.open(linked(settings, history, row.file)) as ds:
            insist(
                ds.crs.to_epsg() == 32643
                and (ds.height, ds.width) == (21, 21)
                and ds.xy(10, 10) == (row.x, row.y)
                and ds.tags()["scene_id"] == row.sentinel_asset
                and ds.tags()["acquired"] == row.acquired
                and ds.count == 5,
                "Dated decoded imagery does not match its metadata",
            )


CHECKS = (
    "Decoded GeoTIFF geometry, type, compression, nodata, band descriptions and model IDs",
    "Full independent scalar truth-table comparison across all core raster windows",
    "Independent raster frequency totals including unpopulated tile windows",
    "Independent A/B/C temporal mask conservation",
    "Four transition matrices independently reconstructed from class-pair conditions",
    "All class matrix marginals and areas against independently accumulated endpoints",
    "Gain, loss, persistence and zero-sum net accounting",
    "Maximum-score stratum partition of each transition",
    "Six matched categories are exhaustive",
    "Exact gain and loss set intersections, unions, IoU and Dice",
    "Spatial grid denominators, count conservation and decoded GeoPackage geometry",
    "Hotspot threshold and eligibility independently recalculated",
    "Directional sector and radial count conservation",
    "MMU decoded raster support and exact patch size totals",
    "Archived model IDs and reproduced baseline on the bounded sample",
    "Bare/open sensitivity partitions each alternative model summary",
    "Paired historical imagery metadata, geometry and acquisition years",
    "Actual deterministic audit samples include common and excluded support",
)


def analyze(
    settings,
    integrity_path,
    change_path,
    spatial_path,
    robustness_path,
    variants_path,
    historical_path,
):
    paths = [
        integrity_path,
        change_path,
        spatial_path,
        robustness_path,
        variants_path,
        historical_path,
    ]
    gate = validate_source(settings, integrity_path)
    stages = ("change", "spatial", "robustness", "variants", "historical")
    change, spatial, robustness, variants, historical = [
        verify(settings, p, s) for p, s in zip(paths[1:], stages, strict=True)
    ]
    config, _ = settings_config(settings)
    paths.append(config)
    root = run_dir(settings, "verification", paths, [Path(__file__)])
    manifest = root / "manifest.json"
    if manifest.is_file():
        verify(settings, manifest, "verification")
        return manifest
    matrices, dates, hist, pop, samples = _raster_audit(settings, gate, change)
    _tabular_audit(
        settings, change, spatial, robustness, variants, historical, matrices, dates, hist, pop
    )
    insist(
        samples["mask_C"].eq(1).any() and samples["mask_C"].eq(0).any(),
        "Bounded sample misses excluded settings",
    )
    root.mkdir(parents=True, exist_ok=True)
    path = root / "pixel_audit_samples.csv"
    samples.assign(scientific_wording=CAVEAT).to_csv(path, index=False)
    checks = gate["details"]["checks"] + list(CHECKS)
    return finish(
        settings,
        root,
        "verification",
        paths,
        [path],
        {
            "completed_scientific_checks": len(checks),
            "failed_checks": 0,
            "checks": checks,
            "matched_sources": "full decoded aligned GeoTIFF windows",
            "audit_sample_rows": len(samples),
            "PHASE3_5_STATUS": gate["details"]["PHASE3_5_STATUS"],
        },
    )


def dependency_problems(settings, stages):
    issues = []
    for key, path in stages.items():
        try:
            verify(settings, path, key)
            if key == "integrity":
                validate_source(settings, path)
        except (OSError, ValueError, KeyError) as exc:
            issues.append(
                {"stage": key, "manifest": str(path.relative_to(settings.root)), "reason": str(exc)}
            )
    return issues


def validate_dependencies(settings, dependency_path):
    report = read_json(dependency_path)
    if report.get("stage") != "phase4.dependency":
        raise ValueError("Expected a Phase 4 dependency manifest")
    stages = {s: settings.local(p) for s, p in report["details"]["stages"].items()}
    failures = dependency_problems(settings, stages)
    upstream = set(report["details"].get("upstream_artifact_paths", []))
    for row in report["inputs"] + report["outputs"]:
        path = settings.local(row["path"])
        if (
            not path.is_file()
            or path.stat().st_size != row["bytes"]
            or sha256_file(path) != row["sha256"]
        ):
            failures.append(
                {
                    "stage": "integrity" if row["path"] in upstream else "dependency",
                    "manifest": row["path"],
                    "reason": "Missing or changed file",
                }
            )
    if not failures:
        return dependency_path
    previous = report["details"]["PHASE3_5_STATUS"]
    try:
        current, _ = phase35(settings)
    except (OSError, ValueError, KeyError) as exc:
        current = "BLOCKED"
        failures.append({"stage": "integrity", "manifest": "Phase 3.5 audit", "reason": str(exc)})
    source_stale = previous != current or any(item["stage"] == "integrity" for item in failures)
    order = (
        "integrity",
        "change",
        "spatial",
        "robustness",
        "variants",
        "historical",
        "verification",
        "figures",
    )
    downstream = {
        "integrity": order,
        "change": order[1:],
        "spatial": ("spatial", "robustness", "historical", "verification", "figures"),
        "robustness": ("robustness", "historical", "verification", "figures"),
        "variants": ("variants", "verification"),
        "historical": ("historical", "verification", "figures"),
        "verification": ("verification",),
        "figures": ("figures",),
        "dependency": (),
    }
    affected = set(order if source_stale else ())
    for obj in failures:
        affected.update(downstream[obj["stage"]])
    result = {
        "status": "INVALIDATED",
        "PHASE3_5_STATUS": current,
        "previous_status": previous,
        "prior_dependency": str(dependency_path.relative_to(settings.root)),
        "prior_dependency_sha256": sha256_file(dependency_path),
        "issues": failures,
        "affected_stages": [*sorted(affected), "dependency"],
        "affected_artifacts": [r["path"] for r in report["outputs"]]
        + [
            r["path"]
            for s in sorted(affected)
            if stages[s].is_file()
            for r in read_json(stages[s]).get("outputs", [])
        ],
        "follow_up": "Reconcile source changes, rerun affected stages under new manifests, rerun tests and regenerate the package. The prior provisional run remains archived.",
        "scientific_wording": CAVEAT,
    }
    target = settings.local(
        "outputs/provenance/phase4_invalidation_" + fingerprint(result)[:16] + ".json"
    )
    write_json(target, result)
    raise ValueError(f"Phase 4 results are stale. Correction record: {target}")
