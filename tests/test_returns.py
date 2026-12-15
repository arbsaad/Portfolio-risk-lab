"""Return calculations against hand-worked examples.

Prices 100, 110, 99, 108.9 give returns +10%, -10%, +10%. Compounded:
1.10 * 0.90 * 1.10 = 1.089, so the total return is 8.9%.
"""

from __future__ import annotations

import pandas as pd
import pytest

from portfolio_risk.errors import ConfigurationError, DataValidationError, InsufficientDataError
from portfolio_risk.returns import (
    annualised_return,
    portfolio_returns,
    simple_returns,
    to_period_rate,
    total_return,
    turnover,
    wealth_index,
)

DATES = pd.bdate_range("2024-01-01", periods=4)
PRICES = pd.DataFrame({"A": [100.0, 110.0, 99.0, 108.9]}, index=DATES)


def test_simple_returns_drop_first_row_and_match_hand_values() -> None:
    result = simple_returns(PRICES)
    assert list(result.index) == list(DATES[1:])
    assert result["A"].tolist() == pytest.approx([0.10, -0.10, 0.10])


def test_total_return_compounds() -> None:
    returns = simple_returns(PRICES)["A"]
    assert total_return(returns) == pytest.approx(0.089)


def test_annualised_return_uses_geometric_scaling() -> None:
    returns = simple_returns(PRICES)["A"]
    # Three observations. With 3 periods per year the sample is exactly one year.
    assert annualised_return(returns, 3) == pytest.approx(0.089)
    # With 6 periods per year the sample is half a year: 1.089 ** 2 - 1.
    assert annualised_return(returns, 6) == pytest.approx(0.185921)


def test_to_period_rate_decompounds() -> None:
    assert to_period_rate(0.21, 2) == pytest.approx(0.10)
    assert to_period_rate(0.0, 252) == 0.0


def test_portfolio_returns_is_weighted_sum_in_weight_order() -> None:
    asset_returns = pd.DataFrame(
        {"A": [0.10, -0.10, 0.10], "B": [0.02, 0.02, 0.02]}, index=DATES[1:]
    )
    weights = pd.Series({"B": 0.5, "A": 0.5})
    result = portfolio_returns(asset_returns, weights)
    assert result.tolist() == pytest.approx([0.06, -0.04, 0.06])
    assert result.name == "portfolio"


# Two assets, half each. A gains 10% twice, B is flat.
# Every period: both returns are 0.5 * 10% = 5%.
# Buy-and-hold: after period 1 the holdings are 0.55 and 0.50 (value 1.05); after period 2
# they are 0.605 and 0.50 (value 1.105), so period 2 returns 1.105 / 1.05 - 1 = 5.238%.
DRIFT = pd.DataFrame({"A": [0.10, 0.10], "B": [0.0, 0.0]})
HALF = pd.Series({"A": 0.5, "B": 0.5})


def test_buy_and_hold_lets_weights_drift() -> None:
    returns = DRIFT.set_axis(pd.to_datetime(["2024-01-02", "2024-01-03"]))
    assert portfolio_returns(returns, HALF, "every period").tolist() == pytest.approx([0.05, 0.05])
    assert portfolio_returns(returns, HALF, "never").tolist() == pytest.approx(
        [0.05, 1.105 / 1.05 - 1.0]
    )


def test_calendar_rebalancing_resets_weights_at_each_boundary() -> None:
    # The two returns fall in different months, so monthly rebalancing resets in between and
    # matches constant weights, while annual rebalancing lets the weights drift.
    returns = DRIFT.set_axis(pd.to_datetime(["2024-01-31", "2024-02-01"]))
    assert portfolio_returns(returns, HALF, "monthly").tolist() == pytest.approx([0.05, 0.05])
    assert portfolio_returns(returns, HALF, "quarterly").tolist() == pytest.approx(
        [0.05, 1.105 / 1.05 - 1.0]
    )
    assert portfolio_returns(returns, HALF, "annually").tolist() == pytest.approx(
        [0.05, 1.105 / 1.05 - 1.0]
    )


def test_buy_and_hold_compounds_to_the_holdings_value() -> None:
    # Over the whole sample, buy-and-hold must equal the weighted growth of each asset.
    dates = pd.bdate_range("2024-01-01", periods=60)
    rng = pd.Series(range(60), dtype=float).to_numpy()
    returns = pd.DataFrame(
        {"A": (rng % 7 - 3) / 100, "B": (rng % 5 - 2) / 50, "C": 0.001}, index=dates
    )
    w = pd.Series({"A": 0.2, "B": 0.3, "C": 0.5})
    growth = float(((1 + returns).prod() * w).sum())
    held = (1 + portfolio_returns(returns, w, "never")).to_numpy().prod()
    assert float(held) == pytest.approx(growth)


def test_unknown_rebalancing_rule_is_rejected() -> None:
    with pytest.raises(ConfigurationError, match="rebalancing"):
        portfolio_returns(DRIFT, HALF, "weekly")


def test_portfolio_returns_rejects_unknown_asset() -> None:
    asset_returns = pd.DataFrame({"A": [0.01, 0.02]})
    with pytest.raises(DataValidationError, match="'C'"):
        portfolio_returns(asset_returns, pd.Series({"A": 0.5, "C": 0.5}))


def test_wealth_index_has_initial_point_at_start_label() -> None:
    returns = simple_returns(PRICES)["A"]
    wealth = wealth_index(returns, start=DATES[0])
    assert list(wealth.index) == list(DATES)
    assert wealth.tolist() == pytest.approx([1.0, 1.10, 0.99, 1.089])


def test_wealth_index_scales_with_initial_value() -> None:
    returns = simple_returns(PRICES)["A"]
    assert wealth_index(returns, start=DATES[0], initial=1000.0).iloc[-1] == pytest.approx(1089.0)


def test_non_finite_returns_are_rejected() -> None:
    with pytest.raises(DataValidationError, match="NaN or infinite"):
        total_return(pd.Series([0.01, float("nan")]))


def test_empty_returns_are_rejected() -> None:
    with pytest.raises(InsufficientDataError):
        total_return(pd.Series([], dtype=float))


def _two_assets() -> pd.DataFrame:
    # Day 1: A +10%, B flat. Every other day nothing moves. Jan 30 to Feb 2 crosses a month.
    days = pd.to_datetime(["2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02"])
    return pd.DataFrame({"A": [0.10, 0.0, 0.0, 0.0], "B": [0.0, 0.0, 0.0, 0.0]}, index=days)


def test_turnover_by_hand() -> None:
    w = pd.Series({"A": 0.5, "B": 0.5})
    # After day 1 the holdings are 0.55 and 0.50, weights 0.55/1.05 and 0.50/1.05. Restoring
    # 50/50 trades |0.5 - 0.5238| + |0.5 - 0.4762| = 0.05 / 1.05 of the portfolio.
    daily = turnover(_two_assets(), w, "every period").to_numpy()
    assert daily == pytest.approx([0.0, 0.05 / 1.05, 0.0, 0.0])
    monthly = turnover(_two_assets(), w, "monthly").to_numpy()
    assert monthly == pytest.approx([0.0, 0.0, 0.05 / 1.05, 0.0])  # reset on 1 February
    assert turnover(_two_assets(), w, "never").sum() == 0.0


def test_trading_cost_takes_cost_times_turnover_from_that_period() -> None:
    w = pd.Series({"A": 0.5, "B": 0.5})
    gross = portfolio_returns(_two_assets(), w, "every period")
    net = portfolio_returns(_two_assets(), w, "every period", cost_bps=100.0)
    assert net.iloc[0] == pytest.approx(gross.iloc[0])  # the first purchase is not charged
    assert net.iloc[1] == pytest.approx(-0.01 * 0.05 / 1.05)
    never = portfolio_returns(_two_assets(), w, "never", cost_bps=100.0)
    assert never.equals(portfolio_returns(_two_assets(), w, "never"))
