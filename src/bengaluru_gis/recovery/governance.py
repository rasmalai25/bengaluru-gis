"""Phase 2B scope records for a human class-4 decision and independent water decision."""

from datetime import date

from ..provenance import sha256_file
from ..sampling.inputs import read_json
from .common import BASELINE, BASELINE_SHA
from .discovery import STRATEGY
from .records import verify

VERSION = "2.0"
WATER_STRATEGY = "scoped_water_decision_v1"
WATER_OPTIONS = (
    "retain_frozen_sampler",
    "diagnostic_sensitivity_only",
    "reviewed_water_frozen_sampler",
    "reviewed_water_plus_separate_sensitivity",
)
POLICY = "frozen_nested_spacing_and_caps"


def fields(settings, discovery, scope):
    return {
        "scope": scope,
        "strategy": STRATEGY if scope == "class4" else WATER_STRATEGY,
        "amendment_version": VERSION,
        "baseline_sha256": BASELINE_SHA,
        "baseline_config_sha256": read_json(settings.local(BASELINE))["config_sha256"],
        "discovery_sha256": sha256_file(discovery),
        "sampling_policy": POLICY,
    }


def decision_template(settings, discovery, scope):
    return {
        **fields(settings, discovery, scope),
        "status": "PROPOSED_ONLY",
        "approved_by": "",
        "approved_at": "",
        "decision_reference": "",
        "reviewed_classes": [4] if scope == "class4" else [],
        "allowed_years": [],
        "max_training_budget": None,
        "water_option": None,
    }


def _check(settings, path, discovery, scope):
    choice = read_json(path)
    exact = fields(settings, discovery, scope)
    if (
        choice.get("status") != "APPROVED"
        or any(choice.get(name) != val for name, val in exact.items())
        or any(
            not isinstance(choice.get(name), str) or not choice[name].strip()
            for name in ("approved_by", "approved_at", "decision_reference")
        )
    ):
        raise ValueError(f"PENDING HUMAN APPROVAL: {scope} needs a scoped signed decision")
    when = date.fromisoformat(choice["approved_at"])
    if when.isoformat() != choice["approved_at"] or when > date.today():
        raise ValueError("Approval date must be an actual past or current ISO date")
    years, ceiling = choice.get("allowed_years"), choice.get("max_training_budget")
    if (
        not isinstance(years, list)
        or not years
        or sorted(set(years)) != years
        or any(year not in settings.years for year in years)
        or type(ceiling) is not int
        or ceiling not in settings.values["experiment"]["budgets"]
    ):
        raise ValueError("Approval requires explicit allowed years and a frozen budget ceiling")
    unknown = set(choice) - {
        *exact,
        "status",
        "approved_by",
        "approved_at",
        "decision_reference",
        "reviewed_classes",
        "allowed_years",
        "max_training_budget",
        "water_option",
    }
    if unknown:
        raise ValueError(
            f"Unsupported approval conditions must be implemented explicitly: {sorted(unknown)}"
        )
    return choice


def scoped_approval(settings, discovery, class4, water=None):
    verify(settings, discovery, "phase2a.discovery")
    main = _check(settings, class4, discovery, "class4")
    if main["reviewed_classes"] != [4] or main.get("water_option") is not None:
        raise ValueError("Class-4 approval may authorize class 4 only")
    scopes = {4: {"years": main["allowed_years"], "budget": main["max_training_budget"]}}
    separate = None
    if water:
        separate = _check(settings, water, discovery, "water")
        option = separate.get("water_option")
        permits_review = option in WATER_OPTIONS[2:]
        if option not in WATER_OPTIONS or separate["reviewed_classes"] != (
            [3] if permits_review else []
        ):
            raise ValueError("The separate water choice and its reviewed class scope disagree")
        if permits_review:
            scopes[3] = {
                "years": separate["allowed_years"],
                "budget": separate["max_training_budget"],
            }
    return {
        **main,
        "reviewed_classes": sorted(scopes),
        "class_scopes": scopes,
        "water_decision": separate,
    }
