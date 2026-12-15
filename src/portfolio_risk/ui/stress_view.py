"""The Stress tab: set shocks to holdings or the market, and the worst periods in the data."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from portfolio_risk import PortfolioRiskError
from portfolio_risk.analysis import AnalysisResult
from portfolio_risk.returns import simple_returns
from portfolio_risk.stress import holding_shocks, market_shock, worst_periods
from portfolio_risk.ui import formatting

WORST = {"period": "Worst single periods", "week": "Worst calendar weeks", "month": "Worst months"}


def _money(value: float) -> str:
    return f"{value:+,.0f}"


def _table(frame: pd.DataFrame) -> None:
    st.markdown(formatting.html_table(frame), unsafe_allow_html=True)


def render(result: AnalysisResult, prices: pd.DataFrame, benchmark: str | None) -> None:
    st.caption(
        "What a sudden fall would do to the portfolio at its target weights, and the worst "
        "stretches in your own data. These show exposure, not how likely a fall is."
    )
    left, right = st.columns(2)
    shock = (
        -left.number_input("Fall to test (%)", min_value=1.0, max_value=100.0, value=20.0, step=5.0)
        / 100.0
    )
    value = right.number_input(
        "Portfolio value",
        min_value=0.0,
        value=100_000.0,
        step=10_000.0,
        format="%.0f",
        help="Used only to show the changes as amounts. In the currency of your prices.",
    )
    weights = result.weights[result.weights > 0]

    st.markdown(f"**If one holding falls by {-shock:.0%}**")
    by_holding = holding_shocks(weights, shock).sort_values()
    _table(
        pd.DataFrame(
            {
                "Holding": by_holding.index.astype(str),
                "Weight": [formatting.percent(weights[n], 1) for n in by_holding.index],
                "Portfolio change": [formatting.percent(c) for c in by_holding],
                "Amount": [_money(c * value) for c in by_holding],
            }
        )
    )

    st.markdown(f"**If the market falls by {-shock:.0%}**")
    if benchmark is None:
        st.caption("Choose a benchmark in the sidebar to estimate a market-wide fall.")
    else:
        try:
            columns = [*weights.index, benchmark]
            period = simple_returns(prices[columns].dropna())
            market = market_shock(period[list(weights.index)], period[benchmark], weights, shock)
        except PortfolioRiskError as error:
            st.error(str(error))
        else:
            total = float(market["portfolio_change"].sum())
            rows = pd.DataFrame(
                {
                    "Holding": market.index.astype(str),
                    "Beta": [formatting.ratio(b) for b in market["beta"]],
                    "Holding move": [formatting.percent(m) for m in market["holding_move"]],
                    "Portfolio change": [formatting.percent(c) for c in market["portfolio_change"]],
                    "Amount": [_money(c * value) for c in market["portfolio_change"]],
                }
            )
            total_row = ["Portfolio", "", "", formatting.percent(total), _money(total * value)]
            rows.loc[len(rows)] = total_row
            _table(rows)
            st.caption(
                f"Each holding moves by its beta to {benchmark} times the market fall. Betas "
                "come from the same returns as the rest of the analysis and can change."
            )

    for grouping, title in WORST.items():
        st.markdown(f"**{title}**")
        worst = worst_periods(result.portfolio_returns, grouping)
        same_day = grouping == "period"
        _table(
            pd.DataFrame(
                {
                    "When": [
                        formatting.day(s)
                        if same_day
                        else f"{formatting.day(s)} to {formatting.day(e)}"
                        for s, e in zip(worst["start"], worst["end"], strict=True)
                    ],
                    "Return": [formatting.percent(r) for r in worst["return"]],
                    "Amount": [_money(r * value) for r in worst["return"]],
                }
            )
        )
