"""Size-stratified transition patches, quarantined seam replay, and historical site draw."""

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol, xy
from scipy.ndimage import generate_binary_structure, label

from .common import CAVEAT, FAMILIES, finish, linked, run_dir, verify
from .core import AREA, CODES, _source_files, settings_config
from .integrity import validate_source

SUSPICIOUS = (12, 13, 14, 21, 31, 41)


def components(mask):
    labels, n = label(mask, structure=generate_binary_structure(2, 1), output=np.int32)
    counts = np.bincount(labels.ravel(), minlength=n + 1)
    counts[0] = 0
    return labels, counts


def patch_bins(counts, limits):
    edges = (1, *limits)
    return [
        (lo, hi, int(take.sum()), int(counts[take].sum()))
        for lo, hi in zip(edges, (*limits, None), strict=True)
        for take in [(counts >= lo) & (counts < hi) if hi else counts >= lo]
    ]


def select_site(candidates, grid, seed, excluded, previous):
    rng = np.random.default_rng(seed)
    # Rank a reproducible ordering of grid centers and require separate 2 km blocks.
    order = rng.permutation(len(candidates))
    for i in order:
        rr, cc = map(int, candidates[i])
        x, y = xy(grid, rr, cc)
        block = (int(x // 2000), int(y // 2000))
        if (rr, cc) not in excluded and block not in previous:
            return rr, cc, x, y, block
    return None


def analyze(settings, integrity_path, changes_path, spatial_path):
    gate = validate_source(settings, integrity_path)
    change = verify(settings, changes_path, "change")
    spatial = verify(settings, spatial_path, "spatial")
    config, cfg = settings_config(settings)
    seam_path = settings.local(gate["details"]["quarantine"])
    block_data = pd.read_csv(linked(settings, spatial, "transition_by_block.csv"))
    inputs = [integrity_path, changes_path, spatial_path, config, seam_path]
    root = run_dir(settings, "robustness", inputs, [Path(__file__)])
    manifest = root / "manifest.json"
    if manifest.is_file():
        verify(settings, manifest, "robustness")
        return manifest
    root.mkdir(parents=True, exist_ok=True)
    with rasterio.open(linked(settings, change, "mask_C.tif")) as src:
        valid = src.read(1) == 1
        profile = src.profile
        affine = src.transform
    maps = {}
    for family in FAMILIES:
        with rasterio.open(linked(settings, change, f"{family}_transition.tif")) as src:
            maps[family] = np.where(valid, src.read(1), 0)
    seam = pd.read_csv(seam_path).drop_duplicates(["x", "y"])
    seam_rows, seam_cols = rowcol(affine, seam.x, seam.y)
    quarantined = np.zeros(valid.shape, bool)
    quarantined[seam_rows, seam_cols] = True
    seam_common = int((quarantined & valid).sum())
    limits = cfg["mmu_pixels"]
    sizes, mmu, flags, sites, seam_report, outputs = [], [], [], [], [], []
    scores = []
    for p in _source_files(settings, gate, scores=True):
        with rasterio.open(p) as src:
            scores.append(src.read(1))
    for f, transitions in maps.items():
        other = maps[FAMILIES[1 - FAMILIES.index(f)]]
        flagged = np.where(valid, 0, 255).astype("uint8")
        raw_total = int(((transitions // 10 != transitions % 10) & valid).sum())
        for code in CODES:
            here = transitions == code
            n = int(here.sum())
            if code // 10 != code % 10:
                labs, count = components(here)
                for level, (lo, hi, patches, pixels) in enumerate(
                    patch_bins(count, limits), start=1
                ):
                    sizes.append(
                        {
                            "family": f,
                            "transition": code,
                            "minimum_pixels": lo,
                            "maximum_pixels_inclusive": hi - 1 if hi else None,
                            "patches": patches,
                            "pixels": pixels,
                        }
                    )
                    if hi:
                        mark = (count >= lo) & (count < hi)
                        flagged[mark[labs]] = level
                for limit in limits:
                    removed = (count > 0) & (count < limit)
                    pixels = int(count[removed].sum())
                    mmu.append(
                        {
                            "family": f,
                            "transition": code,
                            "minimum_pixels": limit,
                            "raw_changed_pixels_transition": n,
                            "all_raw_changed_pixels": raw_total,
                            "removed_patches": int(removed.sum()),
                            "removed_pixels": pixels,
                            "retained_pixels": n - pixels,
                            "removed_gain": pixels if code % 10 == 1 else 0,
                            "removed_loss": pixels if code // 10 == 1 else 0,
                        }
                    )
            seam_report.append(
                {
                    "family": f,
                    "transition": code,
                    "common_pixels": n,
                    "quarantined_overlap": int((here & quarantined).sum()),
                    "unique_quarantined_centers": len(seam),
                    "common_quarantined_centers": seam_common,
                }
            )
            if code in SUSPICIOUS:
                i = 2 * FAMILIES.index(f)
                paired_min = np.minimum(scores[i][here], scores[i + 1][here])
                significant = block_data[(block_data.family == f) & (block_data.transition == code)]
                peak = significant.sort_values(
                    ["pixels", "block_id"], ascending=[False, True]
                ).head(3)
                same = int((here & (other == code)).sum())
                flags.append(
                    {
                        "family": f,
                        "transition": code,
                        "common_pixels": n,
                        "common_km2": n * AREA,
                        "same_transition_both": same,
                        "fraction_same_given_family": same / n if n else None,
                        "low_score_pixels": int((paired_min < cfg["score_cutpoints"][0]).sum()),
                        "high_score_pixels": int((paired_min >= cfg["score_cutpoints"][1]).sum()),
                        "top_3_blocks": " | ".join(
                            f"{r.block_id} ({r.pixels})" for r in peak.itertuples()
                        ),
                        "review_status": "unresolved model-predicted transition",
                    }
                )
        dest = root / f"{f}_minimum_mapping_unit.tif"
        temp = dest.with_suffix(".partial.tif")
        with rasterio.open(temp, "w", **profile) as out:
            out.write(flagged, 1)
            out.set_band_description(
                1, "Same-transition four-neighbor patch-size exclusion code (C)"
            )
            out.update_tags(
                scientific_wording=CAVEAT,
                analysis="bbmp_proxy_change_v1",
                categories="0=unchanged or patch >=25; 1=<4; 2=4–8; 3=9–24; 255=outside C",
            )
        with rasterio.open(temp) as out:
            if (
                not np.array_equal(out.read(1), flagged)
                or out.transform != affine
                or out.nodata != 255
            ):
                raise ValueError("Patch GeoTIFF failed roundtrip")
        temp.replace(dest)
        outputs.append(dest)
    chosen = set()
    for code in SUSPICIOUS:
        blocks = set()
        for i in range(cfg["historical_check_sites_per_transition"]):
            f = FAMILIES[i % 2]
            for trial in (f, FAMILIES[1 - FAMILIES.index(f)]):
                site = select_site(
                    np.argwhere(maps[trial] == code),
                    affine,
                    cfg["sensitivity_sample_seed"] + 10 * code + i,
                    chosen,
                    blocks,
                )
                if site is not None:
                    break
            if site is None:
                continue
            rr, cc, x, y, block = site
            chosen.add((rr, cc))
            blocks.add(block)
            sites.append(
                {
                    "site_id": f"H{code}-{i + 1}",
                    "selected_family": trial,
                    "target_transition": code,
                    "row": rr,
                    "col": cc,
                    "x": x,
                    "y": y,
                    "grid_col_2km": block[0],
                    "grid_north_2km": block[1],
                    **{f"{name}_transition": int(a[rr, cc]) for name, a in maps.items()},
                    **{
                        f"{name}_score_{year}": float(scores[2 * j + k][rr, cc])
                        for j, name in enumerate(FAMILIES)
                        for k, year in enumerate((2019, 2024))
                    },
                }
            )
    frame = pd.DataFrame(mmu)
    totals = frame.groupby(["family", "minimum_pixels"], as_index=False).agg(
        raw_changed_pixels=("all_raw_changed_pixels", "first"),
        removed_patches=("removed_patches", "sum"),
        removed_pixels=("removed_pixels", "sum"),
        removed_gain=("removed_gain", "sum"),
        removed_loss=("removed_loss", "sum"),
    )
    totals["retained_changed_pixels"] = totals.raw_changed_pixels - totals.removed_pixels
    totals["changed_fraction_removed"] = totals.removed_pixels / totals.raw_changed_pixels
    for name, rows in (
        ("patch_size", sizes),
        ("mmu_sensitivity_by_transition", mmu),
        ("mmu_sensitivity", totals),
        ("transition_flags", flags),
        ("seam_sensitivity", seam_report),
        ("historical_sites", sites),
    ):
        dest = root / (name + ".csv")
        pd.DataFrame(rows).assign(scientific_wording=CAVEAT).to_csv(dest, index=False)
        outputs.append(dest)
    return finish(
        settings,
        root,
        "robustness",
        inputs,
        outputs,
        {
            "scope": "C",
            "connectivity": 4,
            "thresholds_pixels": limits,
            "seam_centers": len(seam),
            "seam_centers_in_C": seam_common,
            "historical_sites": len(sites),
            "classes_retained_in_primary": True,
        },
    )
