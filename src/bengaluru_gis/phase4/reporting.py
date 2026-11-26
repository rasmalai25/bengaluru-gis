"""Write the Phase 4 technical handoff, reproducibility record and single-file audit."""

import inspect
import re
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import rasterio

from ..acquisition.grid import Tile
from ..classification.inference import predict_array
from ..classification.models import load_model
from ..features.spectral import S2_FEATURES
from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from ..sampling.inputs import read_json, verify_manifest
from ..validation.raster import pixel_center_mask
from . import core, robustness, spatial, verification
from .common import CAVEAT, FAMILIES, NAMES, finish, linked, run_dir, verify
from .integrity import ARCHIVE, validate_source

SEASONAL = "data/interim/phase3/seasonal_e72a4af017e30b4b/manifest.json"
STAGES = (
    "integrity",
    "change",
    "spatial",
    "robustness",
    "variants",
    "historical",
    "verification",
    "figures",
)
PARENTS = {
    "change": ("integrity",),
    "spatial": ("integrity", "change"),
    "robustness": ("integrity", "change", "spatial"),
    "variants": ("integrity", "change"),
    "historical": ("integrity", "robustness"),
    "verification": ("integrity", "change", "spatial", "robustness", "variants", "historical"),
    "figures": ("integrity", "change", "spatial", "robustness", "historical"),
}
FILE = "Phase4_Complete_Verification.md"
TITLES = {
    "PREVIOUS_PHASE_INTEGRITY": "Previous-phase integrity and Phase 3.5 dependency",
    "CHANGE_METHOD": "Change method and common-mask audit",
    "TRANSITION_RESULTS": "Transition matrices, class areas and built-up changes",
    "MODEL_COMPARISON": "Matched AlphaEarth versus Sentinel-2 comparison",
    "SPATIAL_ANALYSIS": "Spatial hotspots and directional summaries",
    "UNCERTAINTY_AND_LIMITATIONS": "Uncertainty, sensitivities and suspicious transitions",
    "VERIFICATION_HANDOFF": "Technical handoff, reproducibility and readiness",
}
REQUIRED = (
    *TITLES.values(),
    "Exact source and output hashes",
    "Decoded pixel audit sample",
    "Algorithm excerpts",
    "Regression-test evidence",
    "Deviations and corrections",
    "Consolidated package checks",
)


def atomic_text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{uuid4().hex}.tmp")
    try:
        tmp.write_bytes(value.encode("utf-8"))
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def md(data):
    df = pd.DataFrame(data)

    def cell(v):
        if v is None or (isinstance(v, float) and not np.isfinite(v)):
            return "—"
        if isinstance(v, float):
            return f"{v:.6f}".rstrip("0").rstrip(".")
        return str(v).replace("|", r"\|").replace("\n", " ")

    lines = [
        "| " + " | ".join(map(cell, df.columns)) + " |",
        "| " + " | ".join("---" for _ in df.columns) + " |",
    ]
    lines.extend(
        "| " + " | ".join(map(cell, row)) + " |" for row in df.itertuples(index=False, name=None)
    )
    return "\n".join(lines)


def csv_block(data):
    return "```csv\n" + data.to_csv(index=False, lineterminator="\n") + "```"


def _m(label, matrix):
    a = np.asarray(matrix)
    result = pd.DataFrame(a, columns=list(NAMES.values()))
    result.insert(0, "2019 → 2024", list(NAMES.values()))
    result["2019 total"] = a.sum(axis=1)
    result.loc[len(result)] = ["2024 total", *a.sum(axis=0), a.sum()]
    return "#### " + label + "\n\n" + md(result)


def seasonal_by_baseline_class(settings, source, seasonal, smoke):
    """Decode archived split-window disagreement by exact baseline class."""
    study = Study.load(settings, full_hash=False)
    replay, inputs = [], []
    for year in (2019, 2024):
        results = [row for row in seasonal["details"]["results"] if row["year"] == year]
        tile_name = results[0]["tile"]
        tile = Tile(*(int(field[1:]) for field in tile_name.split("_")))
        paths = [
            settings.local(row["path"])
            for row in smoke["outputs"]
            if row["path"].endswith(f"/{year}/analysis/{tile_name}.tif")
        ]
        if len(paths) != 1:
            raise ValueError("Archived seasonal baseline has no uniquely registered feature tile")
        inputs.extend(paths)
        grid = tile.transform(study.grid)
        with rasterio.open(paths[0]) as ds:
            if ds.transform != grid or ds.crs.to_epsg() != 32643:
                raise ValueError("Archived seasonal feature grid differs")
            features = ds.read([ds.descriptions.index(name) + 1 for name in S2_FEATURES])
        row = source["details"]["registry"][f"{year}_sentinel"]
        model, meta = load_model(settings.local(row["metadata"]).parent)
        baseline, _ = predict_array(
            model, features, pixel_center_mask(study.polygon, tile, study.grid)
        )
        for result in results:
            name = result["window"]
            path = linked(settings, seasonal, f"{year}_{name}_disagreement.tif")
            with rasterio.open(path) as ds:
                if ds.transform != grid or ds.crs.to_epsg() != 32643 or ds.nodata != 255:
                    raise ValueError("Archived seasonal disagreement grid differs")
                discord = ds.read(1)
            pairs = discord != 255
            if (
                meta["model_id"] != result["model_id"]
                or pairs.sum() != result["paired_valid"]
                or (pairs & (baseline == 0)).any()
                or not np.isclose(
                    (discord == 1).sum() / pairs.sum(), result["fraction_predictions_different"]
                )
            ):
                raise ValueError("Archived split-window disagreement counts differ")
            for group, mask in (
                ("baseline_bare", baseline == 4),
                ("baseline_other", baseline != 4),
            ):
                support = pairs & mask
                count = int((support & (discord == 1)).sum())
                population = int(support.sum())
                replay.append(
                    {
                        "year": year,
                        "window": name,
                        "tile": tile_name,
                        "baseline_group": group,
                        "paired_centers": population,
                        "different": count,
                        "fraction_different": count / population if population else None,
                    }
                )
    return pd.DataFrame(replay), inputs


def variant_geography(table):
    table = table[~(table.strategy.eq("temporal") & table.seed.eq(11))].copy()
    table["differs"] = table.primary_transition.ne(table.variant_transition)
    table["either_bare"] = (
        table.primary_transition.floordiv(10).eq(4)
        | table.primary_transition.mod(10).eq(4)
        | table.variant_transition.floordiv(10).eq(4)
        | table.variant_transition.mod(10).eq(4)
    )
    table["bare_differs"] = table.differs & table.either_bare
    out = table.groupby(["family", "strategy", "seed", "block_id"], as_index=False).agg(
        sites=("differs", "size"),
        different=("differs", "sum"),
        bare_sites=("either_bare", "sum"),
        bare_different=("bare_differs", "sum"),
    )
    out["fraction_different"] = out.different / out.sites
    summary = out.groupby(["family", "strategy", "seed"], as_index=False).agg(
        blocks=("block_id", "size"),
        different=("different", "sum"),
        bare_different=("bare_different", "sum"),
        blocks_with_difference=("different", lambda x: int((x > 0).sum())),
        median_block_fraction=("fraction_different", "median"),
        max_block_fraction=("fraction_different", "max"),
    )
    return out, summary


def marker_append(path, section, text):
    start = f"<!-- phase4:{section} -->"
    end = f"<!-- /phase4:{section} -->"
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    replacement = start + "\n" + text.strip() + "\n" + end
    pattern = re.escape(start) + r".*?" + re.escape(end)
    document = (
        re.sub(pattern, lambda _: replacement, old, flags=re.S)
        if start in old
        else old.rstrip() + "\n\n" + replacement
    )
    atomic_text(path, document.lstrip() + "\n")


def file_check(path, pending):
    payload = path.read_bytes()
    decoded = payload.decode("utf-8", errors="strict")
    if not 0 < len(payload) < 512_000_000 or any("## " + s not in decoded for s in REQUIRED):
        raise ValueError("Consolidated file exceeds size limit or is missing audit sections")
    if f"`PHASE3_5_STATUS = {pending}`" not in decoded or CAVEAT not in decoded:
        raise ValueError("Consolidated file is missing dependency status or scientific wording")
    if "data:image/" in decoded or "\ufffd" in decoded:
        raise ValueError("Unexpected embedded binary or encoding replacement")
    return {
        "path": path.name,
        "bytes": len(payload),
        "megabytes_decimal": len(payload) / 1_000_000,
        "sha256": sha256_file(path),
        "strict_utf8": True,
        "required_sections": list(REQUIRED),
    }


def _commands(settings, paths, tests_path, dep_name):
    def rel(path):
        return path.relative_to(settings.root).as_posix()

    cmds = ["$py = '.\\.venv\\Scripts\\python.exe'", "& $py scripts/phase4.py integrity"]
    for stage, dependencies in PARENTS.items():
        flags = " ".join(f"--{k} '{rel(paths[k])}'" for k in dependencies)
        option = " --base-matplotlib" if stage == "figures" else ""
        cmds.append(f"& $py scripts/phase4.py {stage}{option} {flags}")
    cmds.append(f"& ./scripts/phase4_software.ps1 -Report '{rel(tests_path)}'")
    flags = " ".join(f"--{k} '{rel(p)}'" for k, p in paths.items())
    cmds.append(f"& $py scripts/phase4.py package {flags} --tests '{rel(tests_path)}'")
    cmds.append(f"& $py scripts/phase4.py validate --dependency '{dep_name}'")
    return "```powershell\n" + "\n".join(cmds) + "\n```"


def _findings(settings, reports, seasonal, context, seasonal_bare, geographic):
    def table(stage, name):
        return pd.read_csv(linked(settings, reports[stage], name + ".csv")).drop(
            columns=["scientific_wording"], errors="ignore"
        )

    prev = reports["integrity"]["details"]
    change = reports["change"]["details"]
    dep = prev["PHASE3_5_STATUS"]
    spatial_stats = reports["spatial"]["details"]
    rob = reports["robustness"]["details"]
    sample = reports["variants"]["details"]
    dated = reports["historical"]["details"]
    independent = reports["verification"]["details"]
    areas = table("change", "class_area")
    built = table("change", "built_up")
    scores = table("change", "score_transitions")
    rays = table("spatial", "directional_summary")
    hotspots = table("spatial", "hotspot_sensitivity")
    diag = table("spatial", "disagreement_diagnostics")
    mmu = table("robustness", "mmu_sensitivity")
    seam = table("robustness", "seam_sensitivity")
    variants = table("variants", "variant_metrics")
    historical = table("historical", "historical_context")
    transitions = table("change", "transitions")

    source_layers = [r for r in prev["layers"] if r["role"] == "class"]
    model_table = []
    for r in source_layers:
        key = f"{r['year']}_{r['family']}"
        info = prev["registry"][key]
        model_table.append(
            {
                "Year": r["year"],
                "Family": r["family"],
                "Valid centers": prev["exact_coverage"][key],
                "Model ID": info["model_id"],
                "Model SHA-256": info["sha256"],
                "Map SHA-256": r["sha256"],
                "Valid-mask bit SHA-256": prev["valid_mask_bit_sha256"][key],
            }
        )
    docs = {}
    dep_msg = (
        "The project scan found no completed Phase 3.5 audit. The authorization covers engineering and exploratory analysis, with final scientific reconciliation pending."
        if dep == "PENDING"
        else "The registered Phase 3.5 audit was checksum verified and marked its Phase 4 impacts resolved."
    )
    docs["PREVIOUS_PHASE_INTEGRITY"] = (
        f"`PHASE3_5_STATUS = {dep}`\n\n"
        f"`PHASE4_PROVISIONAL_EXECUTION = {prev['PHASE4_PROVISIONAL_EXECUTION']}`\n\n"
        f"{dep_msg}\n\n"
        "Decoded all ten Phase 3 mosaics and compared every mapped window with its actual class and score tiles. "
        "All 180 product-tiles matched the Phase 1 feature support and frozen boundary. "
        f"The class products share EPSG:32643, shape {prev['mosaic_shape']}, and affine {prev['affine']}. "
        f"The tracked RF settings are protocol `{prev['protocol']}`, recipe `{prev['strategy']}`, "
        f"{prev['budget']} training labels per class, seed {prev['seed']}, 500 trees, sqrt features, and minimum leaf size 2. "
        "Feature ordering and preprocessing match the archived models. The hash audit matched the archived Phase 3 source checksums.\n\n"
        + md(model_table)
        + "\n\nArchived within-year disagreement was reproduced exactly in "
        + ", ".join(f"{k} ({v:,} pixels)" for k, v in prev["within_year_disagreement"].items())
        + "."
    )
    docs["CHANGE_METHOD"] = (
        "Phase 4 compares model-predicted 2019 and 2024 land-cover states within the historical 2012 BBMP boundary. "
        "Class definitions are 1 built-up, 2 vegetation, 3 water and 4 bare/open. Analyses use the original raster grid "
        "and centers, with zero class/transition nodata and 255 binary nodata. Mask A intersects the two AlphaEarth epochs. "
        "Mask B intersects the two Sentinel epochs. Mask C intersects all four and is the sole denominator for primary family comparisons. "
        "The own-family transition GeoTIFFs preserve A or B. To derive the matched view in QGIS, intersect them with the C mask.\n\n"
        + md(table("change", "temporal_masks"))
        + f"\n\nThe raster-center area is {change['boundary_pixel_area_km2']:.4f} km², "
        f"and the projected vector area is {change['boundary_vector_area_km2']:.9f} km². Each eligible center contributes "
        "100 m² (0.0001 km²) using the native grid area. B and C have the same membership because AlphaEarth "
        "covers all supported BBMP centers. Missing contributors use a bit code with weights 1, 2, 4 and 8 for AlphaEarth 2019, "
        "AlphaEarth 2024, Sentinel 2019 and Sentinel 2024. Boundary-partial cells carry both within-boundary missingness "
        "and out-of-boundary counts.\n\n" + md(table("change", "mask_exclusion_bits")) + "\n\n"
        "Stable encoding is 10 × old code + new code. Row and column sums match independently counted year-specific classes. "
        "For each class, gain = column total minus persistence and loss = row total minus persistence. "
        "All class net counts sum to zero on each fixed footprint. For the five-year interval the annual area summary is net area ÷ 5. "
        "The separate compounded summary is (2024 built-up ÷ 2019 built-up)^(1/5) − 1 where defined. "
        "These summaries describe endpoint differences over a five-year interval."
    )
    first = built[(built.population == "common")].set_index("family")
    docs["TRANSITION_RESULTS"] = (
        f"Across the same {change['masks']['C']:,} centers, AlphaEarth predicts {first.loc['alphaearth', 'gain_km2']:.4f} km² gains "
        f"and {first.loc['alphaearth', 'loss_km2']:.4f} km² losses, a net increase of {first.loc['alphaearth', 'net_km2']:.4f} km². "
        f"Sentinel-2 predicts {first.loc['sentinel', 'gain_km2']:.4f} km² gains and {first.loc['sentinel', 'loss_km2']:.4f} km² losses, "
        f"a net increase of {first.loc['sentinel', 'net_km2']:.4f} km². Vegetation is the largest predicted source of gain in both models.\n\n"
        + "\n\n".join(
            _m(f"{family} · {scope} · exact counts", change["matrices"][family + "_" + scope])
            for family in FAMILIES
            for scope in ("own", "common")
        )
        + "\n\n#### Class areas and pixel-count conservation\n\n"
        + md(
            areas[
                [
                    "family",
                    "population",
                    "class_name",
                    "pixels_2019",
                    "pixels_2024",
                    "km2_2019",
                    "km2_2024",
                    "fraction_2019",
                    "fraction_2024",
                    "gain_pixels",
                    "loss_pixels",
                    "persistence_pixels",
                    "net_pixels",
                    "net_km2",
                ]
            ]
        )
        + "\n\n#### Built-up metrics\n\n"
        + md(
            built[
                [
                    "family",
                    "population",
                    "valid_pixels",
                    "gain_km2",
                    "loss_km2",
                    "net_km2",
                    "gross_turnover_km2",
                    "persistence_km2",
                    "relative_net_change",
                    "net_km2_per_year",
                    "compounded_rate_per_year",
                ]
            ]
        )
        + "\n\n#### Source composition of predicted built-up gains\n\n"
        + md(table("change", "gain_sources"))
        + "\n\n#### All transition areas and fractions\n\n"
        + csv_block(transitions)
    )
    gain = change["events"]["gain"]
    docs["MODEL_COMPARISON"] = (
        f"Both models predict built-up gain at {gain['intersection']:,} centers. The union is {gain['union']:,}, "
        f"giving IoU {gain['iou']:.4f} and Dice {gain['dice']:.4f}. Similar conclusions about the net direction can coexist "
        "with substantially different geographic predictions. AlphaEarth uses annual embeddings. Sentinel-2 uses the frozen "
        "January–April composite, so the endpoint time supports differ. The cross-tabs measure agreement among model outputs.\n\n"
        + "#### Matched class-area differences (AlphaEarth minus Sentinel-2)\n\n"
        + md(
            pd.DataFrame(
                [
                    {
                        "class": NAMES[i],
                        **{
                            f"{f}_{year}_km2": float(
                                areas.loc[
                                    areas.population.eq("common")
                                    & areas.family.eq(f)
                                    & areas.class_code.eq(i),
                                    f"km2_{year}",
                                ].iloc[0]
                            )
                            for year in (2019, 2024)
                            for f in FAMILIES
                        },
                    }
                    for i in NAMES
                ]
            ).assign(
                difference_2019_km2=lambda x: x.alphaearth_2019_km2 - x.sentinel_2019_km2,
                difference_2024_km2=lambda x: x.alphaearth_2024_km2 - x.sentinel_2024_km2,
            )
        )
        + "\n\n#### Matched per-year class cross-tabs\n\n"
        + md(table("change", "cross_model_classes"))
        + "\n\n#### Matched transition area differences\n\n"
        + md(table("change", "transition_differences"))
        + "\n\n#### Joint model agreement categories\n\n"
        + md(
            [
                {
                    "Category": core.JOINT[int(k)],
                    "Pixels": n,
                    "Fraction of C": n / change["masks"]["C"],
                }
                for k, n in change["joint_counts"].items()
            ]
        )
        + "\n\n#### Built-up gain and loss overlap\n\n"
        + md([{"Event": k, **v} for k, v in change["events"].items()])
        + "\n\nIf an event union is empty, both overlap coefficients are recorded as unavailable. The two stable categories "
        "together give the counts where neither model predicts change. Within-year disagreements below use C. "
        "The earlier Phase 3 totals use each year's two-family support. Bare/open involvement, class margins, water edges, "
        "mixed vegetation neighborhoods and predictions of change all concentrate disagreement. "
        "The two margin strata use four-neighbor class edges. Mixed vegetation uses a 3 × 3 window with both vegetation "
        "and another supported class. Diagnostic strata overlap.\n\n" + md(diag)
    )
    rays_common = rays[rays.population.eq("common")]
    leaders = (
        rays_common[~rays_common.sector_or_radius.str.contains("km")]
        .sort_values("gain", ascending=False)
        .groupby("family", sort=False)
        .head(1)
    )
    high = hotspots[hotspots.cell_size_m.eq(500) & hotspots.threshold_gain_fraction.eq(0.2)]
    docs["SPATIAL_ANALYSIS"] = (
        f"The frozen polygon centroid is ({spatial_stats['centroid_projected'][0]:.3f} E, "
        f"{spatial_stats['centroid_projected'][1]:.3f} N) meters in EPSG:32643. Eight 45° sectors are centered "
        "on N, NE, E, SE, S, SW, W and NW, measured clockwise from grid north, with North spanning [337.5°, 360°) and [0°, 22.5°). "
        "Radial bands use breaks at 5, 10 and 15 km. "
        f"There are {spatial_stats['units']['500']:,} 500 m units and {spatial_stats['units']['2000']} frozen 2 km blocks. "
        "Citywide sums match the common matrices on both grids. A descriptive hotspot requires common support over at least "
        "half of the nominal cell and predicted built-up gain over at least 20% of its valid centers. "
        "Hotspot counts are descriptive and carry no spatial-test significance.\n\n"
        + "#### Highest absolute predicted-gain sector in each family\n\n"
        + md(leaders[["family", "sector_or_radius", "valid", "gain_km2", "loss_km2", "net_km2"]])
        + "\n\n#### Directional and radial summaries, both populations\n\n"
        + md(
            rays[
                [
                    "family",
                    "population",
                    "sector_or_radius",
                    "valid",
                    "gain",
                    "loss",
                    "net",
                    "gain_km2",
                    "loss_km2",
                    "net_km2",
                ]
            ]
        )
        + "\n\n#### Primary 500 m hotspot denominators\n\n"
        + md(high)
        + "\n\n#### Hotspot threshold and grid-scale sensitivity\n\n"
        + md(hotspots)
    )
    block = table("spatial", "grid_2000m")
    selected = block[
        [
            "block_id",
            "frozen_partition",
            "nominal_centers",
            "bbmp_centers",
            "valid",
            "outside_footprint",
            "missing_inside_footprint",
            "alphaearth_gain",
            "alphaearth_loss",
            "alphaearth_net",
            "alphaearth_change",
            "sentinel_gain",
            "sentinel_loss",
            "sentinel_net",
            "sentinel_change",
            "transition_agreement_rate",
        ]
    ]
    docs["SPATIAL_ANALYSIS"] += "\n\n#### Actual counts by frozen 2 km block\n\n" + csv_block(
        selected
    )

    only = scores[scores.population.eq("common") & scores.source_code.ne(scores.destination_code)]
    score_summary = only.groupby(["family", "stratum"], as_index=False).pixels.sum()
    score_summary["fraction_of_changed"] = score_summary.pixels / score_summary.groupby(
        "family"
    ).pixels.transform("sum")
    all_sample = variants[variants.group.eq("all")]
    alternatives = all_sample[~(all_sample.strategy.eq("temporal") & all_sample.seed.eq(11))]
    summary_keys = ["family", "strategy", "seed"]
    consistency = geographic.merge(alternatives, on=summary_keys, validate="one_to_one")
    if (
        len(consistency) != len(alternatives)
        or not consistency.different.eq(consistency.exact_transition_differences).all()
    ):
        raise ValueError("Variant block summaries do not conserve archived transition differences")
    reference_sizes = all_sample[all_sample.strategy.eq("temporal") & all_sample.seed.eq(11)]
    sample_ranges = []
    for family in FAMILIES:
        ranged = alternatives.loc[alternatives.family.eq(family), "variant_net"]
        baseline_net = int(
            reference_sizes.loc[reference_sizes.family.eq(family), "variant_net"].iloc[0]
        )
        sample_ranges.append(
            f"{family} has a seed-11 baseline net count of {baseline_net:+d}, "
            f"with alternate fits ranging from {int(ranged.min()):+d} to {int(ranged.max()):+d}"
        )
    rows = []
    for f in FAMILIES:
        ss = seam[seam.family.eq(f)]
        gain_removed = int(
            ss.loc[
                (ss.transition % 10 == 1) & (ss.transition // 10 != 1), "quarantined_overlap"
            ].sum()
        )
        loss_removed = int(
            ss.loc[
                (ss.transition // 10 == 1) & (ss.transition % 10 != 1), "quarantined_overlap"
            ].sum()
        )
        rows.append(
            {
                "family": f,
                "withheld_common_centers": rob["seam_centers_in_C"],
                "gain_pixels_withheld": gain_removed,
                "loss_pixels_withheld": loss_removed,
                "net_km2_after_withholding": float(first.loc[f, "net_km2"])
                - (gain_removed - loss_removed) * 0.0001,
            }
        )
    docs["UNCERTAINTY_AND_LIMITATIONS"] = (
        "Scores are the archived maximum of uncalibrated RF class outputs. No class-wise score mosaics were saved, "
        "so entropy or class-score margin is unavailable over the study area. For each family we stratified by the lower "
        "of its two endpoint scores: low <0.50, intermediate [0.50, 0.70), high ≥0.70. Higher scores describe model behavior.\n\n"
        + "#### Score strata within all predicted change\n\n"
        + md(score_summary)
        + "\n\n#### Minimum mapping unit (MMU)\n\nSame-code patches use four-neighbor adjacency even across tile seams. "
        "The sensitivity layer flags whole components under 4, 9 or 25 pixels. The primary transition rasters retain all prediction centers. "
        "The experiment measures how many changed centers and built-up events would be withheld.\n\n"
        + md(mmu)
        + "\n\n#### Archived fractional-mask seam\n\nThe matched-footprint rule keeps supported centers. The exclusion sensitivity "
        f"withheld the {rob['seam_centers_in_C']} common centers from the archived {rob['seam_centers']} unique quarantine locations.\n\n"
        + md(rows)
        + "\n\n#### Diagnostic seed, label-recipe and geographic sensitivity\n\n"
        + f"Reapplied ten archived RF pairs without refitting, using the original predictors and 100-label budget. "
        f"The bounded unweighted draw used {sample['sites']:,} distinct common centers from {sample['blocks']} frozen spatial blocks "
        f"and {sample['authenticated_alphaearth_vectors']:,} authenticated AlphaEarth feature vectors. "
        f"The four archived baselines were reproduced at all {sample['baseline_verified_pixel_endpoints']:,} endpoints. "
        "The union-of-either-bare group includes sites where baseline or alternate assigns bare/open to either epoch. "
        "Alternative comparisons hold features and sample geometry fixed. Seed and label-recipe changes can also alter fitted training membership. "
        "The draw fixes the sampled geography. The block totals show where fitted-model substitutions change more of the "
        "sampled transition predictions. Seed and recipe changes can alter training-site geography together with class labels, "
        "so these comparisons cannot identify the isolated effect of candidate geography. "
        "No citywide extrapolation, independent validation or geographic uncertainty interval follows from the alternative-model draw.\n\n"
        + md(
            variants[
                [
                    "family",
                    "strategy",
                    "seed",
                    "group",
                    "sites",
                    "exact_transition_differences",
                    "stable_vs_change_differences",
                    "baseline_gain",
                    "variant_gain",
                    "baseline_loss",
                    "variant_loss",
                    "baseline_net",
                    "variant_net",
                ]
            ]
        )
        + "\n\nOn the bounded draw, "
        + ". ".join(sample_ranges)
        + ". These net counts concern the sampled centers.\n\n"
        + md(geographic)
        + "\n\nThe Phase 3 WorldCover comparison matched only **1 of 28** 2024 bare/open targets, using the 2021 product. "
        "The 2019 comparison matched 20 of 33 using the 2020 product. These are date-mismatched modeled comparisons that "
        "underline class-4 ambiguity. The bounded archived 1 km Sentinel seasonal replay changed 10.46%–14.11% of endpoint predictions. "
        "Four split-window runs reused the two frozen Sentinel endpoint models and respective January–April baselines. "
        "The decoded archives record whether a prediction changed. Reapplying the same archived model to the frozen "
        "baseline tile identifies sensitivity among baseline class-4 pixels. The archived differences do not encode the "
        "alternate class, so transitions into bare/open cannot be identified from these rasters.\n\n"
        + md(seasonal["details"]["results"])
        + "\n\n#### Within-year seasonal sensitivity by baseline class group\n\n"
        + md(seasonal_bare)
        + "\n\n#### Archived bare/open WorldCover context match counts\n\n"
        + md(context)
        + "\n\n#### Unusual transitions and dated imagery audit\n\n"
        + md(table("robustness", "transition_flags"))
        + f"\n\nSelected {dated['sites']} centers deterministically, aiming for two distinct blocks per targeted code. "
        f"Retrieved {dated['actual_contexts']} actual 21 × 21 neighborhoods and found {dated['clear_center_contexts']} clear centers "
        "under the Sentinel SCL 4/5/6/7 and Cloud Score+ cs_cdf ≥0.60 screen. The date selector prioritizes those SCL classes "
        "before ranking cs_cdf among assets with both products. Acquisition date, asset ID, center quality and clear fractions are preserved. "
        "On the RGB contact sheet, H31-1 retains a broad green-toned patch near the center in both scenes despite the selected "
        "water-to-built label. H13-2 shows a pronounced tone change at the sampled location. H41-1 develops a brighter elongated "
        "feature nearby. RGB contrast, mixed 10 m pixels and differing dates within the seasonal windows leave all twelve predictions unresolved. "
        "No WorldCover layer was used as same-year reference. [Cloud Score+ product documentation](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED)\n\n"
        + md(
            historical[
                [
                    "site_id",
                    "target_transition",
                    "year",
                    "acquired",
                    "center_scl",
                    "center_cs_cdf",
                    "valid_centers",
                    "clear_centers",
                    "assessment",
                ]
            ]
        )
        + "\n\n#### Scientific limitations\n\nThe study estimates classified map area. True classification and transition error, "
        "including omission and commission, remain unknown. We did not apply proxy-derived area adjustments or calculate confidence "
        "intervals for true built-up conversion. Results describe spatial predictions over a five-year interval. They do not establish "
        "the timing or causes of a particular conversion. Independent probability-sample reference data would be needed for "
        "reference-based area and error inference. [Olofsson et al., 2014](https://www.sciencedirect.com/science/article/pii/S0034425714000704)"
    )
    docs["VERIFICATION_HANDOFF"] = (
        f"{independent['completed_scientific_checks']} named scientific checks completed, with {independent['failed_checks']} failures. "
        f"The independent raster audit rederived every core product against actual source windows and sampled "
        f"{independent['audit_sample_rows']} geometry and code rows for standalone inspection. "
        "Decoding the original binary assets externally is needed to repeat the full-city equality and hash audit. "
        "The numerical tables and bounded rows here can be checked without local files.\n\n"
        + "\n".join(f"- PASS · {x}" for x in independent["checks"])
    )
    appendices = {
        "Paired score strata and transitions": scores,
        "Spatial MMU patch-size bins": table("robustness", "patch_size"),
        "Transition-specific MMU sensitivity": table("robustness", "mmu_sensitivity_by_transition"),
        "Seam exclusions by transition": seam,
        "Alternative model IDs and results": variants,
        "Alternative matrices": table("variants", "variant_transitions"),
        "Historical site coordinates, labels and paired scores": table(
            "robustness", "historical_sites"
        ),
        "Historical scene IDs and cloud evidence": historical,
    }
    return docs, appendices


def package(
    settings,
    integrity_path,
    change_path,
    spatial_path,
    robustness_path,
    variants_path,
    historical_path,
    verification_path,
    figures_path,
    tests_path,
):
    assets = [
        integrity_path,
        change_path,
        spatial_path,
        robustness_path,
        variants_path,
        historical_path,
        verification_path,
        figures_path,
    ]
    paths = dict(zip(STAGES, assets, strict=True))
    reports = {name: verify(settings, path, name) for name, path in paths.items()}
    for stage, dependencies in PARENTS.items():
        registered = {r["path"] for r in reports[stage]["inputs"]}
        if any(
            paths[name].relative_to(settings.root).as_posix() not in registered
            for name in dependencies
        ):
            raise ValueError(f"Phase 4 {stage} was derived from a different parent run")
    source = validate_source(settings, integrity_path)
    seasonal_path = settings.local(SEASONAL)
    seasonal = verify_manifest(settings, seasonal_path)
    smoke_path = next(
        settings.local(row["path"])
        for row in seasonal["inputs"]
        if Path(row["path"]).name.startswith("phase1_smoke_")
    )
    seasonal_bare, smoke_features = seasonal_by_baseline_class(
        settings, source, seasonal, verify_manifest(settings, smoke_path)
    )
    geographic_data, geographic_summary = variant_geography(
        pd.read_parquet(linked(settings, reports["variants"], "variant_samples.parquet"))
    )
    final_path = settings.local(ARCHIVE["evaluate_final"])
    context_path = linked(settings, verify_manifest(settings, final_path), "worldcover_context.csv")
    context_table = pd.read_csv(context_path)
    context = (
        context_table[context_table.target.eq(4)]
        .groupby(["year", "worldcover_year"], as_index=False)
        .agg(targets=("target", "size"), matched=("context_agreement", "sum"))
    )
    if context[["targets", "matched"]].values.tolist() != [[33, 20], [28, 1]]:
        raise ValueError("Archived WorldCover context figures no longer match Phase 3")
    history = tests_path.read_text(encoding="utf-8")
    test_pass = re.search(r"(\d+) passed in [\d.]+s", history)
    if (
        not test_pass
        or "All checks passed!" not in history
        or re.findall(r"Exit code: (\d+)", history) != ["0", "0", "0"]
    ):
        raise ValueError("Missing complete passing software verification transcript")
    archived_inputs = [
        *assets,
        tests_path,
        seasonal_path,
        smoke_path,
        *smoke_features,
        context_path,
    ]
    entrypoints = [settings.local("scripts/" + n) for n in ("phase4.py", "phase4_software.ps1")]
    code = (
        sorted(Path(__file__).parent.glob("*.py"))
        + entrypoints
        + [settings.local("tests/test_phase4.py")]
    )
    root = run_dir(settings, "dependency", archived_inputs, code)
    dep_name = (root / "manifest.json").relative_to(settings.root).as_posix()
    study_status = source["details"]["PHASE3_5_STATUS"]
    status = (
        "PHASE4_PROVISIONAL_COMPLETE" if study_status == "PENDING" else "PHASE4_VERIFIED_COMPLETE"
    )
    verification_stats = reports["verification"]["details"]
    captions = read_json(linked(settings, reports["figures"], "figure_index.json"))["figures"]
    raster_index = (
        linked(settings, reports["figures"], "qgis_phase4_layer_index.json")
        .relative_to(settings.root)
        .as_posix()
    )
    doc_bodies, appendices = _findings(
        settings, reports, seasonal, context, seasonal_bare, geographic_summary
    )
    supplements = []
    root.mkdir(parents=True, exist_ok=True)
    for filename, data in (
        ("archived_seasonal_by_baseline_class.csv", seasonal_bare),
        ("variant_block_sensitivity.csv", geographic_data),
    ):
        path = root / filename
        atomic_text(path, data.assign(scientific_wording=CAVEAT).to_csv(index=False))
        supplements.append(path)
    appendices["Bounded variant sensitivity by spatial block"] = geographic_data
    doc_bodies["VERIFICATION_HANDOFF"] += (
        f"\n\n#### Readiness decision\n\n**{status}**\n\n"
        f"Phase 3.5 dependency is {study_status}. This is an engineering and numerical decision for proxy-derived change. "
        f"The test suite passed {test_pass.group(1)} tests. Both Ruff checks passed. "
        "The source lineage and decisions above govern any future regeneration.\n\n"
        f"The dependency manifest is `{dep_name}`. Open the QGIS rasters and GeoPackage using `{raster_index}`. "
        "The associated layers include all four original class mosaics, 17 primary and matched GeoTIFFs, two MMU layers "
        "and the 500 m/2 km GeoPackage grids with hotspot attributes. The artifact index and consolidated audit list "
        "figure paths, captions and hashes.\n\n"
        "Run dependency validation before using a previous package. An upstream checksum or relevant Phase 3.5 decision change "
        "marks affected stages and files stale and emits a versioned correction record. Reconcile the scientific protocol "
        "and approved source hashes first. Run affected stages against the updated sources, record the new manifest IDs, "
        "rerun tests, regenerate the figures and package, and compare them with the archived provisional run. "
        "A new audit that changes mapping assumptions requires explicit source-gate reconciliation.\n\n"
        "#### Reproduction commands\n\n"
        + _commands(settings, paths, tests_path, dep_name)
        + "\n\nOnly the bounded alternative predictor and dated-context stages need the existing authenticated Earth Engine session "
        "when their artifacts are absent. This is an exploratory Phase 4 record."
    )
    for key, body in doc_bodies.items():
        atomic_text(root / f"PHASE4_{key}.md", f"# Phase 4 — {TITLES[key]}\n\n{CAVEAT}\n\n{body}\n")
    stage_table = [
        {
            "stage": n,
            "path": p.relative_to(settings.root).as_posix(),
            "sha256": sha256_file(p),
            "run_id": reports[n]["run_id"],
            "status": reports[n]["status"],
            "files": len(reports[n]["outputs"]),
        }
        for n, p in paths.items()
    ]
    all_hashes = {
        row["path"]: row
        for report in reports.values()
        for row in report["inputs"] + report["outputs"]
    }
    nested = [seasonal]
    for row in source["details"]["registry"].values():
        nested.append(verify_manifest(settings, settings.local(row["city_manifest"])))
    for manifest in nested:
        for row in manifest["outputs"]:
            all_hashes[row["path"]] = row
            archived_inputs.append(settings.local(row["path"]))
    for p in [
        *code,
        seasonal_path,
        smoke_path,
        *smoke_features,
        context_path,
        tests_path,
        *supplements,
    ]:
        short = p.relative_to(settings.root).as_posix()
        all_hashes[short] = {"path": short, "sha256": sha256_file(p), "bytes": p.stat().st_size}
    source_contents = (
        "# Phase 4 Complete Verification\n\n"
        f"Prepared 2026-11-25 for **Tracking Bengaluru’s Urban Expansion and Its Thermal Footprint Using Satellite Embeddings**.\n\n"
        f"**{CAVEAT}**\n\n"
        + "\n\n".join(f"## {TITLES[key]}\n\n{body}" for key, body in doc_bodies.items())
        + "\n\n## Exact source and output hashes\n\n"
        + md(stage_table)
        + "\n\n#### All registered input, output and implementation file hashes\n\n"
        + csv_block(pd.DataFrame(sorted(all_hashes.values(), key=lambda v: v["path"])))
        + "\n\n#### Published figures\n\n"
        + md(captions)
        + "\n\n## Decoded pixel audit sample\n\nThe deterministic sample includes common valid centers and excluded temporal support. "
        "All coordinates are frozen UTM meters. Values of −9999 are missing source scores. The standalone file has the "
        "integer matrix evidence and bounded raster rows. Full pixelwise verification requires the registered binary files.\n\n"
        + csv_block(
            pd.read_csv(linked(settings, reports["verification"], "pixel_audit_samples.csv")).drop(
                columns=["scientific_wording"]
            )
        )
        + "\n\n## Algorithm excerpts\n\n"
        + "\n\n".join(
            "```python\n" + inspect.getsource(fn).rstrip() + "\n```"
            for fn in (
                core.populations,
                core.encode,
                core.histogram,
                core.joint_categories,
                core.overlap,
                spatial.sector,
                robustness.components,
                verification.reference_counts,
                verification.reference_pixel,
            )
        )
        + "\n\n## Regression-test evidence\n\n```text\n"
        + history.strip()
        + "\n```"
        + "\n\n## Deviations and corrections\n\nThe preliminary local spatial runner needed an explicit project root. "
        "The first figure run wrote provisional PNGs but stopped at an unregistered layer-index filename. "
        "The corrected renderer generates the index directly from verified raster specifications and registered paths. "
        "The first consolidated writer run caught a variable name collision before publication. "
        "The final manifest includes only the successful figure run. These corrections left the frozen Phase 3 maps and models intact. "
        "Publication plots use the already installed base Python Matplotlib with the project environment’s numeric/GIS libraries. "
        "Other methodological choices are versioned in the frozen Phase 4 configuration. No additional seasonal imagery was used "
        "to construct a fresh citywide change estimate.\n\n"
        + "\n\n".join(f"#### {title}\n\n{csv_block(table)}" for title, table in appendices.items())
        + "\n\n## Consolidated package checks\n\nThe generator reopens the UTF-8 file, verifies required sections, scientific wording, "
        "dependency status and byte limit, and records the byte size and SHA-256 alongside the versioned dependency manifest. "
        "All figures are referenced as files with captions and cryptographic checksums. "
        "The included counts and source identities are sufficient for text-based review without following local paths.\n"
    )
    archive = root / FILE
    atomic_text(archive, source_contents)
    file_check(archive, study_status)
    package_file = settings.local(FILE)
    atomic_text(package_file, source_contents)
    check = file_check(package_file, study_status)
    check_path = root / "package_checks.json"
    write_json(check_path, check)
    docs = []
    for key in TITLES:
        file = settings.local("docs/PHASE4_" + key + ".md")
        atomic_text(file, (root / file.name).read_text(encoding="utf-8"))
        docs.append(root / file.name)
    status_doc = (
        f"## 2026-11-25 · Phase 4 proxy-predicted land-cover change\n\n"
        f"**{status}** · Phase 3.5 {study_status}. {CAVEAT}\n\n"
        f"{verification_stats['completed_scientific_checks']} scientific checks and {test_pass.group(1)} tests passed. "
        f"{reports['figures']['details']['figures']} figures and the Phase 4 QGIS layer index are available. "
        "The scientific results use provisional proxy-supervised endpoint predictions.\n\n"
        "[Technical handoff](PHASE4_VERIFICATION_HANDOFF.md) · [Artifact index](PHASE4_ARTIFACT_INDEX.md) · "
        f"[Dependency manifest](../{dep_name}) · [Upload package](../{FILE})"
    )
    marker_append(settings.local("docs/PHASE_STATUS.md"), "status", status_doc)
    marker_append(
        settings.local("README.md"),
        "readme",
        "## Phase 4 land-cover transition analysis\n\n" + CAVEAT + "\n\n"
        "Use the Phase 4 commands for source integrity, exact pixel accounting, spatial analysis, "
        "sensitivity and dependency validation. [Method](docs/PHASE4_CHANGE_METHOD.md) · "
        "[Runbook](docs/PHASE4_VERIFICATION_HANDOFF.md) · [Artifact index](docs/PHASE4_ARTIFACT_INDEX.md)",
    )
    marker_append(
        settings.local("docs/DATA_DICTIONARY.md"),
        "dictionary",
        "## Phase 4 land-cover transitions\n\n"
        "Class and transition nodata are 0. Binary GeoTIFF nodata is 255 and valid no-event is 0. "
        "Mask C is the common four-map support. The GeoPackage includes 500 m cells, 2 km blocks and descriptive hotspot units. "
        "[Phase 4 methods](PHASE4_CHANGE_METHOD.md) · [Artifact index](PHASE4_ARTIFACT_INDEX.md)",
    )
    index = root / "PHASE4_ARTIFACT_INDEX.md"
    index_content = (
        "# Phase 4 artifact index\n\n"
        + CAVEAT
        + "\n\n"
        + md(stage_table)
        + (
            f"\n\n[QGIS layer index](../{raster_index}) · [Project handoff](PHASE4_VERIFICATION_HANDOFF.md) · "
            f"[Readiness](../{dep_name}) · [Consolidated audit](../{FILE})\n\n"
            + md(captions)
            + "\n"
        )
    )
    atomic_text(index, index_content)
    atomic_text(settings.local("docs/PHASE4_ARTIFACT_INDEX.md"), index_content)
    return finish(
        settings,
        root,
        "dependency",
        [*archived_inputs, *code],
        [archive, package_file, check_path, index, *docs, *supplements],
        {
            "stages": {n: p.relative_to(settings.root).as_posix() for n, p in paths.items()},
            "PHASE3_5_STATUS": study_status,
            "PHASE4_READINESS": status,
            "protocol": source["details"]["protocol"],
            "models": source["details"]["registry"],
            "budget": 100,
            "seed": 11,
            "label_strategy": "temporal",
            "mask_sha256": reports["change"]["details"]["mask_sha256"],
            "upstream_artifact_paths": sorted(
                row["path"] for manifest in nested[1:] for row in manifest["outputs"]
            ),
            "package": check,
            "completed_scientific_checks": verification_stats["completed_scientific_checks"],
            "failed_checks": verification_stats["failed_checks"],
            "pytest_passed": int(test_pass.group(1)),
            "phase35_contract": "reconcile Phase 3.5 dependencies before final scientific sign-off",
        },
    )
