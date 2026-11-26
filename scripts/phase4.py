"""Run versioned Phase 4 stages against explicit input manifests."""

import argparse
import importlib
import sys
from pathlib import Path

from bengaluru_gis.config import load_settings

STAGES = {
    "integrity": ("integrity", "source_gate", ()),
    "change": ("core", "compute", ("integrity",)),
    "spatial": ("spatial", "analyze", ("integrity", "change")),
    "robustness": ("robustness", "analyze", ("integrity", "change", "spatial")),
    "variants": ("variants", "analyze", ("integrity", "change")),
    "historical": ("historical", "analyze", ("integrity", "robustness")),
    "verification": (
        "verification",
        "analyze",
        ("integrity", "change", "spatial", "robustness", "variants", "historical"),
    ),
    "figures": (
        "figures",
        "render",
        ("integrity", "change", "spatial", "robustness", "historical"),
    ),
    "package": (
        "reporting",
        "package",
        (
            "integrity",
            "change",
            "spatial",
            "robustness",
            "variants",
            "historical",
            "verification",
            "figures",
            "tests",
        ),
    ),
    "validate": ("verification", "validate_dependencies", ("dependency",)),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="stage", required=True)
    for stage, (_, _, inputs) in STAGES.items():
        sub = commands.add_parser(stage)
        for name in inputs:
            sub.add_argument("--" + name, required=True)
        if stage == "figures":
            sub.add_argument(
                "--base-matplotlib",
                action="store_true",
                help="Use the existing Windows base Python's Matplotlib installation.",
            )
    args = parser.parse_args()
    settings = load_settings(args.root)
    module, function, inputs = STAGES[args.stage]
    obj = importlib.import_module("bengaluru_gis.phase4." + module)
    if getattr(args, "base_matplotlib", False):
        sys.path.append(str(Path(sys.base_prefix) / "Lib" / "site-packages"))
    print(getattr(obj, function)(settings, *[settings.local(getattr(args, k)) for k in inputs]))


if __name__ == "__main__":
    main()
