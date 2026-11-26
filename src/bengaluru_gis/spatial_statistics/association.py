"""Pearson/Spearman associations and paired spatial-block bootstrap intervals."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr


def assign_block_ids(
    grid_cols: np.ndarray | list[int],
    grid_norths: np.ndarray | list[int],
    *,
    grid_m: int = 500,
    block_m: int = 2000,
) -> list[str]:
    """Assign deterministic spatial-block IDs anchored at origin (0, 0)."""
    cols = np.asarray(grid_cols, dtype="int64")
    norths = np.asarray(grid_norths, dtype="int64")
    bcols = np.floor((cols * grid_m) / block_m).astype("int64")
    bnorths = np.floor((norths * grid_m) / block_m).astype("int64")
    return [f"b{int(c)}_{int(r)}" for c, r in zip(bcols, bnorths, strict=True)]


def pearson_spearman(x: np.ndarray | pd.Series, y: np.ndarray | pd.Series) -> dict:
    """Compute complete-case Pearson r and Spearman rho with missingness and constant guards."""
    xa = np.asarray(x, dtype="float64")
    ya = np.asarray(y, dtype="float64")
    if xa.shape != ya.shape or xa.ndim != 1:
        raise ValueError("x and y must be 1D arrays of equal length")

    valid = np.isfinite(xa) & np.isfinite(ya)
    n = int(np.count_nonzero(valid))
    missing = int(len(xa) - n)
    if n < 3 or np.std(xa[valid]) == 0.0 or np.std(ya[valid]) == 0.0:
        return {
            "n": n,
            "missing": missing,
            "pearson_r": float("nan"),
            "pearson_p": float("nan"),
            "spearman_rho": float("nan"),
            "spearman_p": float("nan"),
        }

    pr, pp = pearsonr(xa[valid], ya[valid])
    sr, sp = spearmanr(xa[valid], ya[valid])
    return {
        "n": n,
        "missing": missing,
        "pearson_r": float(pr),
        "pearson_p": float(pp),
        "spearman_rho": float(sr),
        "spearman_p": float(sp),
    }


def spatial_block_bootstrap(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    *,
    block_col: str = "block_2km",
    n_boot: int = 2000,
    seed: int = 3703,
) -> dict:
    """Paired spatial-block bootstrap for Pearson r and Spearman rho."""
    sub = df[[x_col, y_col, block_col]].dropna().reset_index(drop=True)
    obs = pearson_spearman(sub[x_col].to_numpy(), sub[y_col].to_numpy())
    if sub.empty or n_boot <= 0:
        return {
            **obs,
            "blocks": 0,
            "n_boot_requested": n_boot,
            "effective_reps": 0,
            "degenerate_reps": n_boot,
            "seed": seed,
            "pearson_ci_low": float("nan"),
            "pearson_ci_high": float("nan"),
            "spearman_ci_low": float("nan"),
            "spearman_ci_high": float("nan"),
        }

    groups = [
        (g[x_col].to_numpy(dtype="float64"), g[y_col].to_numpy(dtype="float64"))
        for _, g in sub.groupby(block_col, sort=True)
    ]
    n_blocks = len(groups)
    rng = np.random.default_rng(seed)

    p_vals = []
    s_vals = []
    degenerate = 0
    for _ in range(n_boot):
        draw_idx = rng.integers(0, n_blocks, size=n_blocks)
        bx = np.concatenate([groups[i][0] for i in draw_idx])
        by = np.concatenate([groups[i][1] for i in draw_idx])
        res = pearson_spearman(bx, by)
        if np.isfinite(res["pearson_r"]) and np.isfinite(res["spearman_rho"]):
            p_vals.append(res["pearson_r"])
            s_vals.append(res["spearman_rho"])
        else:
            degenerate += 1

    if p_vals:
        p_low, p_high = np.percentile(p_vals, [2.5, 97.5])
        s_low, s_high = np.percentile(s_vals, [2.5, 97.5])
    else:
        p_low = p_high = s_low = s_high = float("nan")

    return {
        **obs,
        "blocks": n_blocks,
        "n_boot_requested": n_boot,
        "effective_reps": len(p_vals),
        "degenerate_reps": degenerate,
        "seed": seed,
        "pearson_ci_low": float(p_low),
        "pearson_ci_high": float(p_high),
        "spearman_ci_low": float(s_low),
        "spearman_ci_high": float(s_high),
    }
