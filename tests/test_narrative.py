"""The plain-language summary repeats the result's own figures."""

from __future__ import annotations

import pandas as pd

from portfolio_risk import analyse
from portfolio_risk.sample_data import BENCHMARK, generate_sample_prices, sample_weights
from portfolio_risk.ui.narrative import summary_sentences


def test_sample_summary_states_the_key_figures() -> None:
    result = analyse(generate_sample_prices(), sample_weights(), benchmark=BENCHMARK)
    text = " ".join(summary_sentences(result))
    assert "returned 7.05% a year, 22.66% in total" in text
    assert "volatility of 10.30%" in text
    assert "beta to it was 0.94" in text
    assert "deepest fall was 11.65%, from 2022-08-15 to 2023-04-10" in text
    assert "back at its previous high on 2023-11-15" in text
    assert "SYN_EQ_US carries 44% of the portfolio's risk with 30% of its weight" in text
    assert "one day in 20 the loss was 1.00% or more" in text


def test_summary_without_benchmark_or_second_holding() -> None:
    prices = generate_sample_prices()[["SYN_EQ_US"]]
    result = analyse(prices, pd.Series({"SYN_EQ_US": 1.0}))
    text = " ".join(summary_sentences(result))
    assert "benchmark" not in text
    assert "of the portfolio's risk" not in text
