"""Water packing diagnostics. None of these selections becomes a training sample."""

import heapq
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from ..sampling.budgets import nested


def sparse_pack(pools, spacing, seed):
    """Deterministic global minimum-degree greedy packing on the same pixels."""
    ordered = sorted(pools)
    points = np.concatenate([pools[b] for b in ordered])
    owners = np.concatenate([np.repeat(b, len(pools[b])) for b in ordered])
    stable = np.lexsort((points[:, 1], points[:, 0]))
    points, owners = points[stable], owners[stable]
    neighbors = cKDTree(points).query_ball_point(points, np.nextafter(float(spacing), 0))
    active = np.ones(len(points), dtype=bool)
    degree = np.array([len(adj) for adj in neighbors])
    priority = np.random.default_rng(seed).permutation(len(points))
    heap = [(int(d), int(priority[i]), i) for i, d in enumerate(degree)]
    heapq.heapify(heap)
    take = []
    while heap:
        score, _, i = heapq.heappop(heap)
        if not active[i] or score != degree[i]:
            continue
        take.append(i)
        blocked = [j for j in neighbors[i] if active[j]]
        active[blocked] = False
        for j in blocked:
            for k in neighbors[j]:
                if active[k]:
                    degree[k] -= 1
                    heapq.heappush(heap, (int(degree[k]), int(priority[k]), k))
    return {block: points[np.array(take)[owners[take] == block]] for block in ordered}


def _summary(sample, target=500):
    count = Counter(b for b, _, _ in sample)
    locations = np.asarray([(x, y) for _, x, y in sample])
    distance = (
        float(cKDTree(locations).query(locations, k=2)[0][:, 1].min()) * 10
        if len(locations) > 1
        else None
    )
    return {
        "selected": len(sample),
        "met_500": len(sample) >= target,
        "blocks": len(count),
        "max_per_block": max(count.values(), default=0),
        "min_distance_m": distance,
        "largest_block_share": max(count.values(), default=0) / len(sample) if sample else 0,
    }


def diagnose(pools, budgets, seeds):
    rows = []
    for seed in seeds:
        base, _ = nested(pools, budgets, 5, seed)
        no_spacing, _ = nested(pools, budgets, 1, seed)
        packed = sparse_pack(pools, 5, seed)
        alt, _ = nested(packed, budgets, 5, seed)
        unlimited = [(key, int(x), int(y)) for key, pixels in packed.items() for x, y in pixels]
        for method, points, caps in (
            ("frozen", base, True),
            ("caps_without_50m_diagnostic", no_spacing, True),
            ("min_degree_same_caps", alt, True),
            ("min_degree_uncapped_diagnostic", unlimited, False),
        ):
            rows.append({"seed": seed, "method": method, "frozen_caps": caps, **_summary(points)})
    return rows
