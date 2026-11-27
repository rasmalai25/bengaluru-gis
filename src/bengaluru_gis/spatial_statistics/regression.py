"""Maximum-likelihood Spatial Lag (SAR) and Spatial Error (SEM) regression diagnostics."""

from __future__ import annotations

import numpy as np
from scipy import optimize, stats

from .hotspots import global_morans_i
from .weights import SpatialWeights


def _row_std_eigenvalues(w: np.ndarray) -> np.ndarray:
    """Compute exact real eigenvalues of a row-standardized symmetric-connectivity matrix."""
    row_sums = w.sum(axis=1)
    # Row-standardized W = D^{-1} A is similar to symmetric D^{-1/2} A D^{-1/2}.
    sym = np.zeros_like(w, dtype="float64")
    active = row_sums > 0
    if np.any(active):
        # Recover binary adjacency symmetry: w_ij = a_ij / d_i => w_ij * sqrt(d_i / d_j)?
        # Note w_ij * w_ji = a_ij^2 / (d_i * d_j), so sqrt(w_ij * w_ji) * sign recovers symmetric similarity.
        w_act = w[np.ix_(active, active)]
        sym_act = np.sqrt(np.maximum(0.0, w_act * w_act.T))
        sym[np.ix_(active, active)] = sym_act
    return np.linalg.eigvalsh(sym)


def _param_bounds(eigvals: np.ndarray, margin: float = 1e-4) -> tuple[float, float]:
    neg = eigvals[eigvals < -1e-9]
    pos = eigvals[eigvals > 1e-9]
    lo = float(1.0 / np.min(neg)) + margin if neg.size else -0.99
    hi = float(1.0 / np.max(pos)) - margin if pos.size else 0.99
    return max(lo, -0.999), min(hi, 0.999)


def _ols_fit(x_mat: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, float, float]:
    beta, _, _, _ = np.linalg.lstsq(x_mat, y, rcond=None)
    resid = y - x_mat @ beta
    n = len(y)
    sigma2 = float(np.dot(resid, resid) / n)
    ll = float(-0.5 * n * (np.log(2.0 * np.pi) + 1.0 + np.log(max(sigma2, 1e-30))))
    return beta, resid, sigma2, ll


def _numeric_second_deriv(fn, x0: float, lo: float, hi: float) -> float:
    h = min(1e-4, 0.1 * max(1e-6, min(x0 - lo, hi - x0)))
    if h <= 1e-8:
        return float("nan")
    f0 = fn(x0)
    fp = fn(x0 + h)
    fm = fn(x0 - h)
    d2 = (fp - 2.0 * f0 + fm) / (h * h)
    return float(d2)


def fit_spatial_lag_ml(
    x: np.ndarray,
    y: np.ndarray,
    weights: SpatialWeights,
    *,
    eigvals: np.ndarray | None = None,
    moran_perms: int = 999,
    seed: int = 2703,
) -> dict:
    """Fit bivariate Spatial Lag Model (SAR: y = rho * W y + b0 + b1 * x + eps) via ML."""
    xv = np.asarray(x, dtype="float64")
    yv = np.asarray(y, dtype="float64")
    n = len(yv)
    if len(xv) != n or n != weights.n:
        raise ValueError("x, y, and weights dimensions must match")

    w = weights.matrix
    eigs = _row_std_eigenvalues(w) if eigvals is None else eigvals
    lo, hi = _param_bounds(eigs)

    x_mat = np.column_stack([np.ones(n, dtype="float64"), xv])
    wy = w @ yv

    beta_ols, resid_ols, sigma2_ols, ll_ols = _ols_fit(x_mat, yv)
    b0, _, _, _ = _ols_fit(x_mat, yv)
    b1, _, _, _ = _ols_fit(x_mat, wy)
    e0 = yv - x_mat @ b0
    e1 = wy - x_mat @ b1

    def _loglik(rho: float) -> float:
        e = e0 - rho * e1
        s2 = float(np.dot(e, e) / n)
        log_det = float(np.sum(np.log(np.maximum(1.0 - rho * eigs, 1e-15))))
        return float(-0.5 * n * (np.log(2.0 * np.pi) + 1.0 + np.log(max(s2, 1e-30))) + log_det)

    opt = optimize.minimize_scalar(
        lambda r: -_loglik(r), bounds=(lo, hi), method="bounded", options={"xatol": 1e-7}
    )
    rho_hat = float(opt.x)
    ll_sar = float(-opt.fun)
    beta_hat = b0 - rho_hat * b1
    resid_sar = e0 - rho_hat * e1
    sigma2_hat = float(np.dot(resid_sar, resid_sar) / n)

    # Conditional covariance of beta given rho_hat + numerical curvature SE for rho
    xtx_inv = np.linalg.inv(x_mat.T @ x_mat)
    se_beta = np.sqrt(np.diag(xtx_inv) * (sigma2_hat * n / max(1, n - 2)))
    d2 = _numeric_second_deriv(_loglik, rho_hat, lo, hi)
    se_rho = float(1.0 / np.sqrt(-d2)) if np.isfinite(d2) and d2 < 0 else float("nan")
    z_beta1 = float(beta_hat[1] / se_beta[1]) if se_beta[1] > 0 else float("nan")
    p_beta1 = (
        float(2.0 * (1.0 - stats.norm.cdf(abs(z_beta1)))) if np.isfinite(z_beta1) else float("nan")
    )
    z_rho = float(rho_hat / se_rho) if np.isfinite(se_rho) and se_rho > 0 else float("nan")
    p_rho = float(2.0 * (1.0 - stats.norm.cdf(abs(z_rho)))) if np.isfinite(z_rho) else float("nan")

    lr_stat = float(max(0.0, 2.0 * (ll_sar - ll_ols)))
    lr_p = float(stats.chi2.sf(lr_stat, df=1))

    m_ols = global_morans_i(resid_ols, weights, permutations=moran_perms, seed=seed)
    m_sar = global_morans_i(resid_sar, weights, permutations=moran_perms, seed=seed)

    return {
        "model": "SAR",
        "n": n,
        "intercept": float(beta_hat[0]),
        "slope": float(beta_hat[1]),
        "slope_se": float(se_beta[1]),
        "slope_p": p_beta1,
        "spatial_param_name": "rho",
        "spatial_param": rho_hat,
        "spatial_param_se": se_rho,
        "spatial_param_p": p_rho,
        "log_likelihood": ll_sar,
        "aic": float(2 * 4 - 2.0 * ll_sar),  # (b0, b1, rho, sigma2)
        "ols_slope": float(beta_ols[1]),
        "ols_log_likelihood": ll_ols,
        "ols_aic": float(2 * 3 - 2.0 * ll_ols),  # (b0, b1, sigma2)
        "delta_aic_vs_ols": float((2 * 4 - 2.0 * ll_sar) - (2 * 3 - 2.0 * ll_ols)),
        "lr_stat_vs_ols": lr_stat,
        "lr_p_vs_ols": lr_p,
        "ols_resid_morans_i": float(m_ols["morans_i"]),
        "ols_resid_morans_p": float(m_ols["p_value"]),
        "model_resid_morans_i": float(m_sar["morans_i"]),
        "model_resid_morans_p": float(m_sar["p_value"]),
    }


def fit_spatial_error_ml(
    x: np.ndarray,
    y: np.ndarray,
    weights: SpatialWeights,
    *,
    eigvals: np.ndarray | None = None,
    moran_perms: int = 999,
    seed: int = 2703,
) -> dict:
    """Fit bivariate Spatial Error Model (SEM: y = b0 + b1 * x + u, u = lam * W u + eps) via ML."""
    xv = np.asarray(x, dtype="float64")
    yv = np.asarray(y, dtype="float64")
    n = len(yv)
    if len(xv) != n or n != weights.n:
        raise ValueError("x, y, and weights dimensions must match")

    w = weights.matrix
    eigs = _row_std_eigenvalues(w) if eigvals is None else eigvals
    lo, hi = _param_bounds(eigs)

    x_mat = np.column_stack([np.ones(n, dtype="float64"), xv])
    wx = w @ x_mat
    wy = w @ yv
    beta_ols, resid_ols, _, ll_ols = _ols_fit(x_mat, yv)

    def _gls(lam: float) -> tuple[np.ndarray, np.ndarray, float, float, np.ndarray]:
        xf = x_mat - lam * wx
        yf = yv - lam * wy
        beta, _, _, _ = np.linalg.lstsq(xf, yf, rcond=None)
        e = yf - xf @ beta
        s2 = float(np.dot(e, e) / n)
        log_det = float(np.sum(np.log(np.maximum(1.0 - lam * eigs, 1e-15))))
        ll = float(-0.5 * n * (np.log(2.0 * np.pi) + 1.0 + np.log(max(s2, 1e-30))) + log_det)
        return beta, e, s2, ll, xf

    opt = optimize.minimize_scalar(
        lambda lam: -_gls(lam)[3], bounds=(lo, hi), method="bounded", options={"xatol": 1e-7}
    )
    lam_hat = float(opt.x)
    beta_hat, resid_sem, sigma2_hat, ll_sem, xf_hat = _gls(lam_hat)

    xtx_inv = np.linalg.inv(xf_hat.T @ xf_hat)
    se_beta = np.sqrt(np.diag(xtx_inv) * (sigma2_hat * n / max(1, n - 2)))
    d2 = _numeric_second_deriv(lambda lam: _gls(lam)[3], lam_hat, lo, hi)
    se_lam = float(1.0 / np.sqrt(-d2)) if np.isfinite(d2) and d2 < 0 else float("nan")
    z_beta1 = float(beta_hat[1] / se_beta[1]) if se_beta[1] > 0 else float("nan")
    p_beta1 = (
        float(2.0 * (1.0 - stats.norm.cdf(abs(z_beta1)))) if np.isfinite(z_beta1) else float("nan")
    )
    z_lam = float(lam_hat / se_lam) if np.isfinite(se_lam) and se_lam > 0 else float("nan")
    p_lam = float(2.0 * (1.0 - stats.norm.cdf(abs(z_lam)))) if np.isfinite(z_lam) else float("nan")

    lr_stat = float(max(0.0, 2.0 * (ll_sem - ll_ols)))
    lr_p = float(stats.chi2.sf(lr_stat, df=1))

    m_ols = global_morans_i(resid_ols, weights, permutations=moran_perms, seed=seed)
    m_sem = global_morans_i(resid_sem, weights, permutations=moran_perms, seed=seed)

    return {
        "model": "SEM",
        "n": n,
        "intercept": float(beta_hat[0]),
        "slope": float(beta_hat[1]),
        "slope_se": float(se_beta[1]),
        "slope_p": p_beta1,
        "spatial_param_name": "lambda",
        "spatial_param": lam_hat,
        "spatial_param_se": se_lam,
        "spatial_param_p": p_lam,
        "log_likelihood": ll_sem,
        "aic": float(2 * 4 - 2.0 * ll_sem),
        "ols_slope": float(beta_ols[1]),
        "ols_log_likelihood": ll_ols,
        "ols_aic": float(2 * 3 - 2.0 * ll_ols),
        "delta_aic_vs_ols": float((2 * 4 - 2.0 * ll_sem) - (2 * 3 - 2.0 * ll_ols)),
        "lr_stat_vs_ols": lr_stat,
        "lr_p_vs_ols": lr_p,
        "ols_resid_morans_i": float(m_ols["morans_i"]),
        "ols_resid_morans_p": float(m_ols["p_value"]),
        "model_resid_morans_i": float(m_sem["morans_i"]),
        "model_resid_morans_p": float(m_sem["p_value"]),
    }


def compare_ols_sar_sem(
    x: np.ndarray,
    y: np.ndarray,
    weights: SpatialWeights,
    *,
    relationship: str,
    eigvals: np.ndarray | None = None,
    moran_perms: int = 999,
    seed: int = 2703,
) -> list[dict]:
    """Fit both SAR and SEM for a predictor/response pair and return summary rows."""
    eigs = _row_std_eigenvalues(weights.matrix) if eigvals is None else eigvals
    sar = fit_spatial_lag_ml(x, y, weights, eigvals=eigs, moran_perms=moran_perms, seed=seed)
    sem = fit_spatial_error_ml(x, y, weights, eigvals=eigs, moran_perms=moran_perms, seed=seed)
    return [{"relationship": relationship, **sar}, {"relationship": relationship, **sem}]
