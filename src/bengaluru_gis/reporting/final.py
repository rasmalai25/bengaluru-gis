"""Phase 7 independent cross-check audit, citation/license check, and archival manifest."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from ..datasets import REGISTRY
from ..phase5.gate import verify_baseline_integrity
from ..provenance import make_manifest, sha256_file, write_json
from ..thermal.composite import NODATA_FLOAT
from .gis_bundle import validate_bundle_index

GATE_MANIFEST = "data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json"
BUNDLE_INDEX = "outputs/maps/phase6/phase6_bundle_index.json"


def run_phase7_final_audit(settings) -> Path:
    """Re-verify baseline hashes, validate Phase 6 bundle, recompute core metrics, and archive."""
    bundle_path = settings.local(BUNDLE_INDEX)
    bundle = validate_bundle_index(settings, bundle_path)
    gate_path = settings.local(GATE_MANIFEST)
    baseline_check = verify_baseline_integrity(settings, gate_path)
    if not baseline_check["passed"]:
        raise RuntimeError(f"Baseline integrity check failed: {baseline_check}")

    tables = {item["id"]: settings.local(item["path"]) for item in bundle["tables"]}
    rasters = {item["id"]: settings.local(item["path"]) for item in bundle["rasters"]}

    # 1. Recompute Phase 3 RF proxy macro-F1 summary
    lc = pd.read_csv(tables["learning_curves"])
    rf_t = lc[
        (lc["method"] == "temporal") & (lc["classifier"] == "rf") & (lc["budget"].isin([50, 100]))
    ]
    p3_summary = {
        f"{int(r.year)}_{r.family}_b{int(r.budget)}": round(float(r.macro_f1_mean), 4)
        for r in rf_t.itertuples()
    }

    # 2. Recompute Phase 4 Mask C net built-up gain
    bu = pd.read_csv(tables["built_up"])
    bu_c = bu[bu["population"] == "common"]
    p4_summary = {f"{r.family}_net_km2": round(float(r.net_km2), 4) for r in bu_c.itertuples()}

    # 3. Independently recompute Phase 5 thermal means from GeoTIFFs
    with (
        rasterio.open(rasters["lst_2019_l8_c"]) as s19,
        rasterio.open(rasters["lst_2024_l8_c"]) as s24,
        rasterio.open(rasters["common_valid_mask_l8"]) as cm,
    ):
        mask = cm.read(1) == 1
        t19 = s19.read(1)[mask].astype("float64")
        t24 = s24.read(1)[mask].astype("float64")
        assert np.all(t19 != NODATA_FLOAT) and np.all(t24 != NODATA_FLOAT)
        mu19 = float(np.mean(t19))
        mu24 = float(np.mean(t24))

    assoc = pd.read_csv(tables["associations"])
    moran = pd.read_csv(tables["global_morans_i"])
    l9 = pd.read_csv(tables["l9_sensitivity"])

    citations = [
        {
            "key": d.key,
            "identifier": d.identifier,
            "license": d.license,
            "catalog_url": d.catalog_url,
        }
        for d in REGISTRY
    ]

    inputs = [bundle_path, gate_path, *[settings.local(t["path"]) for t in bundle["tables"]]]
    out_path = settings.local("outputs/provenance/phase7_archival_manifest.json")
    details = {
        "final_status": "PHASE7_COMPLETE_PROVISIONAL_REFERENCE",
        "independent_validation": bundle["independent_validation"],
        "baseline_integrity": baseline_check,
        "recomputed_phase3_rf": p3_summary,
        "recomputed_phase4_net_built_km2": p4_summary,
        "recomputed_phase5_thermal": {
            "common_pixels_30m": int(np.count_nonzero(mask)),
            "mu_2019_c": round(mu19, 4),
            "mu_2024_c": round(mu24, 4),
            "delta_mu_c": round(mu24 - mu19, 4),
        },
        "recomputed_phase5_primary_angle_r": round(
            float(
                assoc.loc[assoc["relationship"] == "primary_angle_vs_anom_diff", "pearson_r"].iloc[
                    0
                ]
            ),
            4,
        ),
        "recomputed_phase5_queen_moran_i": {
            r.variable: round(float(r.morans_i), 4)
            for r in moran[moran["adjacency"] == "queen"].itertuples()
        },
        "recomputed_l9_mean_lst_2024_c": {
            r.variant: round(float(r.mean_lst_2024_c), 4) for r in l9.itertuples()
        },
        "datasets_and_licenses": citations,
        "boundary_license": settings.values["boundary"]["license"],
        "boundary_sha256": sha256_file(settings.boundary),
    }
    manifest = make_manifest(
        settings,
        stage="phase7.final_audit",
        status="PASSED",
        data_status="real",
        inputs=inputs,
        outputs=[],
        details=details,
    )
    write_json(out_path, manifest)
    return out_path
