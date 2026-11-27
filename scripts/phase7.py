"""Run Phase 7 independent final cross-check audit and generate the v2 archival manifest."""

from __future__ import annotations

import argparse
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.final import (
    DEFAULT_BUNDLE_INDEX,
    DEFAULT_OUT_MANIFEST,
    run_phase7_final_audit,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--bundle", default=DEFAULT_BUNDLE_INDEX)
    parser.add_argument("--out", default=DEFAULT_OUT_MANIFEST)
    args = parser.parse_args()
    settings = load_settings(args.root)
    print(run_phase7_final_audit(settings, bundle_rel=args.bundle, out_rel=args.out))


if __name__ == "__main__":
    main()
