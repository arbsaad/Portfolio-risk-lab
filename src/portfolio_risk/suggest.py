"""Suggested long-only weights from a covariance matrix: minimum risk and equal risk.

Both use only NumPy. They describe the sample the covariance came from, so they are a starting
point for comparison, not a recommendation. Sample covariances are noisy and optimisers magnify
the noise (Kolm, Tutuncu and Fabozzi 2014, on estimation error), so ``shrunk_covariance`` pulls the
estimate towards a simpler target first, and ``max_weight`` keeps any one holding below a limit.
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


def _onto_capped_simplex(v: Array, cap: float) -> Array:
    """Closest point to ``v`` with entries in ``[0, cap]`` summing to one.

    The answer is ``clip(v - tau, 0, cap)`` for the ``tau`` that makes the sum one; the sum falls
    as ``tau`` rises, so ``tau`` is found by bisection.
    """
    if cap >= 1.0:
        return _onto_simplex(v)
    low, high = float(v.min()) - 1.0, float(v.max())
    for _ in range(100):
        tau = 0.5 * (low + high)
        if np.clip(v - tau, 0.0, cap).sum() > 1.0:
            low = tau
        else:
            high = tau
    clipped: Array = np.clip(v - 0.5 * (low + high), 0.0, cap)
    return clipped


def minimum_variance_weights(covariance: pd.DataFrame, max_weight: float = 1.0) -> pd.Series:
    """Long-only weights with the lowest portfolio variance ``w' Sigma w``, each <= ``max_weight``.

    Solved by projected gradient descent with step ``1 / L``, ``L = 2 * largest eigenvalue``,
    which converges for any positive semi-definite covariance.
    """
    sigma = _matrix(covariance)
    n = sigma.shape[0]
    if not 1.0 / n - 1e-12 <= max_weight <= 1.0:
        raise DataValidationError(
            f"The largest weight must be between {1 / n:.0%} (equal weights) and 100%."
        )
    step = 1.0 / (2.0 * float(np.linalg.eigvalsh(sigma)[-1]))
    w = np.full(n, 1.0 / n)
    for _ in range(MAX_ITERATIONS):
        updated = _onto_capped_simplex(w - step * 2.0 * (sigma @ w), max_weight)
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


def shrunk_covariance(returns: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Ledoit and Wolf (2004) shrinkage towards a scaled identity, and the shrinkage weight.

    ``Sigma* = delta * m I + (1 - delta) * S`` where ``S`` is the sample covariance (divided by
    T), ``m`` its average variance and ``delta = b^2 / d^2`` in [0, 1]: ``d^2`` measures how far
    ``S`` is from ``m I`` and ``b^2`` how noisy ``S`` is, both with the norm
    ``||A||^2 = trace(A A') / N``. More noise relative to structure means more shrinkage.
    """
    x = returns.to_numpy(dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2 or not np.isfinite(x).all():
        raise DataValidationError("Shrinkage needs at least two rows of finite returns.")
    t, n = x.shape
    x = x - x.mean(axis=0)
    sample = x.T @ x / t
    m = float(np.trace(sample)) / n
    d2 = float(np.sum((sample - m * np.eye(n)) ** 2)) / n
    if d2 == 0.0:
        return pd.DataFrame(sample, index=returns.columns, columns=returns.columns), 0.0
    # mean over t of ||x_t x_t' - S||^2, using ||x_t x_t'||^2 = |x_t|^4 and <x_t x_t', S> = x_t'Sx_t
    norms = np.sum(x**2, axis=1)
    b2_bar = float(np.mean(norms**2 - 2.0 * np.einsum("ti,ij,tj->t", x, sample, x))) / n
    b2_bar = (b2_bar + float(np.sum(sample**2)) / n) / t
    delta = min(b2_bar, d2) / d2
    shrunk = delta * m * np.eye(n) + (1.0 - delta) * sample
    return pd.DataFrame(shrunk, index=returns.columns, columns=returns.columns), delta
