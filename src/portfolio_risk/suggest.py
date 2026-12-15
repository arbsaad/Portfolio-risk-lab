"""Suggested long-only weights from a covariance matrix: minimum risk and equal risk.

Both use only NumPy. They describe the sample the covariance came from, so they are a starting
point for comparison, not a recommendation.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pandas as pd

from portfolio_risk.errors import DataValidationError

Array = npt.NDArray[np.float64]
MAX_ITERATIONS = 10_000
TOLERANCE = 1e-12


def _matrix(covariance: pd.DataFrame) -> Array:
    sigma = covariance.to_numpy(dtype=np.float64)
    if sigma.shape[0] == 0 or sigma.shape[0] != sigma.shape[1]:
        raise DataValidationError("Suggested weights need a square covariance matrix.")
    if not np.isfinite(sigma).all() or not (np.diag(sigma) > 0.0).all():
        raise DataValidationError("Suggested weights need finite, non-zero variances.")
    return sigma


def _onto_simplex(v: Array) -> Array:
    """Closest point to ``v`` with non-negative entries summing to one (Duchi et al., 2008)."""
    u = np.sort(v)[::-1]
    cumulative = np.cumsum(u) - 1.0
    k = np.arange(1, v.size + 1)
    rho = int(np.flatnonzero(u - cumulative / k > 0.0)[-1])
    shifted: Array = np.maximum(v - cumulative[rho] / (rho + 1), 0.0)
    return shifted


def minimum_variance_weights(covariance: pd.DataFrame) -> pd.Series:
    """Long-only weights with the lowest portfolio variance ``w' Sigma w``.

    Solved by projected gradient descent with step ``1 / L``, ``L = 2 * largest eigenvalue``,
    which converges for any positive semi-definite covariance.
    """
    sigma = _matrix(covariance)
    step = 1.0 / (2.0 * float(np.linalg.eigvalsh(sigma)[-1]))
    w = np.full(sigma.shape[0], 1.0 / sigma.shape[0])
    for _ in range(MAX_ITERATIONS):
        updated = _onto_simplex(w - step * 2.0 * (sigma @ w))
        if float(np.abs(updated - w).max()) < TOLERANCE:
            w = updated
            break
        w = updated
    return pd.Series(w, index=covariance.index, name="minimum_risk")


def risk_parity_weights(covariance: pd.DataFrame) -> pd.Series:
    """Long-only weights where every asset contributes the same share of portfolio variance.

    Cyclical coordinate descent on ``0.5 x' Sigma x - sum(log x) / n`` (Griveau-Billion, Richard
    and Roncalli, 2013); each step has a closed form and keeps ``x`` positive. ``w = x / sum(x)``.
    """
    sigma = _matrix(covariance)
    n = sigma.shape[0]
    x = 1.0 / np.sqrt(np.diag(sigma))
    for _ in range(MAX_ITERATIONS):
        before = x.copy()
        for i in range(n):
            others = float(sigma[i] @ x - sigma[i, i] * x[i])
            x[i] = (-others + np.sqrt(others**2 + 4.0 * sigma[i, i] / n)) / (2.0 * sigma[i, i])
        if float(np.abs(x - before).max() / x.max()) < TOLERANCE:
            break
    return pd.Series(x / x.sum(), index=covariance.index, name="equal_risk")
