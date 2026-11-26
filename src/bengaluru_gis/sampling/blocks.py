"""Frozen block allocation and exact point-to-block buffers."""

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256

import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import box

from ..acquisition.grid import Grid, tiles_for

SPLITS = ("train", "calibration", "final")


def ranked(seed: int, key: str) -> str:
    return sha256(f"{seed}:{key}".encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Block:
    identifier: str
    x: int
    y: int
    quadrant: str
    split: str
    bounds: tuple[int, int, int, int]


def allocate(polygon, grid: Grid, size_m: int, seed: int) -> dict[tuple[int, int], Block]:
    xmin, ymin, xmax, ymax = polygon.bounds
    middle_x, middle_y = (xmin + xmax) / 2, (ymin + ymax) / 2
    quadrants = defaultdict(list)
    for tile in tiles_for(polygon, grid, size_m):
        x = (tile.west - grid.origin_x) // size_m
        y = (tile.south - grid.origin_y) // size_m
        quadrant = ("N" if tile.south + size_m / 2 >= middle_y else "S") + (
            "E" if tile.west + size_m / 2 >= middle_x else "W"
        )
        quadrants[quadrant].append((f"b{x}_{y}", x, y, tile.bounds))
    blocks = {}
    for quadrant, entries in sorted(quadrants.items()):
        ordered = sorted(entries, key=lambda row: (ranked(seed, row[0]), row[0]))
        holdout = (len(ordered) + 2) // 5  # exact round-half-up of 20% for integer counts
        for rank, (identifier, x, y, bounds) in enumerate(ordered):
            split = "calibration" if rank < holdout else "final" if rank < 2 * holdout else "train"
            blocks[x, y] = Block(identifier, x, y, quadrant, split, bounds)
    return blocks


def pixel_id(col: int, north: int) -> str:
    return f"p{int(col)}_{int(north)}"


def centres(points, grid: Grid):
    return (np.asarray(points, dtype=float) + 0.5) * grid.pixel_m + [grid.origin_x, grid.origin_y]


def block_pixels(tile, inside, grid: Grid, blocks, block_m: int, buffer_m: int):
    """Yield each covered block fragment with exact distances to other split squares."""
    rows, cols = np.nonzero(inside)
    west, south = (
        (tile.west - grid.origin_x) // grid.pixel_m,
        (tile.south - grid.origin_y) // grid.pixel_m,
    )
    pixels = np.column_stack((west + cols, south + inside.shape[0] - 1 - rows)).astype("int32")
    bxy = pixels // (block_m // grid.pixel_m)
    codes = (bxy[:, 0].astype("int64") << 32) + bxy[:, 1]
    order = np.argsort(codes, kind="stable")
    ordered = codes[order]
    breaks = (
        np.r_[0, np.flatnonzero(ordered[1:] != ordered[:-1]) + 1, len(ordered)]
        if len(ordered)
        else [0]
    )
    for a, b in zip(breaks[:-1], breaks[1:], strict=True):
        idx = order[a:b]
        key = tuple(bxy[idx[0]])
        block = blocks[key]
        distance = np.full(len(idx), np.inf)
        xy = centres(pixels[idx], grid)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                other = blocks.get((key[0] + dx, key[1] + dy))
                if other is None or other.split == block.split:
                    continue
                min_x, min_y, max_x, max_y = other.bounds
                dx_m = np.maximum.reduce((min_x - xy[:, 0], xy[:, 0] - max_x, np.zeros(len(idx))))
                dy_m = np.maximum.reduce((min_y - xy[:, 1], xy[:, 1] - max_y, np.zeros(len(idx))))
                distance = np.minimum(distance, np.hypot(dx_m, dy_m))
        yield block, rows[idx], cols[idx], pixels[idx], distance, distance > buffer_m


def split_distance(samples, grid: Grid):
    distances = {}
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1 :]:
            aa, bb = samples.get(a, []), samples.get(b, [])
            if len(aa) and len(bb):
                values, _ = cKDTree(centres(aa, grid)).query(centres(bb, grid))
                distances[f"{a}_to_{b}"] = float(values.min())
    return distances


def geometries(blocks, polygon):
    return [(block, box(*block.bounds).intersection(polygon)) for block in blocks.values()]
