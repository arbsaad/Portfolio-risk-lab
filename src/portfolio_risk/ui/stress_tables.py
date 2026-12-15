"""Display tables for the stress tests, shared by the Stress tab and the reports. No Streamlit."""

from __future__ import annotations

import pandas as pd

from portfolio_risk.analysis import AnalysisResult
from portfolio_risk.stress import holding_shocks, market_shock, worst_periods
from portfolio_risk.ui import formatting

DEFAULT_SHOCK = -0.20
WORST = {"period": "Worst single periods", "week": "Worst calendar weeks", "month": "Worst months"}
MARKET_NOTE = (
    "Each holding moves by its beta to the benchmark times the market fall. Betas come from the "
    "same returns as the rest of the analysis and can change."
)


def _money(value: float) -> str:
    return f"{value:+,.0f}"


def _with_amounts(frame: pd.DataFrame, changes: pd.Series, value: float | None) -> pd.DataFrame:
    if value is not None:
        frame["Amount"] = [_money(c * value) for c in changes]
    return frame


def holding_frame(result: AnalysisResult, shock: float, value: float | None) -> pd.DataFrame:
    weights = result.weights[result.weights > 0]
    changes = holding_shocks(weights, shock).sort_values()
    frame = pd.DataFrame(
        {
            "Holding": changes.index.astype(str),
            "Weight": [formatting.percent(weights[n], 1) for n in changes.index],
            "Portfolio change": [formatting.percent(c) for c in changes],
        }
    )
    return _with_amounts(frame, changes, value)


def market_frame(result: AnalysisResult, shock: float, value: float | None) -> pd.DataFrame | None:
    """Holding-by-holding market fall with a portfolio total row; None without a benchmark."""
    if "beta" not in result.asset_table:
        return None
    weights = result.weights[result.weights > 0]
    market = market_shock(result.asset_table["beta"], weights, shock)
    changes = pd.concat(
        [market["portfolio_change"], pd.Series({"Portfolio": market["portfolio_change"].sum()})]
    )
    frame = pd.DataFrame(
        {
            "Holding": changes.index.astype(str),
            "Beta": [*(formatting.ratio(b) for b in market["beta"]), ""],
            "Holding move": [*(formatting.percent(m) for m in market["holding_move"]), ""],
            "Portfolio change": [formatting.percent(c) for c in changes],
        }
    )
    return _with_amounts(frame, changes, value)


def worst_frame(result: AnalysisResult, grouping: str, value: float | None) -> pd.DataFrame:
    worst = worst_periods(result.portfolio_returns, grouping)
    when = [
        formatting.day(s) if grouping == "period" else f"{formatting.day(s)} to {formatting.day(e)}"
        for s, e in zip(worst["start"], worst["end"], strict=True)
    ]
    frame = pd.DataFrame({"When": when, "Return": [formatting.percent(r) for r in worst["return"]]})
    return _with_amounts(frame, worst["return"], value)
