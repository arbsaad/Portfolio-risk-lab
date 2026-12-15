"""Stress tests against hand-worked examples."""

from __future__ import annotations

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from portfolio_risk.errors import DataValidationError
from portfolio_risk.stress import asset_betas, holding_shocks, market_shock, worst_periods


def test_holding_shock_is_weight_times_shock() -> None:
    # 60% in a holding that falls 20% costs the portfolio 12%.
    out = holding_shocks(pd.Series({"A": 0.6, "B": 0.4}), -0.20)
    assert out.tolist() == pytest.approx([-0.12, -0.08])


def test_market_shock_scales_each_holding_by_its_beta() -> None:
    # A moves twice the benchmark, B half of it plus a constant, so betas are 2 and 0.5.
    # Half in each and a 10% market fall: moves -20% and -5%, portfolio -12.5% (beta 1.25).
    bench = pd.Series([0.01, -0.02, 0.015, -0.005, 0.03])
    assets = pd.DataFrame({"A": 2 * bench, "B": 0.5 * bench + 0.001})
    betas = asset_betas(assets, bench)
    assert betas.tolist() == pytest.approx([2.0, 0.5])
    out = market_shock(betas, pd.Series({"A": 0.5, "B": 0.5}), -0.10)
    assert out["beta"].tolist() == pytest.approx([2.0, 0.5])
    assert out["holding_move"].tolist() == pytest.approx([-0.20, -0.05])
    assert out["portfolio_change"].sum() == pytest.approx(-0.125)


def test_market_shock_needs_a_moving_benchmark() -> None:
    flat = pd.Series([0.01, 0.01, 0.01])
    with pytest.raises(DataValidationError, match="constant"):
        asset_betas(pd.DataFrame({"A": [0.1, 0.2, 0.3]}), flat)


# Two calendar weeks. Week 1 (6-10 Jan 2025): -1%, -2%, then flat: 0.99 * 0.98 - 1 = -2.98%.
# Week 2 (13-17 Jan): -5% on Monday, +10% on Tuesday: 0.95 * 1.10 - 1 = +4.5%.
DAYS = pd.bdate_range("2025-01-06", periods=10)
RETURNS = pd.Series([-0.01, -0.02, 0, 0, 0, -0.05, 0.10, 0, 0, 0], index=DAYS)


def test_worst_single_periods_are_listed_worst_first() -> None:
    out = worst_periods(RETURNS, "period", count=2)
    assert out["return"].tolist() == pytest.approx([-0.05, -0.02])
    assert out["start"].iloc[0] == pd.Timestamp("2025-01-13")


def test_worst_weeks_compound_within_the_calendar_week() -> None:
    out = worst_periods(RETURNS, "week", count=5)
    assert out["return"].tolist() == pytest.approx([0.99 * 0.98 - 1, 0.95 * 1.10 - 1])
    assert out["start"].iloc[0] == pd.Timestamp("2025-01-06")
    assert out["end"].iloc[0] == pd.Timestamp("2025-01-10")


def test_worst_month_is_the_whole_sample_here() -> None:
    out = worst_periods(RETURNS, "month")
    growth = float((1 + RETURNS.to_numpy()).prod()) - 1
    assert out["return"].tolist() == pytest.approx([growth])


def _tab(benchmark: str | None) -> None:
    # AppTest.from_function runs only this function's source, so it imports for itself.
    from portfolio_risk import analyse  # noqa: PLC0415
    from portfolio_risk.sample_data import BENCHMARK, generate_sample_prices, sample_weights  # noqa: PLC0415
    from portfolio_risk.ui import stress_view  # noqa: PLC0415

    prices = generate_sample_prices()
    prices = prices if benchmark else prices.drop(columns=BENCHMARK)
    result = analyse(prices, sample_weights(), benchmark=BENCHMARK if benchmark else None)
    stress_view.render(result, BENCHMARK if benchmark else None)


def test_stress_tab_shows_shocks_and_worst_periods() -> None:
    app = AppTest.from_function(_tab, args=("yes",), default_timeout=60).run()
    assert not app.exception
    assert not app.error
    text = "".join(m.value for m in app.markdown)
    assert "If one holding falls by 20%" in text
    assert "<td>Portfolio</td>" in text  # the market-shock total row
    assert "Worst calendar weeks" in text
    next(n for n in app.number_input if n.label == "Fall to test (%)").set_value(10.0).run()
    assert "If one holding falls by 10%" in "".join(m.value for m in app.markdown)


def test_stress_tab_without_benchmark_explains_the_market_shock() -> None:
    app = AppTest.from_function(_tab, args=(None,), default_timeout=60).run()
    assert not app.exception
    assert any("Choose a benchmark" in c.value for c in app.caption)
