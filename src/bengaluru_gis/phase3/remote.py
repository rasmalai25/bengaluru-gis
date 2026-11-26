"""Independent bounded authenticated controls and native daily reconstruction."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from ..acquisition.assets import group_dates
from ..acquisition.grid import ee_geometry
from ..acquisition.workflow import _connect
from ..datasets import DW_PROBABILITIES
from ..recovery.common import Study
from ..recovery.evidence import ANNUAL, grouped_probabilities
from ..recovery.seam import EE_BANDS, fetch, native_vector, score_graph, trace_assets
from ..sampling.inputs import read_json, verify_manifest
from .common import EVIDENCE, finish, run_dir

NODATA = -9999
TRANSECTS = (
    (765000, 1434950, 3650, 1),
    (765000, 1437060, 3650, 1),
    (765000, 1429600, 3650, 1),
    (765000, 1442800, 3650, 1),
)
WINDOWS = (
    (800140, 1435000, 7, 4),
    (782470, 1437520, 7, 4),
    (771000, 1434120, 7, 4),
    (791000, 1428010, 7, 4),
)


def aggregate(daily, quarter_numbers):
    """Average valid date mosaics within quarters, then average available quarters."""
    valid = (daily != NODATA).all(axis=1)
    if not np.array_equal(valid, (daily != NODATA).any(axis=1)):
        raise ValueError("Mismatch in native daily probability masks")
    if np.any(valid & (np.abs(daily.sum(axis=1, dtype="float64") - 1) > 2e-4)):
        raise ValueError("Native date probabilities are not normalized")

    def mean(a, good):
        count = good.sum(axis=0)
        ans = np.sum(np.where(good[:, None], a, 0), axis=0, dtype="float64")
        return np.divide(ans, count[None], out=np.full_like(ans, NODATA), where=count[None] > 0)

    quarters = np.stack(
        [
            mean(daily[np.array(quarter_numbers) == q], valid[np.array(quarter_numbers) == q])
            for q in range(4)
        ]
    )
    annual = mean(quarters, (quarters != NODATA).all(axis=1))
    valid_scores = np.stack([grouped_probabilities(row) for row in daily])
    bare_win = (valid_scores.argmax(axis=1) == 3) & valid
    return annual, quarters, valid.sum(0), bare_win.sum(0)


def city_controls(settings):
    study = Study.load(settings, full_hash=False)
    e_path = settings.local(EVIDENCE)
    manifest = verify_manifest(settings, e_path)
    root = run_dir(settings, "remote", [study.phase1.sources_path, e_path], [Path(__file__)])
    if (root / "manifest.json").exists():
        from .common import checked

        return root / "manifest.json", checked(settings, root / "manifest.json", "remote")[
            "details"
        ]
    evidence = {Path(row["path"]).stem: settings.local(row["path"]) for row in manifest["outputs"]}
    ee = _connect(settings, 240)
    p = study.grid.projection(ee)
    aoi = ee_geometry(ee, study.polygon, study.grid)
    catalog = read_json(study.phase1.sources_path)["details"]["years"]

    def yearly(year):
        records = catalog[str(year)]["dynamic_world"]["assets"]
        source = score_graph(ee, records, p).clip(aoi)
        stats = []
        for x, y, w, h in TRANSECTS:
            a = dict(
                zip(EE_BANDS, fetch(ee, study.grid, source, EE_BANDS, (x, y, w, h)), strict=True)
            )
            ok = a["native_probability"] != NODATA
            delta = np.abs(a["original_probability"] - a["native_probability"])
            corrected = np.abs(a["unweighted_probability"] - a["native_probability"])
            changed = np.argwhere(ok & (delta > 1e-6))
            stats.append(
                {
                    "year": year,
                    "y": y - 5,
                    "tested": int(ok.sum()),
                    "disagreement_centers_x": "|".join(
                        str(x + int(j) * 10 + 5) for _, j in changed
                    ),
                    "max_original_native": float(delta[ok].max(initial=0)),
                    "max_unweighted_native": float(corrected[ok].max(initial=0)),
                }
            )
        mosaics = group_dates(records)
        bands = []
        names = []
        for i, (_, scenes) in enumerate(mosaics):
            image = (
                ee.ImageCollection.fromImages([native_vector(ee, r["id"], p) for r in scenes])
                .mosaic()
                .setDefaultProjection(p)
            )
            keys = [f"d{i}_{n}" for n in DW_PROBABILITIES]
            names.extend(keys)
            bands.append(image.rename(keys))
        series = bands[0].addBands(bands[1:]).clip(aoi)
        observations = []
        for x, y, w, h in WINDOWS:
            daily = fetch(ee, study.grid, series, tuple(names), (x, y, w, h)).reshape(
                len(mosaics), 9, h, w
            )
            a, q, days, bare = aggregate(daily, [(int(d[5:7]) - 1) // 3 for d, _ in mosaics])
            for i, j in np.argwhere(days > 0):
                cx, cy = x + int(j) * 10 + 5, y - int(i) * 10 - 5
                tile = next(
                    t
                    for t in study.phase1.tiles.values()
                    if t.west <= cx < t.west + t.size_m and t.south <= cy < t.south + t.size_m
                )
                rr, cc = map(int, ((tile.south + tile.size_m - cy) // 10, (cx - tile.west) // 10))
                with rasterio.open(evidence[f"{year}_{tile.id}"]) as src:
                    from rasterio.windows import Window

                    source_pixel = src.read(window=Window(cc, rr, 1, 1))[:, 0, 0]
                    names_actual = src.descriptions
                residual = float(np.max(np.abs(a[:, i, j] - source_pixel[: len(ANNUAL)])))
                if residual > 2e-6:
                    raise ValueError(
                        f"Daily/quarter reconstruction differs at {year} {cx} {cy}: {residual}"
                    )
                bare_num = DW_PROBABILITIES.index("bare")
                ok_daily = daily[:, bare_num, i, j] != NODATA
                observations.append(
                    {
                        "year": year,
                        "x": cx,
                        "y": cy,
                        "days": int(days[i, j]),
                        "bare_win_days": int(bare[i, j]),
                        "published_bare_win_days": int(
                            source_pixel[names_actual.index("bare_days")]
                        ),
                        "bare_daily_peak": float(daily[ok_daily, bare_num, i, j].max()),
                        "bare_all_days_mean": float(daily[ok_daily, bare_num, i, j].mean()),
                        "bare_equal_quarter_annual": float(a[bare_num, i, j]),
                        **{f"bare_q{k + 1}": float(q[k, bare_num, i, j]) for k in range(4)},
                        "native_max_abs_error": residual,
                    }
                )
        trace = trace_assets(ee, study, records, p, year, (800175, 1434995))
        return stats, observations, trace

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(yearly, settings.years))
    tables = [pd.DataFrame([row for result in results for row in result[i]]) for i in range(3)]
    paths = []
    for name, table in zip(
        ("transects.csv", "daily_reconstruction.csv", "source_masks.csv"), tables, strict=True
    ):
        f = root / name
        table.to_csv(f, index=False)
        paths.append(f)
    transects, daily, trace = tables
    if transects.tested.sum() == 0 or daily.empty:
        raise ValueError("No authenticated controls")
    delta = float(transects.max_unweighted_native.max())
    if delta > 2e-6:
        raise ValueError("Unweighted group control is inconsistent with native probabilities")
    fractional = trace[(trace.native_mask > 0) & (trace.native_mask < 1)]
    if fractional.empty or not np.allclose(
        fractional.weighted_built, fractional.raw_built * fractional.native_mask, atol=1e-6
    ):
        raise ValueError("Native fractional-mask cause failed to reproduce")
    return finish(
        settings,
        root,
        "remote",
        [study.phase1.sources_path, e_path],
        paths,
        {
            "transect_centers": int(transects.tested.sum()),
            "daily_reconstruction_centers": len(daily),
            "native_fractional_masks": len(fractional),
            "max_unweighted_native_error": delta,
            "max_daily_reconstruction_error": float(daily.native_max_abs_error.max()),
            "daily_winner_disagreement_controls": int(
                daily.bare_win_days.ne(daily.published_bare_win_days).sum()
            ),
            "diagnostic_scope": "four city-spanning transects and four bounded date windows per year",
        },
    )
