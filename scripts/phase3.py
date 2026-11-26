"""Versioned scientific audit, automated proxy fitting, evaluation, and map execution."""

import argparse
import json
import logging
from pathlib import Path

from bengaluru_gis.config import load_settings


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd())
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("audit").add_argument("--ee-report")
    sub.add_parser("remote")
    seasonal = sub.add_parser("seasonal")
    seasonal.add_argument("--models", required=True)
    scientific = sub.add_parser("spatial")
    for name in ("train", "calibration", "final"):
        scientific.add_argument(f"--{name}", required=True)
    draw = sub.add_parser("design")
    draw.add_argument("--audit", required=True)
    draw.add_argument("--split", choices=("train", "calibration", "final"), required=True)
    draw.add_argument("--unlock")
    paired = sub.add_parser("match")
    paired.add_argument("--design", required=True)
    paired.add_argument("--split", choices=("train", "calibration", "final"), required=True)
    paired.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    fit = sub.add_parser("train")
    fit.add_argument("--design", required=True)
    fit.add_argument("--features", required=True)
    fit.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    evaluation = sub.add_parser("evaluate")
    for name in ("models", "design", "features"):
        evaluation.add_argument(f"--{name}", required=True)
    evaluation.add_argument("--split", choices=("calibration", "final"), required=True)
    evaluation.add_argument("--unlock")
    gate = sub.add_parser("unlock")
    gate.add_argument("--models", required=True)
    gate.add_argument("--calibration", required=True)
    map_ = sub.add_parser("maps")
    map_.add_argument("--models", required=True)
    map_.add_argument("--smoke")
    map_.add_argument("--full", action="store_true")
    map_.add_argument("--workers", type=int, choices=range(1, 3), default=2)
    sub.add_parser("mosaics").add_argument("--maps", required=True)
    report = sub.add_parser("report")
    for name in ("audit", "remote", "feature-probe", "design", "models", "final", "spatial"):
        report.add_argument(f"--{name}", required=True)
    report.add_argument("--maps")
    report.add_argument("--seasonal")
    report.add_argument("--mosaics")
    report.add_argument("--verification")
    report.add_argument("--figure", action="append", default=[])
    return p


def run(settings, args):
    def local(name):
        value = getattr(args, name, None)
        return settings.local(value) if value else None

    if args.command == "audit":
        from bengaluru_gis.phase3.audit import audit

        return audit(settings, local("ee_report"))
    if args.command == "remote":
        from bengaluru_gis.phase3.remote import city_controls

        return city_controls(settings)
    if args.command == "seasonal":
        from bengaluru_gis.phase3.seasonal import seasonal

        return seasonal(settings, local("models"))
    if args.command == "spatial":
        from bengaluru_gis.phase3.spatial import spatial

        return spatial(settings, *(local(key) for key in ("train", "calibration", "final")))
    if args.command == "mosaics":
        from bengaluru_gis.phase3.mosaics import mosaics

        return mosaics(settings, local("maps"))
    if args.command == "design":
        from bengaluru_gis.phase3.design import design

        return design(settings, local("audit"), args.split, local("unlock"))
    if args.command == "match":
        from bengaluru_gis.phase3.matching import match

        return match(settings, local("design"), args.split, args.workers)
    if args.command in ("train", "unlock"):
        from bengaluru_gis.phase3.experiment import train, unlock

        if args.command == "unlock":
            return unlock(settings, local("models"), local("calibration"))
        return train(settings, local("design"), local("features"), args.workers)
    if args.command == "evaluate":
        from bengaluru_gis.phase3.metrics import evaluate

        return evaluate(
            settings,
            local("models"),
            local("design"),
            local("features"),
            args.split,
            local("unlock"),
        )
    if args.command == "report":
        from bengaluru_gis.phase3.reporting import reporting

        return reporting(
            settings,
            *(
                local(key)
                for key in (
                    "audit",
                    "remote",
                    "feature_probe",
                    "design",
                    "models",
                    "final",
                    "spatial",
                )
            ),
            maps=local("maps"),
            seasonal=local("seasonal"),
            mosaics=local("mosaics"),
            verification=local("verification"),
            figures=[settings.local(p) for p in args.figure],
        )
    from bengaluru_gis.phase3.mapping import maps

    return maps(
        settings, local("models"), full=args.full, smoke_path=local("smoke"), workers=args.workers
    )


def main():
    logging.basicConfig(level=logging.WARNING)
    args = parser().parse_args()
    path, details = run(load_settings(args.root), args)
    print(json.dumps({"manifest": str(path), **details}, ensure_ascii=True, indent=2), flush=True)


if __name__ == "__main__":
    main()
