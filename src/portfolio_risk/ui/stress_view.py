"""The Stress tab: set shocks to holdings or the market, and the worst periods in the data."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from portfolio_risk.analysis import AnalysisResult
from portfolio_risk.ui import formatting, stress_tables

SHOCK_KEY = "stress_shock"  # percent, read by the report too
VALUE_KEY = "stress_value"


def _table(frame: pd.DataFrame) -> None:
    st.markdown(formatting.html_table(frame), unsafe_allow_html=True)


def chosen_shock() -> float:
    """The fall set in the tab, as a negative fraction; the default until the tab is opened."""
    return -float(st.session_state.get(SHOCK_KEY, -stress_tables.DEFAULT_SHOCK * 100)) / 100.0


def chosen_value() -> float | None:
    value = st.session_state.get(VALUE_KEY)
    return float(value) if value else None


def render(result: AnalysisResult, benchmark: str | None) -> None:
    st.caption(
        "What a sudden fall would do to the portfolio at its target weights, and the worst "
        "stretches in your own data. These show exposure, not how likely a fall is."
    )
    left, right = st.columns(2)
    left.number_input(
        "Fall to test (%)",
        min_value=1.0,
        max_value=100.0,
        value=-stress_tables.DEFAULT_SHOCK * 100,
        step=5.0,
        key=SHOCK_KEY,
    )
    right.number_input(
        "Portfolio value",
        min_value=0.0,
        value=100_000.0,
        step=10_000.0,
        format="%.0f",
        key=VALUE_KEY,
        help="Used only to show the changes as amounts. In the currency of your prices.",
    )
    shock, value = chosen_shock(), chosen_value()

    st.markdown(f"**If one holding falls by {-shock:.0%}**")
    _table(stress_tables.holding_frame(result, shock, value))

    st.markdown(f"**If the market falls by {-shock:.0%}**")
    market = stress_tables.market_frame(result, shock, value)
    if market is None:
        st.caption("Choose a benchmark in the sidebar to estimate a market-wide fall.")
    else:
        _table(market)
        st.caption(stress_tables.MARKET_NOTE.replace("the benchmark", str(benchmark)))

    for grouping, title in stress_tables.WORST.items():
        st.markdown(f"**{title}**")
        _table(stress_tables.worst_frame(result, grouping, value))
