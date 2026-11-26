"""Catalog facts used by the diagnostics and feature schema."""

from dataclasses import dataclass

EMBEDDING_BANDS = tuple(f"A{i:02d}" for i in range(64))
S2_BANDS = ("B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B11", "B12")
INDICES = ("NDVI", "NDBI", "MNDWI")
DW_PROBABILITIES = (
    "water",
    "trees",
    "grass",
    "flooded_vegetation",
    "crops",
    "shrub_and_scrub",
    "built",
    "bare",
    "snow_and_ice",
)
# Indexed by the original Dynamic World label. None denotes an excluded class.
DW_TO_STUDY_CLASS = (3, 2, 2, None, 2, 2, 1, 4, None)
CLASS_CODES = {"built_up": 1, "vegetation": 2, "water": 3, "bare_open": 4}
LANDSAT_BANDS = ("ST_B10", "QA_PIXEL", "QA_RADSAT", "ST_QA", "ST_CDIST")
ST_SCALE_K = 0.00341802
ST_OFFSET_K = 149.0
CELSIUS_OFFSET = 273.15


@dataclass(frozen=True)
class Dataset:
    key: str
    identifier: str
    first_date: str
    end_exclusive: str | None
    nominal_m: int
    required_bands: tuple[str, ...]
    role: str
    license: str
    window: str | None = None
    processing_level: str | None = None

    @property
    def catalog_url(self) -> str:
        slug = self.identifier.replace("/", "_")
        return f"https://developers.google.com/earth-engine/datasets/catalog/{slug}"

    def applies(self, start: str, end: str) -> bool:
        return self.first_date < end and (self.end_exclusive is None or start < self.end_exclusive)


REGISTRY = (
    Dataset(
        "alphaearth",
        "GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL",
        "2017-01-01",
        "2025-01-01",
        10,
        EMBEDDING_BANDS,
        "annual representation",
        "CC BY 4.0",
    ),
    Dataset(
        "sentinel2",
        "COPERNICUS/S2_SR_HARMONIZED",
        "2017-03-28",
        None,
        10,
        (*S2_BANDS, "SCL"),
        "spectral baseline",
        "Copernicus Sentinel Data Terms",
        "sentinel",
    ),
    Dataset(
        "cloud_score",
        "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED",
        "2015-06-27",
        None,
        10,
        ("cs", "cs_cdf"),
        "Sentinel cloud and shadow QA",
        "CC BY 4.0",
        "sentinel",
    ),
    Dataset(
        "dynamic_world",
        "GOOGLE/DYNAMICWORLD/V1",
        "2015-06-27",
        None,
        10,
        (*DW_PROBABILITIES, "label"),
        "proxy labels",
        "CC BY 4.0",
    ),
    Dataset(
        "landsat8",
        "LANDSAT/LC08/C02/T1_L2",
        "2013-03-18",
        None,
        30,
        LANDSAT_BANDS,
        "primary LST in both years",
        "US public domain",
        "thermal",
        "L2SP",
    ),
    Dataset(
        "landsat9",
        "LANDSAT/LC09/C02/T1_L2",
        "2021-10-31",
        None,
        30,
        LANDSAT_BANDS,
        "2024 LST sensitivity",
        "US public domain",
        "thermal",
        "L2SP",
    ),
)
