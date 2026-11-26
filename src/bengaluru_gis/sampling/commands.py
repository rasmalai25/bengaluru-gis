"""Phase 2 CLI, with human evidence requirements kept explicit."""

from pathlib import Path

from .inputs import DEFAULT_PHASE1, verify_manifest


def add_commands(subparsers):
    main = subparsers.add_parser("phase2", help="spatial sampling, review and classification")
    actions = main.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser(
        "prepare", help="freeze spatial splits, support and reviewer frames"
    )
    prepare.add_argument("--phase1", type=Path, default=DEFAULT_PHASE1)
    for action, log in (
        ("match", "retrieve both predictor families for supported samples"),
        ("context", "render genuine context and optionally check daily Dynamic World scores"),
        ("status", "read a Phase 2 preparation manifest"),
        ("supplement", "prepare separate samples from an approved, reviewed amendment"),
        ("replacements", "create blinded reserve reviewer assignments"),
        ("adjudicate", "freeze independent human reference records"),
        ("fit", "fit the frozen four-class mapping model if feasible"),
    ):
        parser = actions.add_parser(action, help=log)
        parser.add_argument("--prepare", type=Path, required=True)
        if action == "match":
            parser.add_argument("--workers", type=int, choices=range(1, 7), default=4)
            parser.add_argument("--probe", action="store_true")
        elif action == "context":
            parser.add_argument("--temporal", action="store_true")
        elif action == "supplement":
            parser.add_argument("--approval", type=Path, required=True)
            parser.add_argument("--reviewed", type=Path, required=True)
        elif action == "replacements":
            parser.add_argument("--replacements", type=Path, required=True)
        elif action == "adjudicate":
            parser.add_argument("--review1", type=Path, required=True)
            parser.add_argument("--review2", type=Path, required=True)
            parser.add_argument("--decisions", type=Path, required=True)
            parser.add_argument("--replacements", type=Path)
        elif action == "fit":
            parser.add_argument("--matched", type=Path, required=True)
            parser.add_argument("--year", type=int, choices=(2019, 2024), required=True)
            parser.add_argument("--family", choices=("alphaearth", "sentinel"), required=True)
            parser.add_argument("--model", choices=("rf", "linear", "knn"), default="rf")
    infer = actions.add_parser(
        "infer", help="resume prediction from a verified real four-class model"
    )
    infer.add_argument("--phase1", type=Path, default=DEFAULT_PHASE1)
    infer.add_argument("--model-dir", type=Path, required=True)
    infer.add_argument("--tile", action="append")


def run_command(settings, args):
    def local(path):
        return settings.local(str(path))

    if args.action == "prepare":
        from .workflow import prepare

        path, details = prepare(settings, local(args.phase1))
    elif args.action == "infer":
        from ..classification.inference import infer_city

        path, details = infer_city(
            settings, local(args.phase1), local(args.model_dir), tiles=args.tile
        )
        return int(bool(details["failed"])), {"manifest": str(path), **details}
    elif args.action == "status":
        path = local(args.prepare)
        details = verify_manifest(settings, path)["details"]
    elif args.action == "match":
        from .matched import extract

        path, details = extract(
            settings, local(args.prepare), workers=args.workers, probe=args.probe
        )
        return int(details["status"] != "PASSED"), {"manifest": str(path), **details}
    elif args.action == "context":
        from ..labels.context import create_context

        path, details = create_context(settings, local(args.prepare), temporal=args.temporal)
    elif args.action == "supplement":
        from ..labels.review_ops import prepare_supplement

        path, details = prepare_supplement(
            settings, local(args.prepare), local(args.approval), local(args.reviewed)
        )
    elif args.action == "replacements":
        from ..labels.review_ops import assign_replacements

        path = assign_replacements(settings, local(args.prepare), local(args.replacements))
        details = {"status": "PENDING_REVIEW"}
    elif args.action == "adjudicate":
        from ..labels.review_ops import adjudicate

        path = adjudicate(
            settings,
            local(args.prepare),
            [("R1", local(args.review1)), ("R2", local(args.review2))],
            local(args.decisions),
            local(args.replacements) if args.replacements else None,
        )
        details = {"status": "REVIEWED"}
    else:
        from ..classification.models import fit_research

        model, path = fit_research(
            settings, local(args.prepare), local(args.matched), args.family, args.model, args.year
        )
        details = {"status": "TRAINED", "model": str(model)}
    return 0, {"manifest": str(path), **details}
