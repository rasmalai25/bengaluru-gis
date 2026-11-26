"""Fixed projected boundary and deterministic pixel-aligned tiles."""

import json
from dataclasses import asdict, dataclass
from math import ceil, floor

from affine import Affine
from pyproj import Transformer
from shapely.geometry import box, mapping, shape
from shapely.ops import transform

from ..config import Settings
from ..provenance import sha256_file

BOUNDARY_SHA256 = "424ed93d8f35a355b3519190bbdba0950c1b8e8da0d208c21ecec27c70f64349"


@dataclass(frozen=True)
class Grid:
    crs: str
    pixel_m: int
    origin_x: int
    origin_y: int

    @classmethod
    def from_settings(cls, settings: Settings) -> "Grid":
        spatial = settings.values["spatial"]
        return cls(spatial["crs"], spatial["pixel_m"], *spatial["origin_xy"])

    @property
    def transform(self) -> Affine:
        return Affine(self.pixel_m, 0, self.origin_x, 0, -self.pixel_m, self.origin_y)

    def projection(self, ee):
        return ee.Projection(self.crs, list(self.transform)[:6])


@dataclass(frozen=True)
class Tile:
    west: int
    south: int
    size_m: int

    @property
    def id(self) -> str:
        return f"e{self.west}_n{self.south}_m{self.size_m}"

    @property
    def bounds(self) -> tuple[int, int, int, int]:
        return self.west, self.south, self.west + self.size_m, self.south + self.size_m

    def shape(self, grid: Grid) -> tuple[int, int]:
        width, remainder = divmod(self.size_m, grid.pixel_m)
        if (
            remainder
            or width < 1
            or (self.west - grid.origin_x) % grid.pixel_m
            or (self.south - grid.origin_y) % grid.pixel_m
        ):
            raise ValueError(f"Tile {self.id} is not aligned to the grid")
        return width, width

    def transform(self, grid: Grid) -> Affine:
        self.shape(grid)
        return Affine(grid.pixel_m, 0, self.west, 0, -grid.pixel_m, self.south + self.size_m)

    def request_grid(self, grid: Grid) -> dict:
        width, height = self.shape(grid)
        a, b, c, d, e, f = list(self.transform(grid))[:6]
        return {
            "dimensions": {"width": width, "height": height},
            "affineTransform": dict(
                zip(
                    ("scaleX", "shearX", "translateX", "shearY", "scaleY", "translateY"),
                    (a, b, c, d, e, f),
                    strict=True,
                )
            ),
            "crsCode": grid.crs,
        }

    def record(self, grid: Grid) -> dict:
        return {
            **asdict(self),
            "id": self.id,
            "bounds": list(self.bounds),
            "pixel_grid": self.request_grid(grid),
        }


def study_geometry(settings: Settings, grid: Grid):
    if sha256_file(settings.boundary) != BOUNDARY_SHA256:
        raise ValueError("Phase 1 requires the frozen historical BBMP boundary checksum")
    document = json.loads(settings.boundary.read_text("utf-8"))
    polygon = shape(document["geometry"])
    projected = transform(Transformer.from_crs(4326, grid.crs, always_xy=True).transform, polygon)
    if not projected.is_valid or projected.is_empty:
        raise ValueError("Invalid projected BBMP geometry")
    return projected


def ee_geometry(ee, polygon, grid: Grid):
    return ee.Geometry(mapping(polygon), proj=grid.crs, geodesic=False)


def tiles_for(polygon, grid: Grid, size_m: int) -> list[Tile]:
    if size_m < grid.pixel_m or size_m % grid.pixel_m:
        raise ValueError("Tile size must be a positive multiple of analysis resolution")
    west, south, east, north = polygon.bounds
    tiles = []
    for y in range(floor((south - grid.origin_y) / size_m), ceil((north - grid.origin_y) / size_m)):
        for x in range(
            floor((west - grid.origin_x) / size_m), ceil((east - grid.origin_x) / size_m)
        ):
            tile = Tile(grid.origin_x + x * size_m, grid.origin_y + y * size_m, size_m)
            square = box(*tile.bounds)
            if square.intersects(polygon) and square.intersection(polygon).area > 0:
                tiles.append(tile)
    return tiles


def smoke_tiles(polygon, grid: Grid) -> list[Tile]:
    """Rank 1 km squares wholly inside the AOI with a 50 m QA halo."""
    return sorted(
        (
            tile
            for tile in tiles_for(polygon, grid, 1000)
            if polygon.covers(box(*tile.bounds).buffer(50))
        ),
        key=lambda tile: (box(*tile.bounds).centroid.distance(polygon.centroid), tile.id),
    )
