"""Simple stress tests: set shocks to holdings or the market, and the worst periods on record.

The shocks are instantaneous and linear: a holding that falls by ``s`` changes the portfolio by
``w * s``, and a market fall of ``s`` moves each holding by ``beta * s``. They show exposure, not
probability; nothing here says how likely a shock is.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from portfolio_risk._checks import finite_values, is_constant
from portfolio_risk.errors import DataValidationError

#: Calendar groupings for ``worst_periods``: one observation, calendar weeks, calendar months.
GROUPINGS = {"period": None, "week": "W", "month": "M"}


def holding_shocks(weights: pd.Series, shock: float) -> pd.Series:
    """Portfolio change if each holding alone moves by ``shock`` (``-0.2`` is a 20% fall)."""
    return (weights * shock).rename("portfolio_change")


def asset_betas(asset_returns: pd.DataFrame, benchmark_returns: pd.Series) -> pd.Series:
    """Each asset's beta to the benchmark, ``cov(r_i, r_b) / var(r_b)``."""
    b = finite_values(benchmark_returns, minimum=3, statistic="Asset betas")
    if is_constant(b):
        raise DataValidationError("The benchmark has constant returns, so betas are undefined.")
    matrix = asset_returns.to_numpy(dtype=np.float64)
    centred = matrix - matrix.mean(axis=0)
    betas = (centred.T @ (b - b.mean())) / (len(b) - 1) / float(b.var(ddof=1))
    return pd.Series(betas, index=asset_returns.columns, name="beta")


def market_shock(betas: pd.Series, weights: pd.Series, shock: float) -> pd.DataFrame:
    """Each holding's estimated move in a market fall of ``shock`` and its share of the total.

    A holding moves by ``beta_i * shock``; the portfolio changes by ``sum(w_i * beta_i) * shock``,
    the portfolio beta times the shock.
    """
    moves = betas.reindex(weights.index) * shock
    return pd.DataFrame(
        {
            "weight": weights,
            "beta": betas.reindex(weights.index),
            "holding_move": moves,
            "portfolio_change": weights * moves,
        }
    )


def worst_periods(returns: pd.Series, grouping: str = "period", count: int = 5) -> pd.DataFrame:
    """The ``count`` lowest compounded returns per single period, calendar week or month.

    Each row has the first and last observation of the group and the compounded return, worst
    first. Groups never overlap, so one crash is listed once per grouping.
    """
    if grouping not in GROUPINGS:
        raise DataValidationError(f"grouping must be one of {list(GROUPINGS)}.")
    finite_values(returns, minimum=1, statistic="Worst periods")
    dates = pd.DatetimeIndex(returns.index)
    rule = GROUPINGS[grouping]
    keys = np.arange(len(dates)) if rule is None else dates.to_period(rule).asi8
    frame = pd.DataFrame({"start": dates, "end": dates, "growth": 1.0 + returns.to_numpy()})
    grouped = frame.groupby(keys, sort=False).agg(
        start=("start", "first"), end=("end", "last"), growth=("growth", "prod")
    )
    grouped["return"] = grouped.pop("growth") - 1.0
    return grouped.nsmallest(count, "return").reset_index(drop=True)
