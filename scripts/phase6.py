"""Build and validate the Phase 6 QGIS bundle and dashboard manifest index."""

from __future__ import annotations

import argparse
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.gis_bundle import build_phase6_bundle, validate_bundle_index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("bundle")
    vp = sub.add_parser("validate")
    vp.add_argument("--index", default="outputs/maps/phase6/phase6_bundle_index.json")
    args = parser.parse_args()
    settings = load_settings(args.root)
    if args.cmd == "bundle":
        print(build_phase6_bundle(settings))
    elif args.cmd == "validate":
        validate_bundle_index(settings, settings.local(args.index))
        print("PASSED")


if __name__ == "__main__":
    main()
