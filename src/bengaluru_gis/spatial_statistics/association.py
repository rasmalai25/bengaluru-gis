"""Pearson/Spearman associations, missingness accounting, spatial-block bootstrap, and residual diagnostics."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from .hotspots import global_morans_i
from .weights import build_grid_weights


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
    """Compute complete-case Pearson r and Spearman rho with full missingness accounting.

    Note: `naive_pearson_p_uncorrected` and `naive_spearman_p_uncorrected` assume independent
    observations and are NOT spatially corrected.
    """
    xa = np.asarray(x, dtype="float64")
    ya = np.asarray(y, dtype="float64")
    if xa.shape != ya.shape or xa.ndim != 1:
        raise ValueError("x and y must be 1D arrays of equal length")

    initial = int(len(xa))
    finite_x = np.isfinite(xa)
    finite_y = np.isfinite(ya)
    valid = finite_x & finite_y
    n = int(np.count_nonzero(valid))
    nonfinite_x = int(np.count_nonzero(~finite_x))
    nonfinite_y = int(np.count_nonzero(~finite_y))
    missing = initial - n

    if n < 3 or np.std(xa[valid]) == 0.0 or np.std(ya[valid]) == 0.0:
        return {
            "initial_rows": initial,
            "nonfinite_x": nonfinite_x,
            "nonfinite_y": nonfinite_y,
            "missing": missing,
            "n": n,
            "pearson_r": float("nan"),
            "naive_pearson_p_uncorrected": float("nan"),
            "spearman_rho": float("nan"),
            "naive_spearman_p_uncorrected": float("nan"),
        }

    pr, pp = pearsonr(xa[valid], ya[valid])
    sr, sp = spearmanr(xa[valid], ya[valid])
    return {
        "initial_rows": initial,
        "nonfinite_x": nonfinite_x,
        "nonfinite_y": nonfinite_y,
        "missing": missing,
        "n": n,
        "pearson_r": float(pr),
        "naive_pearson_p_uncorrected": float(pp),
        "spearman_rho": float(sr),
        "naive_spearman_p_uncorrected": float(sp),
    }


def _ols_residual_morans_i(
    df_valid: pd.DataFrame, x_col: str, y_col: str, *, permutations: int = 999, seed: int = 2703
) -> tuple[float, float]:
    """Compute Global Moran's I on OLS residuals to diagnose spatial residual clustering."""
    if not {"grid_col", "grid_north"} <= set(df_valid.columns) or len(df_valid) < 4:
        return float("nan"), float("nan")
    x = df_valid[x_col].to_numpy(dtype="float64")
    y = df_valid[y_col].to_numpy(dtype="float64")
    var_x = float(np.var(x))
    if var_x <= 0.0:
        return float("nan"), float("nan")
    slope = float(np.cov(x, y, ddof=0)[0, 1] / var_x)
    intercept = float(np.mean(y) - slope * np.mean(x))
    resid = y - (intercept + slope * x)
    w = build_grid_weights(
        df_valid["grid_col"].to_numpy(),
        df_valid["grid_north"].to_numpy(),
        adjacency="queen",
        row_standardize=True,
        include_self=False,
    )
    res = global_morans_i(resid, w, permutations=permutations, seed=seed)
    return float(res["morans_i"]), float(res["p_value"])


def spatial_block_bootstrap(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    *,
    block_col: str = "block_2km",
    n_boot: int = 2000,
    seed: int = 3703,
    check_residuals: bool = True,
) -> dict:
    """Paired spatial-block bootstrap for Pearson r and Spearman rho with residual diagnostics."""
    # Compute missingness on the full input table BEFORE dropping NaNs.
    obs = pearson_spearman(df[x_col].to_numpy(), df[y_col].to_numpy())
    sub = df.dropna(subset=[x_col, y_col, block_col]).reset_index(drop=True)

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
            "spatial_bootstrap_pearson_p": float("nan"),
            "residual_morans_i": float("nan"),
            "residual_morans_p": float("nan"),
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
        p_arr = np.asarray(p_vals, dtype="float64")
        s_arr = np.asarray(s_vals, dtype="float64")
        p_low, p_high = np.percentile(p_arr, [2.5, 97.5])
        s_low, s_high = np.percentile(s_arr, [2.5, 97.5])
        # Two-sided bootstrap p-value relative to zero association
        frac_le = float(np.mean(p_arr <= 0.0))
        frac_ge = float(np.mean(p_arr >= 0.0))
        boot_p = float(min(1.0, 2.0 * min(frac_le, frac_ge)))
    else:
        p_low = p_high = s_low = s_high = boot_p = float("nan")

    resid_i, resid_p = (
        _ols_residual_morans_i(sub, x_col, y_col)
        if check_residuals
        else (float("nan"), float("nan"))
    )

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
        "spatial_bootstrap_pearson_p": boot_p,
        "residual_morans_i": resid_i,
        "residual_morans_p": resid_p,
    }
