"""Run Phase 7 final cross-check audit and generate the archival manifest."""

from __future__ import annotations

import argparse
from pathlib import Path

from bengaluru_gis.config import load_settings
from bengaluru_gis.reporting.final import run_phase7_final_audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    settings = load_settings(args.root)
    print(run_phase7_final_audit(settings))


if __name__ == "__main__":
    main()
