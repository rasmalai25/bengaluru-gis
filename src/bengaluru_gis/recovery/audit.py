"""Complete-population forensic audit of the unchanged Phase 1 products."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from ..features.spectral import S2_FEATURES
from ..provenance import make_manifest, write_json
from ..sampling.blocks import block_pixels
from . import water
from .common import CONTEXT, Study

QA = (
    "aoi",
    "common_features",
    "eligible",
    "dw_candidate",
    "dw_winner",
    "dw_probability",
    "dw_margin",
    "dw_agreement",
    "dw_days",
    "dw_quarters",
    "dw_exclusion",
    "s2_clear_days",
)
AUDIT_FIELDS = (
    *S2_FEATURES,
    "dw_probability",
    "dw_margin",
    "dw_agreement",
    "dw_days",
    "dw_quarters",
    "s2_clear_days",
    "bsi",
    "brightness",
)


def spectrum(d):
    numerator = d["B11"] + d["B4"] - d["B8"] - d["B2"]
    denominator = d["B11"] + d["B4"] + d["B8"] + d["B2"]
    bsi = np.divide(
        numerator, denominator, where=denominator > 1e-6, out=np.full_like(numerator, np.nan)
    )
    brightness = (d["B2"] + d["B3"] + d["B4"]) / 3
    return {"bsi": bsi, "brightness": brightness}


def bins(name):
    if name in ("NDVI", "NDBI", "MNDWI", "bsi"):
        return np.linspace(-1.00001, 1.00001, 61)
    if name in ("dw_probability", "dw_margin", "dw_agreement"):
        return np.linspace(0, 1.00001, 51)
    if name.endswith(("days", "quarters")):
        return np.arange(-0.5, 80.5, 1)
    return np.r_[np.linspace(0, 1, 51), 6.56]


def forensic(settings):
    study = Study.load(settings)
    root = study.location("forensic", [Path(__file__), Path(water.__file__)])
    result = root / "manifest.json"
    if result.is_file():
        from ..sampling.inputs import verify_manifest

        return result, verify_manifest(settings, result)["details"]
    cfg = settings.values
    spatial, experiment = cfg["spatial"], cfg["experiment"]
    distributions = defaultdict(lambda: None)
    density, method_rows = [], []
    summary = {}
    edges = {name: bins(name) for name in AUDIT_FIELDS}
    for year in settings.years:
        pools = defaultdict(list)
        totals = Counter()
        for tile in study.phase1.tiles.values():
            d = study.phase1.read(year, tile, study.grid, (*QA, *S2_FEATURES))
            d.update(spectrum(d))
            for block, iy, ix, pixels, _, keep in block_pixels(
                tile,
                d["aoi"] == 1,
                study.grid,
                study.blocks,
                spatial["block_m"],
                spatial["exclusion_m"],
            ):
                winner = d["dw_winner"][iy, ix]
                valid = d["common_features"][iy, ix] == 1
                eligible = d["eligible"][iy, ix] == 1
                original_water = eligible & (d["dw_candidate"][iy, ix] == 3)
                bare = winner == 4
                totals.update(
                    {
                        "aoi_pixels": len(pixels),
                        "common_pixels": int(valid.sum()),
                        "annual_bare_winners": int(bare.sum()),
                    }
                )
                density.append(
                    {
                        "year": year,
                        "block": block.identifier,
                        "quadrant": block.quadrant,
                        "split": block.split,
                        "aoi_pixels": len(pixels),
                        "bare_winners": int(bare.sum()),
                        "eligible_water": int(original_water.sum()),
                        "buffered_water": int((original_water & keep).sum()),
                    }
                )
                if block.split == "train" and (original_water & keep).any():
                    pools[block.identifier].append(pixels[original_water & keep])
                for group in np.unique(winner[valid]):
                    subset = valid & (winner == group)
                    for name in AUDIT_FIELDS:
                        values = d[name][iy[subset], ix[subset]]
                        counts = np.histogram(values, edges[name])[0]
                        key = year, block.quadrant, int(group), name
                        if distributions[key] is None:
                            distributions[key] = counts
                        else:
                            distributions[key] += counts
        pool = {key: np.concatenate(parts) for key, parts in pools.items()}
        references = pd.read_csv(study.baseline_dir / "feasibility.csv")
        observed = references[
            (references.year == year) & (references.label == 3) & (references.budget == 500)
        ]
        attempts = water.diagnose(pool, experiment["budgets"], experiment["seeds"])
        replay = {r["seed"]: r["selected"] for r in attempts if r["method"] == "frozen"}
        if replay != dict(zip(observed.seed, observed.selected, strict=True)):
            raise ValueError("Water forensic input or sampler does not reproduce the baseline")
        method_rows.extend({"year": year, **r} for r in attempts)
        summary[str(year)] = {
            **totals,
            "buffered_water_px": sum(map(len, pool.values())),
            "water_blocks": len(pool),
            "cap_only_500_upper_bound": sum(min(100, len(x)) for x in pool.values()),
            "ranges": {
                kind: [min(v), max(v)]
                for kind in sorted({r["method"] for r in attempts})
                for v in ([r["selected"] for r in attempts if r["method"] == kind],)
            },
        }
    histogram = [
        {
            "year": year,
            "quadrant": quadrant,
            "annual_winner": group,
            "field": name,
            "lower": float(a),
            "upper": float(b),
            "pixels": int(n),
        }
        for (year, quadrant, group, name), counts in distributions.items()
        for a, b, n in zip(edges[name][:-1], edges[name][1:], counts, strict=True)
    ]
    products = {
        "population_histograms.csv": histogram,
        "block_density.csv": density,
        "water_sampling_sensitivity.csv": method_rows,
    }
    paths = []
    for name, rows in products.items():
        path = root / name
        pd.DataFrame(rows).to_csv(path, index=False)
        paths.append(path)
    details = {
        "state": "REAL_DATA_UNREVIEWED",
        "summary": summary,
        "domain": "all shared valid pixels split by annual winner and quadrant",
        "diagnostics_only": True,
    }
    write_json(
        result,
        make_manifest(
            settings,
            stage="phase2a.forensic",
            status="PASSED",
            data_status="real",
            inputs=[*study.inputs, settings.local(CONTEXT)],
            outputs=paths,
            details=details,
        ),
    )
    return result, details
