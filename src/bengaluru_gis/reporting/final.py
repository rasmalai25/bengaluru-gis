"""Phase 7 independent cross-check audit, citation/license check, and archival manifest."""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from scipy import stats

from ..datasets import REGISTRY
from ..phase5.common import load_phase5_config
from ..phase5.gate import verify_baseline_integrity
from ..provenance import make_manifest, sha256_file, write_json
from ..thermal.composite import NODATA_FLOAT
from .gis_bundle import FROZEN_PHASE5_GATE, validate_bundle_index

DEFAULT_BUNDLE_INDEX = "outputs/maps/phase6_v2/phase6_bundle_index.json"
DEFAULT_OUT_MANIFEST = "outputs/provenance/phase7_v2_archival_manifest.json"


def _manual_pearson(x: np.ndarray, y: np.ndarray) -> float:
    dx = x - np.mean(x)
    dy = y - np.mean(y)
    denom = float(np.sqrt(np.sum(dx * dx) * np.sum(dy * dy)))
    if denom <= 0.0:
        return float("nan")
    return float(np.sum(dx * dy) / denom)


def _manual_spearman(x: np.ndarray, y: np.ndarray) -> float:
    return _manual_pearson(stats.rankdata(x, method="average"), stats.rankdata(y, method="average"))


def _manual_block_bootstrap(
    x: np.ndarray, y: np.ndarray, blocks: np.ndarray, *, n_boot: int, seed: int
) -> tuple[float, float, float]:
    uniq = np.unique(blocks)
    n_blocks = len(uniq)
    grp_idx = [np.flatnonzero(blocks == b) for b in uniq]
    rng = np.random.default_rng(seed)
    rs = []
    for _ in range(n_boot):
        draw = rng.integers(0, n_blocks, size=n_blocks)
        idx = np.concatenate([grp_idx[i] for i in draw])
        r = _manual_pearson(x[idx], y[idx])
        if np.isfinite(r):
            rs.append(r)
    arr = np.asarray(rs, dtype="float64")
    ci_lo, ci_hi = np.percentile(arr, [2.5, 97.5])
    p_boot = float(
        (np.sum(np.abs(arr - np.mean(arr)) >= abs(_manual_pearson(x, y))) + 1) / (len(arr) + 1)
    )
    return float(ci_lo), float(ci_hi), p_boot


def _manual_queen_matrices(cols: np.ndarray, norths: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    c = cols[:, None]
    n = norths[:, None]
    adj = (np.abs(c - c.T) <= 1) & (np.abs(n - n.T) <= 1)
    w_binary_self = adj.astype("float64")
    w_no_self = w_binary_self.copy()
    np.fill_diagonal(w_no_self, 0.0)
    row_sums = w_no_self.sum(axis=1, keepdims=True)
    w_row_std = np.divide(w_no_self, row_sums, out=np.zeros_like(w_no_self), where=row_sums > 0)
    return w_row_std, w_binary_self


def _manual_morans_i(vals: np.ndarray, w_row_std: np.ndarray) -> float:
    n = len(vals)
    s0 = float(w_row_std.sum())
    z = vals - np.mean(vals)
    return float((n / s0) * ((z @ w_row_std @ z) / np.sum(z * z)))


def _manual_gi_star_z(vals: np.ndarray, w_binary_self: np.ndarray) -> np.ndarray:
    n = len(vals)
    mu = float(np.mean(vals))
    sigma = float(np.sqrt(np.mean(vals * vals) - mu * mu))
    wi_sum = w_binary_self.sum(axis=1)
    obs_sum = w_binary_self @ vals
    denom = sigma * np.sqrt((n * wi_sum - wi_sum * wi_sum) / (n - 1))
    return (obs_sum - mu * wi_sum) / denom


def _manual_by_fdr(p_vals: np.ndarray) -> np.ndarray:
    valid = np.isfinite(p_vals)
    m = int(np.count_nonzero(valid))
    out = np.full_like(p_vals, np.nan, dtype="float64")
    if m == 0:
        return out
    pv = p_vals[valid]
    order = np.argsort(pv)
    ranks = np.arange(1, m + 1, dtype="float64")
    h_m = float(np.sum(1.0 / ranks))
    scaled = pv[order] * (m * h_m / ranks)
    adj_sorted = np.minimum(1.0, np.minimum.accumulate(scaled[::-1])[::-1])
    adj = np.empty_like(adj_sorted)
    adj[order] = adj_sorted
    out[valid] = adj
    return out


def _manifest_output_path(settings, manifest_doc: dict, suffix: str) -> Path:
    for out in manifest_doc.get("outputs", []):
        if out["path"].endswith(suffix):
            return settings.local(out["path"])
    raise FileNotFoundError(f"Output ending with {suffix} not found in {manifest_doc['stage']}")


def run_phase7_final_audit(
    settings,
    *,
    bundle_rel: str = DEFAULT_BUNDLE_INDEX,
    out_rel: str = DEFAULT_OUT_MANIFEST,
    out_path: Path | None = None,
    gate_rel: str = FROZEN_PHASE5_GATE,
) -> Path:
    """Re-verify baseline hashes, validate Phase 6 v2 bundle, independently recompute Phase 5-7 checks."""
    bundle_path = settings.local(bundle_rel)
    bundle = validate_bundle_index(settings, bundle_path)
    bundle_dir = bundle_path.parent
    gate_path = settings.local(gate_rel)
    baseline_check = verify_baseline_integrity(settings, gate_path)
    if not baseline_check["passed"]:
        raise RuntimeError(f"Baseline integrity check failed: {baseline_check}")

    _, p5_cfg = load_phase5_config(settings)
    manifests = {
        k: json.loads((bundle_dir / v["path"]).read_text("utf-8"))
        for k, v in bundle["manifests"].items()
    }
    tables = {item["id"]: bundle_dir / item["path"] for item in bundle["tables"]}
    rasters = {item["id"]: bundle_dir / item["path"] for item in bundle["rasters"]}
    vectors = {item["id"]: bundle_dir / item["path"] for item in bundle["vectors"]}

    # 1. Source-reported frozen Phase 3 & Phase 4 summaries (explicitly NOT independently re-executed here)
    lc = pd.read_csv(tables["learning_curves"])
    rf_t = lc[
        (lc["method"] == "temporal") & (lc["classifier"] == "rf") & (lc["budget"].isin([50, 100]))
    ]
    p3_reported = {
        f"{int(r.year)}_{r.family}_b{int(r.budget)}": round(float(r.macro_f1_mean), 4)
        for r in rf_t.itertuples()
    }
    bu = pd.read_csv(tables["built_up"])
    bu_c = bu[bu["population"] == "common"]
    p4_reported = {f"{r.family}_net_km2": round(float(r.net_km2), 4) for r in bu_c.itertuples()}

    # 2. Independent 30 m Landsat 8 common-support thermal & anomaly identity recomputation
    with (
        rasterio.open(rasters["lst_2019_l8_c"]) as s19,
        rasterio.open(rasters["lst_2024_l8_c"]) as s24,
        rasterio.open(rasters["anomaly_2019_l8_c"]) as a19,
        rasterio.open(rasters["anomaly_2024_l8_c"]) as a24,
        rasterio.open(rasters["anomaly_diff_l8_c"]) as adiff,
        rasterio.open(rasters["common_valid_mask_l8"]) as cm,
    ):
        mask = cm.read(1) == 1
        t19 = s19.read(1)[mask].astype("float64")
        t24 = s24.read(1)[mask].astype("float64")
        an19 = a19.read(1)[mask].astype("float64")
        an24 = a24.read(1)[mask].astype("float64")
        andiff = adiff.read(1)[mask].astype("float64")
        if np.any(t19 == NODATA_FLOAT) or np.any(t24 == NODATA_FLOAT):
            raise RuntimeError("NoData pixel inside common_valid_mask_l8")
        mu19 = float(np.mean(t19))
        mu24 = float(np.mean(t24))
        expected_andiff = (t24 - mu24) - (t19 - mu19)
        anomaly_identity_err = float(
            max(
                np.max(np.abs((t19 - mu19) - an19)),
                np.max(np.abs((t24 - mu24) - an24)),
                np.max(np.abs(expected_andiff - andiff)),
            )
        )

    t_details = manifests["thermal"]["details"]
    thermal_diff = max(
        abs(mu19 - float(t_details["l8_mu_2019_c"])),
        abs(mu24 - float(t_details["l8_mu_2024_c"])),
    )
    if thermal_diff > 1e-4 or anomaly_identity_err > 1e-4:
        raise RuntimeError(
            f"Thermal 30m verification failed: thermal_diff={thermal_diff}, identity_err={anomaly_identity_err}"
        )

    # 3. Independent L9 matched-support 30 m recomputation
    l9_csv = pd.read_csv(tables["l9_sensitivity"])
    with (
        rasterio.open(
            _manifest_output_path(settings, manifests["thermal"], "valid_mask_2019_l8.tif")
        ) as v19,
        rasterio.open(
            _manifest_output_path(settings, manifests["thermal"], "valid_mask_2024_l8.tif")
        ) as v24_8,
        rasterio.open(
            _manifest_output_path(settings, manifests["thermal"], "valid_mask_2024_l9.tif")
        ) as v24_9,
        rasterio.open(
            _manifest_output_path(settings, manifests["thermal"], "valid_mask_2024_pooled.tif")
        ) as v24_p,
        rasterio.open(rasters["lst_2024_l8_c"]) as rl8,
        rasterio.open(rasters["lst_2024_l9_c"]) as rl9,
        rasterio.open(rasters["lst_2024_pooled_c"]) as rpool,
    ):
        matched_mask = (
            (v19.read(1) == 1) & (v24_8.read(1) == 1) & (v24_9.read(1) == 1) & (v24_p.read(1) == 1)
        )
        matched_means = {
            "landsat8_2024": float(np.mean(rl8.read(1)[matched_mask].astype("float64"))),
            "landsat9_2024": float(np.mean(rl9.read(1)[matched_mask].astype("float64"))),
            "pooled_l8_l9_2024": float(np.mean(rpool.read(1)[matched_mask].astype("float64"))),
        }
    l9_matched_rows = l9_csv[l9_csv["support_scope"] == "matched_all_variants"]
    l9_max_diff = max(
        abs(float(r.mean_lst_2024_c) - matched_means[r.variant])
        for r in l9_matched_rows.itertuples()
    )
    if l9_max_diff > 1e-4:
        raise RuntimeError(f"L9 matched-support 30m check failed: max_diff={l9_max_diff}")

    # 4. Independent 500 m Pearson, Spearman & 2 km block bootstrap recomputation from GeoPackage
    grid_gdf = gpd.read_file(vectors["grid_500m_thermal"], layer="grid_500m_thermal")
    elig = grid_gdf[grid_gdf["eligible"].astype(bool)].copy().reset_index(drop=True)
    blocks_arr = np.array(
        [
            f"b{int(c // 4)}_{int(r // 4)}"
            for c, r in zip(elig["grid_col"], elig["grid_north"], strict=True)
        ]
    )
    n_boot = int(p5_cfg["associations"]["bootstrap_repetitions"])
    b_seed = int(p5_cfg["associations"]["bootstrap_seed"])

    assoc_csv = pd.read_csv(tables["associations"])
    assoc_checks = {}
    assoc_max_diff = 0.0
    for rel_name, x_col, y_col in (
        ("primary_ae_built_vs_anom_diff", "ae_built_delta", "anomaly_diff_c"),
        ("primary_s2_built_vs_anom_diff", "s2_built_delta", "anomaly_diff_c"),
        ("primary_angle_vs_anom_diff", "mean_embedding_angle", "anomaly_diff_c"),
    ):
        sub = elig[[x_col, y_col]].to_numpy(dtype="float64")
        finite = np.isfinite(sub[:, 0]) & np.isfinite(sub[:, 1])
        xv, yv = sub[finite, 0], sub[finite, 1]
        r_man = _manual_pearson(xv, yv)
        rho_man = _manual_spearman(xv, yv)
        ci_lo, ci_hi, _ = _manual_block_bootstrap(
            xv, yv, blocks_arr[finite], n_boot=n_boot, seed=b_seed
        )
        row = assoc_csv[assoc_csv["relationship"] == rel_name].iloc[0]
        diff = max(
            abs(r_man - float(row["pearson_r"])),
            abs(rho_man - float(row["spearman_rho"])),
            abs(ci_lo - float(row["pearson_ci_low"])),
            abs(ci_hi - float(row["pearson_ci_high"])),
        )
        assoc_max_diff = max(assoc_max_diff, diff)
        assoc_checks[rel_name] = {
            "n": int(len(xv)),
            "pearson_r": round(r_man, 6),
            "spearman_rho": round(rho_man, 6),
            "pearson_ci_95": [round(ci_lo, 6), round(ci_hi, 6)],
            "max_abs_diff_vs_stage": float(diff),
        }
    if assoc_max_diff > 1e-4:
        raise RuntimeError(
            f"Association independent recomputation failed: max_diff={assoc_max_diff}"
        )

    # 5. Independent Global Moran's I & Local Gi* / BY FDR recomputation from grid coordinates
    hotspots_gdf = gpd.read_file(vectors["hotspots_gi_star_500m"], layer="hotspots_gi_star_500m")
    hotspots_gdf = hotspots_gdf.sort_values("grid_id").reset_index(drop=True)
    elig_sorted = elig.sort_values("grid_id").reset_index(drop=True)
    if list(hotspots_gdf["grid_id"]) != list(elig_sorted["grid_id"]):
        raise RuntimeError("grid_id mismatch between grid_500m_thermal and hotspots_gi_star_500m")

    w_std, w_self = _manual_queen_matrices(
        elig_sorted["grid_col"].to_numpy(dtype="int64"),
        elig_sorted["grid_north"].to_numpy(dtype="int64"),
    )
    moran_csv = pd.read_csv(tables["global_morans_i"])
    moran_checks = {}
    moran_max_diff = 0.0
    for var in ("ae_built_delta", "s2_built_delta", "mean_embedding_angle", "anomaly_diff_c"):
        vals = elig_sorted[var].to_numpy(dtype="float64")
        i_man = _manual_morans_i(vals, w_std)
        row = moran_csv[(moran_csv["variable"] == var) & (moran_csv["adjacency"] == "queen")].iloc[
            0
        ]
        diff = abs(i_man - float(row["morans_i"]))
        moran_max_diff = max(moran_max_diff, diff)
        moran_checks[var] = {"morans_i": round(i_man, 6), "max_abs_diff_vs_stage": float(diff)}
    if moran_max_diff > 1e-10:
        raise RuntimeError(f"Global Moran's I independent check failed: max_diff={moran_max_diff}")

    gi_max_diff = 0.0
    by_max_diff = 0.0
    gi_counts = {}
    for var in ("mean_embedding_angle", "anomaly_diff_c"):
        vals = elig_sorted[var].to_numpy(dtype="float64")
        gz_man = _manual_gi_star_z(vals, w_self)
        gz_rep = hotspots_gdf[f"{var}_gi_star"].to_numpy(dtype="float64")
        gi_diff = float(np.nanmax(np.abs(gz_man - gz_rep)))
        gi_max_diff = max(gi_max_diff, gi_diff)

        p_rep = hotspots_gdf[f"{var}_p"].to_numpy(dtype="float64")
        q_man = _manual_by_fdr(p_rep)
        q_rep = hotspots_gdf[f"{var}_q"].to_numpy(dtype="float64")
        by_diff = float(np.nanmax(np.abs(q_man - q_rep)))
        by_max_diff = max(by_max_diff, by_diff)
        gi_counts[var] = {k: int(v) for k, v in hotspots_gdf[f"{var}_dir"].value_counts().items()}

    if gi_max_diff > 1e-10 or by_max_diff > 1e-10:
        raise RuntimeError(
            f"Gi*/BY FDR independent check failed: gi_diff={gi_max_diff}, by_diff={by_max_diff}"
        )

    citations = [
        {
            "key": d.key,
            "identifier": d.identifier,
            "license": d.license,
            "catalog_url": d.catalog_url,
        }
        for d in REGISTRY
    ]

    inputs = [
        bundle_path,
        gate_path,
        *[tables[t] for t in tables],
        vectors["grid_500m_thermal"],
        vectors["hotspots_gi_star_500m"],
    ]
    out_path = out_path or settings.local(out_rel)
    details = {
        "final_status": "PHASE7_VERIFIED_WITH_PROXY_CAVEATS",
        "verification_basis": "INDEPENDENTLY_RECOMPUTED_WITH_UPSTREAM_CAVEATS",
        "independent_validation": bundle["independent_validation"],
        "baseline_integrity": baseline_check,
        "bundle_manifest_run_ids": {k: v["run_id"] for k, v in manifests.items()},
        "source_reported_phase3_4": {
            "verification_status": "SOURCE_REPORTED",
            "note": "Echoed from frozen Phase 3 and Phase 4 manifest CSV outputs without re-training.",
            "phase3_rf_temporal_proxy_macro_f1": p3_reported,
            "phase4_mask_c_net_built_km2": p4_reported,
        },
        "independently_verified_phase5_7": {
            "verification_status": "INDEPENDENTLY_VERIFIED",
            "thermal_common_support_30m": {
                "common_pixels_30m": int(np.count_nonzero(mask)),
                "mu_2019_c": round(mu19, 4),
                "mu_2024_c": round(mu24, 4),
                "delta_mu_c": round(mu24 - mu19, 4),
                "max_abs_diff_vs_manifest": float(thermal_diff),
                "anomaly_identity_max_abs_error": float(anomaly_identity_err),
            },
            "l9_matched_support_30m": {
                "matched_pixels_30m": int(np.count_nonzero(matched_mask)),
                "matched_mean_lst_2024_c": {k: round(v, 4) for k, v in matched_means.items()},
                "max_abs_diff_vs_csv": float(l9_max_diff),
            },
            "associations_500m": {
                "eligible_cells": int(len(elig)),
                "max_abs_diff_vs_csv": float(assoc_max_diff),
                "results": assoc_checks,
            },
            "spatial_autocorrelation_queen": {
                "max_abs_diff_vs_csv": float(moran_max_diff),
                "results": moran_checks,
            },
            "gi_star_and_by_fdr": {
                "gi_star_max_abs_diff": float(gi_max_diff),
                "by_fdr_max_abs_diff": float(by_max_diff),
                "direction_counts": gi_counts,
            },
        },
        "datasets_and_licenses": citations,
        "boundary_license": settings.values["boundary"]["license"],
        "boundary_sha256": sha256_file(settings.boundary),
    }
    manifest = make_manifest(
        settings,
        stage="phase7.final_audit_v2",
        status="PASSED",
        data_status="real",
        inputs=inputs,
        outputs=[],
        details=details,
    )
    write_json(out_path, manifest)
    return out_path
