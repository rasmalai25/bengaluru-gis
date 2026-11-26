"""Command line entry point for offline and remote readiness checks."""

import argparse
import json
import logging
import shutil
from pathlib import Path

from .config import ConfigError, load_settings
from .gee import catalog_report, credential_hints, run_check
from .provenance import environment, make_manifest, sha256_file, write_json

LOG = logging.getLogger("bengaluru_gis")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bengaluru GIS research foundation")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    parser.add_argument("--config", type=Path, help="TOML overrides, relative to root or absolute")
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser(
        "doctor", help="inspect local environment without contacting Earth Engine"
    )
    doctor.add_argument(
        "--init-paths", action="store_true", help="create configured artifact folders"
    )
    config = sub.add_parser("config", help="inspect study configuration")
    config.add_subparsers(dest="action", required=True).add_parser("validate")
    datasets = sub.add_parser("datasets", help="inspect registered datasets")
    ds = datasets.add_subparsers(dest="action", required=True)
    ds.add_parser("list", help="print official dataset registry")
    ds.add_parser("check", help="run Earth Engine checks and save a diagnostic manifest")
    from .acquisition.workflow import add_commands
    from .sampling.commands import add_commands as add_phase2

    add_commands(sub)
    add_phase2(sub)
    return parser


def _print(value: dict | list) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=True))


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        settings = load_settings(args.root, args.config)
        if args.command == "acquire":
            from .acquisition.workflow import run_command

            code, result = run_command(settings, args)
            _print(result)
            return code
        if args.command == "phase2":
            from .sampling.commands import run_command

            code, result = run_command(settings, args)
            _print(result)
            return code
        if args.command == "config":
            _print({"status": "PASSED", "years": settings.years})
            return 0
        if args.command == "doctor":
            if args.init_paths:
                settings.init_paths()
            packages = environment()
            _print(
                {
                    **packages,
                    "free_disk_bytes": shutil.disk_usage(settings.root).free,
                    "config": "PASSED",
                    "earth_engine_project_configured": bool(settings.ee_project),
                    "credential_hints": credential_hints(),
                    "remote": "NOT_CHECKED",
                    "study_boundary_sha256": sha256_file(settings.boundary)
                    if settings.boundary.is_file()
                    else None,
                    "independent_validation": "PENDING_REVIEW",
                }
            )
            return 0
        if args.action == "list":
            _print(catalog_report())
            return 0

        report = run_check(settings)
        path = settings.output("provenance", "phase0_earth_engine_latest.json")
        manifest = make_manifest(
            settings,
            stage="datasets.check",
            status=report["status"],
            data_status="diagnostic",
            inputs=[settings.boundary] if settings.boundary.is_file() else [],
            outputs=[],
            details=report,
        )
        history_path = path.with_name(f"ee_check_{manifest['run_id']}.json")
        write_json(history_path, manifest)
        write_json(path, manifest)
        _print({"report": str(path.relative_to(settings.root)), **report})
        return {"PASSED": 0, "FAILED": 1, "BLOCKED": 2}[report["status"]]
    except (ConfigError, OSError, ValueError) as exc:
        LOG.error("%s", exc)
        return 1
