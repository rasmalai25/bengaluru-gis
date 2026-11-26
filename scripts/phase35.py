"""Run the independent Phase 3.5 audit and validate its reconciled readiness."""

import argparse
import importlib
from pathlib import Path

from bengaluru_gis.config import load_settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("metrics", "labels", "imagery", "maps"):
        commands.add_parser(name)
    package = commands.add_parser("package")
    for name in ("metrics", "labels", "imagery", "maps", "tests"):
        package.add_argument("--" + name, required=True)
    val = commands.add_parser("validate")
    val.add_argument("--readiness", required=True)
    args = parser.parse_args()
    settings = load_settings(args.root)
    if args.command in ("package", "validate"):
        report = importlib.import_module("bengaluru_gis.phase35.report")
        if args.command == "package":
            paths = [
                settings.local(getattr(args, k))
                for k in ("metrics", "labels", "imagery", "maps", "tests")
            ]
            print(report.package(settings, *paths))
        else:
            print(report.validate(settings, settings.local(args.readiness)))
    else:
        module = importlib.import_module("bengaluru_gis.phase35." + args.command)
        print(module.analyze(settings))


if __name__ == "__main__":
    main()
