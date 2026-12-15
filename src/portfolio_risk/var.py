"""Value at Risk (VaR) and Conditional VaR (CVaR, also called expected shortfall).

Conventions
-----------
* Results are reported as **positive losses** in return units: 0.02 means a 2% loss.
  A negative value means the quantile itself is a gain.
* The horizon is one observation period. No square-root-of-time scaling is applied.
* ``confidence`` is the probability that the loss will not exceed VaR, e.g. 0.95.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from portfolio_risk._checks import check_confidence, finite_values

_STANDARD_NORMAL = NormalDist()


def _tail_quantile(values: np.ndarray, confidence: float) -> float:
    """Return-space quantile at probability ``1 - confidence`` with linear interpolation."""
    return float(np.quantile(values, 1.0 - confidence, method="linear"))


def historical_var(returns: pd.Series, confidence: float) -> float:
    """Empirical VaR: the negated ``1 - confidence`` quantile of observed returns."""
    check_confidence(confidence)
    values = finite_values(returns, minimum=2, statistic="Historical VaR")
    return -_tail_quantile(values, confidence)


def historical_cvar(returns: pd.Series, confidence: float) -> float:
    """Empirical CVaR: the negated mean of all returns at or below the quantile."""
    check_confidence(confidence)
    values = finite_values(returns, minimum=2, statistic="Historical CVaR")
    quantile = _tail_quantile(values, confidence)
    return -float(values[values <= quantile].mean())


def parametric_var(returns: pd.Series, confidence: float) -> float:
    """Normal VaR: ``-mu + sigma * z`` where ``z`` is the standard normal quantile."""
    check_confidence(confidence)
    values = finite_values(returns, minimum=2, statistic="Parametric VaR")
    z = _STANDARD_NORMAL.inv_cdf(confidence)
    return -float(values.mean()) + float(values.std(ddof=1)) * z


def parametric_cvar(returns: pd.Series, confidence: float) -> float:
    """Normal CVaR: ``-mu + sigma * phi(z) / (1 - confidence)``."""
    check_confidence(confidence)
    values = finite_values(returns, minimum=2, statistic="Parametric CVaR")
    z = _STANDARD_NORMAL.inv_cdf(confidence)
    tail_mean = _STANDARD_NORMAL.pdf(z) / (1.0 - confidence)
    return -float(values.mean()) + float(values.std(ddof=1)) * tail_mean


# -- extreme value theory ------------------------------------------------------------------------
# Peaks over a threshold (Pickands 1975; McNeil and Frey 2000; Bozovic 2020, eq. 1 and 10): losses
# beyond the threshold ``u`` follow a generalized Pareto distribution with shape ``xi`` and scale
# ``beta``. Bozovic fits it to principal components of GARCH residuals; here it is fitted to the
# portfolio's own losses, without a volatility model, so the figures are unconditional.

TAIL_SHARE = 0.10  # the threshold is the 90% quantile of losses, so the worst 10% are fitted
MIN_EXCEEDANCES = 30  # fewer losses than this beyond the threshold give no EVT estimate


@dataclass(frozen=True, slots=True)
class GpdTail:
    """A generalized Pareto fit to the losses beyond ``threshold`` (positive loss units)."""

    threshold: float
    shape: float  # xi: above 0 is a heavy tail, 0 is exponential, below 0 is bounded
    scale: float  # beta
    exceedances: int
    observations: int


def _profile(excess: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Profile log-likelihood over ``theta = xi / beta`` (Grimshaw 1993), up to a constant.

    For a given theta the best shape is ``mean(log(1 + theta * y))`` and the scale is
    ``shape / theta``; the log-likelihood is then ``-n (log(scale) + shape + 1)``.
    """
    shape = np.log1p(np.outer(theta, excess)).mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        scale = np.where(theta == 0.0, excess.mean(), shape / theta)
        value = -(np.log(scale) + np.where(theta == 0.0, 0.0, shape) + 1.0)
    return np.where(scale > 0.0, value, -np.inf)


def fit_tail(returns: pd.Series, tail_share: float = TAIL_SHARE) -> GpdTail | None:
    """Maximum-likelihood GPD fit to the losses beyond the ``1 - tail_share`` quantile.

    Returns None when fewer than ``MIN_EXCEEDANCES`` losses lie beyond the threshold.
    """
    losses = -finite_values(returns, minimum=2, statistic="EVT tail fit")
    threshold = float(np.quantile(losses, 1.0 - tail_share))
    excess = losses[losses > threshold] - threshold
    if excess.size < MIN_EXCEEDANCES:
        return None
    mean, top = float(excess.mean()), float(excess.max())
    grid = np.concatenate(
        [np.linspace(-1.0 / top, 0.0, 400)[1:], np.geomspace(1e-6 / mean, 1e3 / mean, 1200)]
    )
    best = int(np.argmax(_profile(excess, grid)))
    low, high = grid[max(best - 1, 0)], grid[min(best + 1, grid.size - 1)]
    for _ in range(60):  # golden-section search between the grid neighbours of the best point
        a, b = high - 0.618 * (high - low), low + 0.618 * (high - low)
        values = _profile(excess, np.array([a, b]))
        low, high = (low, b) if values[0] >= values[1] else (a, high)
    theta = 0.5 * (low + high)
    shape = float(np.log1p(theta * excess).mean())
    scale = float(shape / theta) if theta != 0.0 else mean
    return GpdTail(threshold, shape, scale, int(excess.size), int(losses.size))


def evt_var(tail: GpdTail | None, confidence: float) -> float:
    """``u + beta/xi * ((n/N_u * (1 - q))^(-xi) - 1)``; NaN when q is not beyond the threshold."""
    check_confidence(confidence)
    if tail is None or 1.0 - confidence >= tail.exceedances / tail.observations:
        return float("nan")
    ratio = tail.observations / tail.exceedances * (1.0 - confidence)
    if abs(tail.shape) < 1e-9:
        return tail.threshold - tail.scale * float(np.log(ratio))
    growth: float = ratio ** (-tail.shape) - 1.0
    return tail.threshold + tail.scale / tail.shape * growth


def evt_cvar(tail: GpdTail | None, confidence: float) -> float:
    """``(VaR + beta - xi u) / (1 - xi)``; NaN when the tail is too heavy (xi >= 1) for a mean."""
    value = evt_var(tail, confidence)
    if tail is None or not np.isfinite(value) or tail.shape >= 1.0:
        return float("nan")
    return (value + tail.scale - tail.shape * tail.threshold) / (1.0 - tail.shape)
