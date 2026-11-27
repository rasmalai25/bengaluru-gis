"""Run Phase 5 stages end-to-end against explicit input manifests."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.phase5 import (
    check_earth_engine_gate,
    render_phase5_figures,
    run_associations_stage,
    run_dependency_gate,
    run_grid_stage,
    run_l9_sensitivity_stage,
    run_landsat_smoke_check,
    run_spatial_statistics_stage,
    run_thermal_and_angle_acquisition,
    verify_baseline_integrity,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="stage", required=True)

    sub.add_parser("gate")

    for name in ("ee-gate", "smoke", "acquire", "verify-baseline"):
        p = sub.add_parser(name)
        p.add_argument("--gate", required=True)

    gp = sub.add_parser("grid")
    gp.add_argument("--gate", required=True)
    gp.add_argument("--thermal", required=True)

    ap = sub.add_parser("associations")
    ap.add_argument("--grid-csv", required=True)
    ap.add_argument("--upstream", required=True)

    sp = sub.add_parser("spatial-stats")
    sp.add_argument("--grid-gpkg", required=True)
    sp.add_argument("--upstream", required=True)

    l9p = sub.add_parser("sensitivity")
    l9p.add_argument("--thermal", required=True)
    l9p.add_argument("--grid", required=True)

    srp = sub.add_parser("spatial-regression")
    srp.add_argument("--grid-gpkg", required=True)
    srp.add_argument("--upstream", required=True)

    fp = sub.add_parser("figures")
    fp.add_argument("--thermal", required=True)
    fp.add_argument("--grid", required=True)
    fp.add_argument("--associations", required=True)
    fp.add_argument("--spatial-stats", required=True)
    fp.add_argument("--sensitivity", default=None)
    fp.add_argument("--base-matplotlib", action="store_true")

    args = parser.parse_args()
    settings = load_settings(args.root)

    if args.stage == "gate":
        print(run_dependency_gate(settings))
    elif args.stage == "ee-gate":
        print(check_earth_engine_gate(settings, settings.local(args.gate)))
    elif args.stage == "smoke":
        print(run_landsat_smoke_check(settings, settings.local(args.gate)))
    elif args.stage == "acquire":
        print(run_thermal_and_angle_acquisition(settings, settings.local(args.gate)))
    elif args.stage == "grid":
        print(
            run_grid_stage(
                settings,
                gate_manifest=settings.local(args.gate),
                thermal_manifest=settings.local(args.thermal),
            )
        )
    elif args.stage == "associations":
        print(
            run_associations_stage(
                settings,
                settings.local(args.grid_csv),
                upstream_manifest=settings.local(args.upstream),
            )
        )
    elif args.stage == "spatial-stats":
        print(
            run_spatial_statistics_stage(
                settings,
                settings.local(args.grid_gpkg),
                upstream_manifest=settings.local(args.upstream),
            )
        )
    elif args.stage == "sensitivity":
        print(
            run_l9_sensitivity_stage(
                settings,
                thermal_manifest=settings.local(args.thermal),
                grid_manifest=settings.local(args.grid),
            )
        )
    elif args.stage == "figures":
        print(
            render_phase5_figures(
                settings,
                thermal_manifest=settings.local(args.thermal),
                grid_manifest=settings.local(args.grid),
                assoc_manifest=settings.local(args.associations),
                spatial_manifest=settings.local(args.spatial_stats),
                sensitivity_manifest=(
                    settings.local(args.sensitivity) if args.sensitivity else None
                ),
                use_base_matplotlib=args.base_matplotlib,
            )
        )
    elif args.stage == "verify-baseline":
        res = verify_baseline_integrity(settings, settings.local(args.gate))
        print(json.dumps(res, indent=2))
        if not res["passed"]:
            raise SystemExit(1)
    elif args.stage == "spatial-regression":
        import geopandas as gpd
        import pandas as pd

        from bengaluru_gis.phase5.common import verify_registered_artifact
        from bengaluru_gis.provenance import make_manifest, write_json
        from bengaluru_gis.spatial_statistics import build_grid_weights, compare_ols_sar_sem

        gpkg_p = settings.local(args.grid_gpkg)
        up_p = settings.local(args.upstream)
        verify_registered_artifact(settings, up_p, gpkg_p, "grid_v2")
        gdf = gpd.read_file(gpkg_p, layer="grid_500m_thermal")
        elig = gdf[gdf["eligible"].astype(bool)].copy().reset_index(drop=True)
        w = build_grid_weights(
            elig["grid_col"].to_numpy(),
            elig["grid_north"].to_numpy(),
            adjacency="queen",
            row_standardize=True,
            include_self=False,
        )
        rows = []
        for rel, xc, yc in (
            ("primary_ae_built_vs_anom_diff", "ae_built_delta", "anomaly_diff_c"),
            ("primary_s2_built_vs_anom_diff", "s2_built_delta", "anomaly_diff_c"),
            ("primary_angle_vs_anom_diff", "mean_embedding_angle", "anomaly_diff_c"),
            ("secondary_ae_gain_vs_lst2024", "ae_built_gain", "lst_2024_c"),
            ("secondary_s2_gain_vs_lst2024", "s2_built_gain", "lst_2024_c"),
        ):
            rows.extend(
                compare_ols_sar_sem(
                    elig[xc].to_numpy(),
                    elig[yc].to_numpy(),
                    w,
                    relationship=rel,
                    moran_perms=999,
                    seed=2703,
                )
            )
        out_csv = settings.local("outputs/provenance/spatial_regression_v2_sar_sem.csv")
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(out_csv, index=False)
        out_man = settings.local("outputs/provenance/spatial_regression_v2_manifest.json")
        write_json(
            out_man,
            make_manifest(
                settings,
                stage="phase5.spatial_regression_v2",
                status="PASSED",
                data_status="real",
                inputs=[gpkg_p, up_p],
                outputs=[out_csv],
                details={"n": len(elig), "models": ["SAR", "SEM"]},
            ),
        )
        print(out_csv)


if __name__ == "__main__":
    main()
