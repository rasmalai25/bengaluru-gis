"""Validated study defaults and project-local overrides."""

import os
import re
import tomllib
from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from pathlib import Path

from dotenv import dotenv_values

from .datasets import CLASS_CODES, INDICES, REGISTRY, S2_BANDS

PROJECT_ENV = "BENGALURU_EE_PROJECT"
DATA_DIRS = ("boundaries", "raw", "interim", "processed", "reference_labels")
OUTPUT_DIRS = ("maps", "figures", "tables", "models", "reports", "provenance")


class ConfigError(ValueError):
    """A configuration is missing or inconsistent."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(message)


def _merge(defaults: dict, overrides: dict, prefix: str = "") -> dict:
    merged = dict(defaults)
    for key, value in overrides.items():
        name = f"{prefix}{key}"
        _require(key in defaults, f"Unknown key: {name}")
        default = defaults[key]
        _require(type(value) is type(default), f"{name} must be {type(default).__name__}")
        merged[key] = _merge(default, value, name + ".") if isinstance(value, dict) else value
    return merged


def _increasing(values: list, field: str) -> None:
    _require(
        bool(values) and all(type(x) is int and x > 0 for x in values),
        f"{field} must contain positive integers",
    )
    _require(values == sorted(set(values)), f"{field} must be unique and increasing")


@dataclass(frozen=True)
class Settings:
    root: Path
    values: dict
    ee_project: str | None

    @property
    def years(self) -> tuple[int, ...]:
        return tuple(self.values["project"]["years"])

    def local(self, relative: str) -> Path:
        path = Path(relative)
        _require(bool(relative) and not path.anchor, "Artifact path must be project-relative")
        resolved = (self.root / path).resolve()
        _require(
            self.root in resolved.parents, f"Artifact path must stay under project root: {path}"
        )
        return resolved

    @property
    def boundary(self) -> Path:
        return self.local(self.values["boundary"]["path"])

    def output(self, *parts: str) -> Path:
        return self.local(str(Path(self.values["paths"]["outputs"], *parts)))

    def dates(self, year: int, window: str | None) -> tuple[str, str]:
        if window is None:
            return date(year, 1, 1).isoformat(), date(year + 1, 1, 1).isoformat()
        start, end = self.values["windows"][window]
        return date.fromisoformat(f"{year}-{start}").isoformat(), date.fromisoformat(
            f"{year}-{end}"
        ).isoformat()

    def init_paths(self) -> None:
        data_root = self.values["paths"]["data"]
        for path in (
            *(self.local(str(Path(data_root, part))) for part in DATA_DIRS),
            *(self.output(part) for part in OUTPUT_DIRS),
            self.boundary.parent,
        ):
            path.mkdir(parents=True, exist_ok=True)


def _validate(settings: Settings) -> None:
    cfg = settings.values
    _require(cfg["schema_version"] == 1, "schema_version must be 1")
    _require(settings.years == (2019, 2024), "Study years must be 2019 and 2024")
    _require(cfg["classes"] == CLASS_CODES, "Study class codes must match the dataset registry")
    _require(
        cfg["datasets"] == {d.key: d.identifier for d in REGISTRY},
        "Dataset identifiers must match the registered catalog and band schemas",
    )
    features = cfg["features"]
    _require(features["embedding_dimensions"] == 64, "AlphaEarth requires 64 dimensions")
    _require(tuple(features["sentinel_bands"]) == S2_BANDS, "Unexpected Sentinel band order")
    _require(tuple(features["indices"]) == INDICES, "Expected NDVI, NDBI and MNDWI")
    for year in settings.years:
        for name in cfg["windows"]:
            try:
                start, end = settings.dates(year, name)
            except (ValueError, TypeError) as exc:
                raise ConfigError(f"windows.{name} needs two valid MM-DD values") from exc
            _require(start < end, f"windows.{name}: start must precede end")
    spatial = cfg["spatial"]
    _require(spatial["crs"] == "EPSG:32643", "spatial.crs must be EPSG:32643")
    _require(
        spatial["pixel_m"] == 10 and spatial["grid_m"] == 500,
        "Use a 10 m analysis raster and 500 m cells",
    )
    _require(
        spatial["block_m"] > 2 * spatial["exclusion_m"] > 0
        and spatial["block_m"] % spatial["grid_m"] == 0
        and spatial["sample_spacing_m"] >= spatial["pixel_m"],
        "Block size must exceed twice the buffer and be a multiple of grid size",
    )
    origin = spatial["origin_xy"]
    _require(
        len(origin) == 2 and all(type(x) is int and x % 500 == 0 for x in origin),
        "origin_xy requires two integer coordinates aligned to 500 m",
    )
    bbox = cfg["boundary"]["diagnostic_bbox"]
    valid_bbox = (
        len(bbox) == 4
        and all(type(x) in (int, float) for x in bbox)
        and 76 <= bbox[0] < bbox[2] <= 79
        and 11 <= bbox[1] < bbox[3] <= 15
    )
    _require(valid_bbox, "boundary.diagnostic_bbox must be west, south, east, north near Bengaluru")
    for name in ("name", "source", "source_url", "license", "path"):
        _require(bool(cfg["boundary"][name].strip()), f"boundary.{name} is required")
    experiment = cfg["experiment"]
    for name in ("budgets", "seeds"):
        _increasing(experiment[name], f"experiment.{name}")
    seeds = experiment["seeds"] + [experiment[k] for k in experiment if k.endswith("_seed")]
    _require(
        len(set(seeds)) == len(seeds) and all(0 <= s < 2**32 for s in seeds),
        "Experiment seeds must be distinct unsigned 32-bit integers",
    )
    for name, value in cfg["quality"].items():
        if name.endswith(("_dates", "_quarters")):
            _require(value > 0, f"quality.{name} must be positive")
        elif name.endswith(("_k", "_km")):
            _require(0 < value < float("inf"), f"quality.{name} must be positive and finite")
        else:
            _require(0 < value <= 1, f"quality.{name} must be in (0, 1]")
    _require(cfg["quality"]["dw_min_quarters"] <= 4, "dw_min_quarters must be at most 4")
    _require(1 <= cfg["earth_engine"]["timeout_s"] <= 120, "timeout_s must be 1–120 seconds")
    _require(
        settings.ee_project is None
        or bool(re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", settings.ee_project)),
        f"{PROJECT_ENV} must be a Google Cloud project ID",
    )
    for relative in (*cfg["paths"].values(), cfg["boundary"]["path"]):
        settings.local(relative)


def load_settings(root: Path, config: Path | None = None) -> Settings:
    root = root.resolve()
    cfg = tomllib.loads(files("bengaluru_gis").joinpath("defaults.toml").read_text("utf-8"))
    selected = config if config is not None else root / "configs" / "local.toml"
    if not selected.is_absolute() and config is not None:
        selected = root / selected
    if config is not None or selected.exists():
        try:
            cfg = _merge(cfg, tomllib.loads(selected.read_text("utf-8")))
        except (OSError, ValueError) as exc:
            raise ConfigError(f"{selected}: {exc}") from exc
    dotenv = dotenv_values(root / ".env", interpolate=False)
    project = os.environ.get(PROJECT_ENV, dotenv.get(PROJECT_ENV)) or cfg["earth_engine"]["project"]
    settings = Settings(root, cfg, project.strip() or None)
    _validate(settings)
    return settings
