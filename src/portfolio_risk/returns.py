"""Return calculations.

Conventions
-----------
* Returns are simple (arithmetic) period returns expressed as decimals: 0.01 is one percent.
* A return series with ``n`` observations is derived from ``n + 1`` prices.
* Portfolio returns start from the target weights. Between rebalancing dates each holding
  drifts with its own return; ``rebalancing`` sets how often weights are reset to target.
"""

from __future__ import annotations

import math
from collections.abc import Hashable

import numpy as np
import numpy.typing as npt
import pandas as pd

from portfolio_risk._checks import finite_values
from portfolio_risk.errors import ConfigurationError, DataValidationError


def to_period_rate(annual_rate: float, periods_per_year: int) -> float:
    """Convert an annual rate to a per-period rate by geometric de-compounding.

    ``(1 + annual) ** (1 / periods_per_year) - 1``.
    """
    return float((1.0 + annual_rate) ** (1.0 / periods_per_year) - 1.0)


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Simple returns ``P_t / P_{t-1} - 1``. The first row, which has no predecessor, is dropped."""
    return (prices / prices.shift(1) - 1.0).iloc[1:]


#: How often weights are reset to target. Calendar rules reset at the last observation of each
#: month, quarter or year; "never" is buy-and-hold.
REBALANCING = ("every period", "monthly", "quarterly", "annually", "never")
_CALENDAR = {"monthly": "M", "quarterly": "Q", "annually": "Y"}
REBALANCING_NOTES = {
    "every period": "reset to target weights every period (constant weights)",
    "monthly": "reset to target weights at each month end; holdings drift in between",
    "quarterly": "reset to target weights at each quarter end; holdings drift in between",
    "annually": "reset to target weights at each year end; holdings drift in between",
    "never": "never reset (buy-and-hold); holdings drift from the starting weights",
}


def _blocks(frame: pd.DataFrame, rebalancing: str) -> npt.NDArray[np.int64]:
    """A label per row; a new label starts where the weights are reset to target."""
    if rebalancing == "every period":
        return np.arange(len(frame), dtype=np.int64)
    if rebalancing == "never":
        return np.zeros(len(frame), dtype=np.int64)
    return np.asarray(pd.DatetimeIndex(frame.index).to_period(_CALENDAR[rebalancing]).asi8)


def turnover(asset_returns: pd.DataFrame, weights: pd.Series, rebalancing: str) -> pd.Series:
    """Share of the portfolio traded at the start of each period to restore the target weights.

    It is ``sum_i |w_i - d_i|`` where ``d`` are the weights the holdings drifted to by the end
    of the previous block; zero inside a block and in the first period (the initial purchase
    is not counted). Sold and bought amounts are both counted, as in Kolm, Tutuncu and Fabozzi
    (2014), so a full switch from one asset to another is a turnover of 2.
    """
    frame = asset_returns.loc[:, list(weights.index)]
    w = weights.to_numpy(dtype=np.float64)
    blocks = _blocks(frame, rebalancing)
    growth = (1.0 + frame).groupby(blocks, sort=False).cumprod().to_numpy(dtype=np.float64)
    holdings = growth * w
    drifted = holdings / holdings.sum(axis=1, keepdims=True)
    traded = np.zeros(len(frame))
    starts = np.flatnonzero(np.diff(blocks) != 0) + 1
    traded[starts] = np.abs(w - drifted[starts - 1]).sum(axis=1)
    return pd.Series(traded, index=asset_returns.index, name="turnover")


def portfolio_returns(
    asset_returns: pd.DataFrame,
    weights: pd.Series,
    rebalancing: str = "every period",
    cost_bps: float = 0.0,
) -> pd.Series:
    """Portfolio returns from asset returns, starting each block at the target weights.

    ``every period`` is the weighted sum ``r_p = w' r``. Otherwise the returns are split into
    blocks (calendar months, quarters, years, or one block for ``never``); within a block each
    holding grows with its own returns, so ``r_t = V_t / V_(t-1) - 1`` where
    ``V_t = sum_i w_i prod(1 + r_i)`` over the block so far. Only the columns named in
    ``weights`` are used, in the order of ``weights.index``.

    ``cost_bps`` charges a cost on every amount traded at a reset: the period's return becomes
    ``(1 + r_t)(1 - c * turnover_t) - 1`` with ``c = cost_bps / 10000``.
    """
    if rebalancing not in REBALANCING:
        raise ConfigurationError(f"rebalancing must be one of {list(REBALANCING)}.")
    missing = [name for name in weights.index if name not in asset_returns.columns]
    if missing:
        raise DataValidationError(f"No return series for weighted assets: {missing}.")
    frame = asset_returns.loc[:, list(weights.index)]
    w = weights.to_numpy(dtype=np.float64)
    if rebalancing == "every period":
        combined = frame.to_numpy(dtype=np.float64) @ w
    else:
        blocks = _blocks(frame, rebalancing)
        grouped = (1.0 + frame).groupby(blocks, sort=False)
        value = grouped.cumprod().to_numpy(dtype=np.float64) @ w
        previous = pd.Series(value).groupby(blocks, sort=False).shift(1, fill_value=float(w.sum()))
        combined = value / previous.to_numpy(dtype=np.float64) - 1.0
    if cost_bps:
        traded = turnover(asset_returns, weights, rebalancing).to_numpy()
        combined = (1.0 + combined) * (1.0 - cost_bps / 10_000.0 * traded) - 1.0
    return pd.Series(combined, index=asset_returns.index, name="portfolio")


def wealth_index(returns: pd.Series, start: Hashable, initial: float = 1.0) -> pd.Series:
    """Cumulative value of ``initial`` invested at ``start`` and compounded by ``returns``.

    The result has ``len(returns) + 1`` points: the initial value labelled ``start`` followed
    by the value after each return.
    """
    values = finite_values(returns, minimum=1, statistic="Wealth index")
    levels = initial * np.cumprod(1.0 + values)
    index = pd.Index([start, *returns.index])
    return pd.Series(np.concatenate(([initial], levels)), index=index, name="wealth")


def total_return(returns: pd.Series) -> float:
    """Compounded return over the whole sample, ``prod(1 + r) - 1``."""
    values = finite_values(returns, minimum=1, statistic="Total return")
    return float(np.expm1(np.log1p(values).sum()))


def annualised_return(returns: pd.Series, periods_per_year: int) -> float:
    """Compound annual growth rate, ``prod(1 + r) ** (periods_per_year / n) - 1``."""
    values = finite_values(returns, minimum=1, statistic="Annualised return")
    log_growth = float(np.log1p(values).sum())
    return math.expm1(log_growth * periods_per_year / values.size)
