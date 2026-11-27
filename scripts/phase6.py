"""Build and validate the portable Phase 6 QGIS bundle and dashboard manifest index."""

from __future__ import annotations

import argparse
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.gis_bundle import build_phase6_bundle, validate_bundle_index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="cmd", required=True)

    bp = sub.add_parser("bundle")
    bp.add_argument("--out", default="outputs/maps/phase6_v2")
    bp.add_argument("--gate", type=Path, default=None)
    bp.add_argument("--thermal", type=Path, default=None)
    bp.add_argument("--grid", type=Path, default=None)
    bp.add_argument("--associations", type=Path, default=None)
    bp.add_argument("--spatial-stats", type=Path, default=None)
    bp.add_argument("--sensitivity", type=Path, default=None)
    bp.add_argument("--figures", type=Path, default=None)

    vp = sub.add_parser("validate")
    vp.add_argument("--index", default="outputs/maps/phase6_v2/phase6_bundle_index.json")

    args = parser.parse_args()
    settings = load_settings(args.root)
    if args.cmd == "bundle":
        out = build_phase6_bundle(
            settings,
            out_rel=args.out,
            gate_manifest=args.gate,
            thermal_manifest=args.thermal,
            grid_manifest=args.grid,
            associations_manifest=args.associations,
            spatial_stats_manifest=args.spatial_stats,
            sensitivity_manifest=args.sensitivity,
            figures_manifest=args.figures,
        )
        print(out)
    elif args.cmd == "validate":
        validate_bundle_index(settings, settings.local(args.index))
        print("PASSED")


if __name__ == "__main__":
    main()
