"""Deterministic nested round-robin selection with a running spatial index."""

from collections import defaultdict

import numpy as np


class Spacing:
    def __init__(self, pixels: int):
        if pixels < 1:
            raise ValueError("Spacing must be positive")
        self.pixels = pixels
        self.bins = defaultdict(list)

    def insert(self, point) -> bool:
        x, y = map(int, point)
        size = self.pixels
        bx, by = x // size, y // size
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                if any(
                    (x - a) ** 2 + (y - b) ** 2 < size**2
                    for a, b in self.bins.get((bx + i, by + j), ())
                ):
                    return False
        self.bins[bx, by].append((x, y))
        return True


def nested(pools, targets, spacing_pixels, seed, *, priority=False):
    if tuple(sorted(set(targets))) != tuple(targets) or any(b < 1 for b in targets):
        raise ValueError("Budgets must be strictly increasing positive integers")
    rng = np.random.default_rng(seed)
    blocks = sorted(k for k, points in pools.items() if len(points))
    orders = {}
    for key in blocks:
        points = np.asarray(pools[key], dtype="int32")
        if priority:
            orders[key] = points
        else:
            stable = np.lexsort((points[:, 1], points[:, 0]))
            orders[key] = points[stable[rng.permutation(len(stable))]]
    block_order = list(rng.permutation(blocks))
    offsets = dict.fromkeys(blocks, 0)
    taken = dict.fromkeys(blocks, 0)
    spacing = Spacing(spacing_pixels)
    result, feasibility = [], {}
    for budget in targets:
        cap = max(1, budget // 5)
        while len(result) < budget:
            consumed = False
            for block in block_order:
                if taken[block] >= cap:
                    continue
                points = orders[block]
                while offsets[block] < len(points):
                    point = points[offsets[block]]
                    offsets[block] += 1
                    if spacing.insert(point):
                        taken[block] += 1
                        result.append((str(block), int(point[0]), int(point[1])))
                        consumed = True
                        break
                if len(result) == budget:
                    break
            if not consumed:
                break
        feasibility[budget] = {
            "available": len(result) == budget,
            "selected": len(result),
            "max_per_block": cap,
        }
        if len(result) < budget:
            # A missing smaller-budget prefix invalidates each later nested experiment.
            for later in targets:
                if later > budget:
                    feasibility[later] = {
                        "available": False,
                        "selected": len(result),
                        "max_per_block": max(1, later // 5),
                    }
            break
    return result, feasibility


def common_budget(rows, years, budgets, seeds, codes=(1, 2, 3, 4)):
    if rows.empty:
        return None
    keys = {(r.year, r.label, r.seed, r.budget) for r in rows.itertuples() if r.available}
    return next(
        (
            budget
            for budget in reversed(budgets)
            if all(
                (year, code, seed, budget) in keys
                for year in years
                for code in codes
                for seed in seeds
            )
        ),
        None,
    )
