"""Global Moran's I, local Getis-Ord Gi*, permutation inference, and BY FDR."""

from __future__ import annotations

import numpy as np

from .weights import SpatialWeights


def benjamini_yekutieli(
    p_values: np.ndarray | list[float], *, q: float = 0.05
) -> tuple[np.ndarray, np.ndarray]:
    """Benjamini-Yekutieli FDR adjustment for arbitrary dependence."""
    p = np.asarray(p_values, dtype="float64")
    q_vals = np.full_like(p, np.nan, dtype="float64")
    sig = np.zeros(p.shape, dtype=bool)
    valid = np.isfinite(p)
    m = int(np.count_nonzero(valid))
    if m == 0:
        return q_vals, sig

    p_valid = p[valid]
    order = np.argsort(p_valid)
    ranks = np.arange(1, m + 1, dtype="float64")
    c_m = float(np.sum(1.0 / ranks))

    scaled = p_valid[order] * (m * c_m / ranks)
    # Enforce monotonicity from largest rank down to 1, capped at 1.0.
    adj_sorted = np.minimum(1.0, np.minimum.accumulate(scaled[::-1])[::-1])
    adj = np.empty_like(adj_sorted)
    adj[order] = adj_sorted

    q_vals[valid] = adj
    sig[valid] = adj <= q
    return q_vals, sig


def global_morans_i(
    values: np.ndarray | list[float],
    weights: SpatialWeights,
    *,
    permutations: int = 9999,
    seed: int = 2703,
) -> dict:
    """Compute centered Global Moran's I with two-sided seeded permutation p-value."""
    x = np.asarray(values, dtype="float64")
    if len(x) != weights.n:
        raise ValueError("values length must match spatial weights dimension")

    valid = np.isfinite(x)
    n = int(np.count_nonzero(valid))
    w = weights.matrix[np.ix_(valid, valid)]
    xv = x[valid]
    s0 = float(w.sum())
    islands = int(np.count_nonzero(w.sum(axis=1) == 0))

    if n < 3 or s0 <= 0.0:
        return {
            "n": n,
            "islands": islands,
            "adjacency": weights.adjacency,
            "row_standardized": weights.row_standardized,
            "s0": s0,
            "morans_i": float("nan"),
            "expected_i": float("nan"),
            "p_value": float("nan"),
            "permutations": permutations,
            "seed": seed,
        }

    z = xv - np.mean(xv)
    denom = float(np.sum(z * z))
    if denom <= 0.0:
        return {
            "n": n,
            "islands": islands,
            "adjacency": weights.adjacency,
            "row_standardized": weights.row_standardized,
            "s0": s0,
            "morans_i": float("nan"),
            "expected_i": -1.0 / (n - 1),
            "p_value": float("nan"),
            "permutations": permutations,
            "seed": seed,
        }

    def _stat(z_vec: np.ndarray) -> float:
        return float((n / s0) * ((z_vec @ w @ z_vec) / denom))

    obs_i = _stat(z)
    exp_i = -1.0 / (n - 1)
    obs_dev = abs(obs_i - exp_i)

    rng = np.random.default_rng(seed)
    ge_count = 0
    for _ in range(permutations):
        perm_z = rng.permutation(z)
        if abs(_stat(perm_z) - exp_i) >= obs_dev - 1e-15:
            ge_count += 1
    p_val = float((ge_count + 1) / (permutations + 1))

    return {
        "n": n,
        "islands": islands,
        "adjacency": weights.adjacency,
        "row_standardized": weights.row_standardized,
        "s0": s0,
        "morans_i": obs_i,
        "expected_i": exp_i,
        "p_value": p_val,
        "permutations": permutations,
        "seed": seed,
    }


def local_getis_ord_gi_star(
    values: np.ndarray | list[float],
    weights: SpatialWeights,
    *,
    permutations: int = 9999,
    seed: int = 2703,
    fdr_q: float = 0.05,
) -> dict:
    """Compute local Getis-Ord Gi* with conditional randomization and BY FDR correction."""
    if not weights.include_self or weights.row_standardized:
        raise ValueError(
            "Gi* requires binary weights with include_self=True and row_standardize=False"
        )
    x = np.asarray(values, dtype="float64")
    if len(x) != weights.n:
        raise ValueError("values length must match spatial weights dimension")

    n_total = len(x)
    valid = np.isfinite(x)
    n = int(np.count_nonzero(valid))
    w = weights.matrix[np.ix_(valid, valid)]
    xv = x[valid]

    gi_star = np.full(n_total, np.nan, dtype="float64")
    p_raw = np.full(n_total, np.nan, dtype="float64")
    q_adj = np.full(n_total, np.nan, dtype="float64")
    sig = np.zeros(n_total, dtype=bool)
    direction = np.full(n_total, "not_tested", dtype=object)
    nbr_size = np.zeros(n_total, dtype="int64")
    isolate_flag = np.zeros(n_total, dtype=bool)

    if n < 3 or np.std(xv) == 0.0:
        return {
            "n_effective": n,
            "n_comparisons": 0,
            "gi_star": gi_star,
            "p_value": p_raw,
            "q_value": q_adj,
            "significant": sig,
            "direction": direction,
            "neighbor_size": nbr_size,
            "isolate": isolate_flag,
            "seed": seed,
            "permutations": permutations,
            "fdr_q": fdr_q,
        }

    x_mean = float(np.mean(xv))
    s = float(np.sqrt(np.mean(xv * xv) - x_mean * x_mean))
    if s <= 0.0:
        return {
            "n_effective": n,
            "n_comparisons": 0,
            "gi_star": gi_star,
            "p_value": p_raw,
            "q_value": q_adj,
            "significant": sig,
            "direction": direction,
            "neighbor_size": nbr_size,
            "isolate": isolate_flag,
            "seed": seed,
            "permutations": permutations,
            "fdr_q": fdr_q,
        }

    rng = np.random.default_rng(seed)
    valid_indices = np.flatnonzero(valid)
    gi_v = np.full(n, np.nan, dtype="float64")
    p_v = np.full(n, np.nan, dtype="float64")
    nbr_v = np.sum(w, axis=1).astype("int64") - 1  # excluding self

    for i in range(n):
        k_nbr = int(nbr_v[i])
        isolate_flag[valid_indices[i]] = k_nbr == 0
        nbr_size[valid_indices[i]] = k_nbr
        wi_sum = k_nbr + 1
        denom = s * np.sqrt((n * wi_sum - wi_sum * wi_sum) / (n - 1))
        if denom <= 0.0:
            continue
        obs_sum = float(w[i] @ xv)
        obs_g = (obs_sum - x_mean * wi_sum) / denom
        gi_v[i] = obs_g

        # Conditional randomization of neighbors with focal value x_i fixed.
        if k_nbr == 0:
            p_v[i] = 1.0
            continue
        others = np.delete(xv, i)
        obs_abs = abs(obs_g)
        ge = 0
        # Vectorized draw of k_nbr neighbors without replacement per permutation.
        for _ in range(permutations):
            sampled = rng.choice(others, size=k_nbr, replace=False)
            perm_g = ((xv[i] + float(np.sum(sampled))) - x_mean * wi_sum) / denom
            if abs(perm_g) >= obs_abs - 1e-15:
                ge += 1
        p_v[i] = float((ge + 1) / (permutations + 1))

    q_v, sig_v = benjamini_yekutieli(p_v, q=fdr_q)

    gi_star[valid_indices] = gi_v
    p_raw[valid_indices] = p_v
    q_adj[valid_indices] = q_v
    sig[valid_indices] = sig_v

    for idx in valid_indices:
        if not np.isfinite(gi_star[idx]):
            direction[idx] = "not_tested"
        elif sig[idx]:
            direction[idx] = "hotspot" if gi_star[idx] > 0 else "coldspot"
        else:
            direction[idx] = "not_significant"

    return {
        "n_effective": n,
        "n_comparisons": int(np.count_nonzero(np.isfinite(p_v))),
        "gi_star": gi_star,
        "p_value": p_raw,
        "q_value": q_adj,
        "significant": sig,
        "direction": direction,
        "neighbor_size": nbr_size,
        "isolate": isolate_flag,
        "seed": seed,
        "permutations": permutations,
        "fdr_q": fdr_q,
    }
