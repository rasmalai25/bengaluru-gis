"""Stream certified Phase 1 tiles into class pools and independent frame strata."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .blocks import SPLITS, block_pixels, pixel_id

QA = (
    "aoi",
    "common_features",
    "eligible",
    "dw_candidate",
    "dw_winner",
    "dw_probability",
    "dw_margin",
    "dw_agreement",
    "dw_days",
    "dw_quarters",
    "dw_exclusion",
)


@dataclass
class Scan:
    pools: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(list)))
    reference: dict = field(default_factory=lambda: defaultdict(list))
    counts: Counter = field(default_factory=Counter)
    minimum_other_block_m: dict = field(default_factory=lambda: dict.fromkeys(SPLITS, np.inf))
    support: list = field(default_factory=list)
    bare: list = field(default_factory=list)


def scan(inputs, grid, blocks, years, *, block_m, exclusion_m):
    result = Scan()
    support = Counter()
    for tile in inputs.tiles.values():
        first, second = [inputs.read(year, tile, grid, QA) for year in years]
        inside = first["aoi"] == 1
        if not np.array_equal(inside, second["aoi"] == 1):
            raise ValueError(f"Two-year AOI disagreement at {tile.id}")
        for block, row, col, pixels, distances, usable in block_pixels(
            tile, inside, grid, blocks, block_m, exclusion_m
        ):
            split = block.split
            result.counts[split, "inside"] += len(pixels)
            result.counts[split, "usable"] += int(usable.sum())
            if usable.any():
                result.minimum_other_block_m[split] = min(
                    result.minimum_other_block_m[split], float(distances[usable].min())
                )
            common_both = (first["common_features"][row, col] == 1) & (
                second["common_features"][row, col] == 1
            )
            if split != "train":
                p, q = [
                    np.where(
                        item["eligible"][row, col] == 1, item["dw_candidate"][row, col], 0
                    ).astype("int8")
                    for item in (first, second)
                ]
                stratum = np.where((p != 0) & (q != 0) & (p != q), 0, np.maximum(p, q))
                for code in range(5):
                    mask = common_both & usable & (stratum == code)
                    if mask.any():
                        result.reference[split, code].append((block.identifier, pixels[mask]))
            for year, data in zip(years, (first, second), strict=True):
                labels = data["dw_candidate"][row, col]
                eligible = data["eligible"][row, col] == 1
                common = data["common_features"][row, col] == 1
                if np.any(eligible & (~common | ~np.isin(labels, (1, 2, 3, 4)))):
                    raise ValueError(f"Invalid Phase 1 eligible pixel in {tile.id}/{year}")
                for label in range(1, 5):
                    mask = eligible & (labels == label)
                    support[year, split, label, block.identifier, "before_buffer"] += int(
                        mask.sum()
                    )
                    selected = mask & usable
                    support[year, split, label, block.identifier, "usable"] += int(selected.sum())
                    if selected.any() and split != "final":
                        result.pools[year, split, label][block.identifier].append(pixels[selected])
                bare = data["dw_winner"][row, col] == 4
                if bare.any():
                    names = (
                        "dw_probability",
                        "dw_margin",
                        "dw_agreement",
                        "dw_days",
                        "dw_quarters",
                        "dw_exclusion",
                    )
                    result.bare.append(
                        pd.DataFrame(
                            {
                                "year": year,
                                "block_id": block.identifier,
                                "quadrant": block.quadrant,
                                "split": split,
                                "tile_id": tile.id,
                                "col": pixels[bare, 0],
                                "north": pixels[bare, 1],
                                "buffer_pass": usable[bare],
                                "paired_features": common[bare],
                                **{name: data[name][row[bare], col[bare]] for name in names},
                            }
                        )
                    )
    for key, fragments in result.pools.items():
        result.pools[key] = {block: np.concatenate(parts) for block, parts in fragments.items()}
    groups = sorted({(year, split, code, block) for year, split, code, block, _ in support})
    result.support = [
        {
            "year": year,
            "split": split,
            "label": code,
            "block_id": block,
            **{
                name: support[year, split, code, block, name]
                for name in ("before_buffer", "usable")
            },
        }
        for year, split, code, block in groups
    ]
    result.bare = pd.concat(result.bare, ignore_index=True)
    result.bare["pixel_id"] = [
        pixel_id(x, y) for x, y in zip(result.bare.col, result.bare.north, strict=True)
    ]
    return result
