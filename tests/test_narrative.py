"""The plain-language summary repeats the result's own figures."""

from __future__ import annotations

import pandas as pd

from portfolio_risk import analyse
from portfolio_risk.sample_data import BENCHMARK, sample_prices, sample_weights
from portfolio_risk.ui.narrative import summary_sentences


def test_sample_summary_states_the_key_figures() -> None:
    result = analyse(sample_prices(), sample_weights(), benchmark=BENCHMARK)
    text = " ".join(summary_sentences(result))
    assert "Over 26.8 years" in text
    assert "returned 9.28% a year, 977.75% in total" in text
    assert "volatility of 18.65%" in text
    assert "beta to it was 0.95" in text
    assert "deepest fall was 50.15%, from 2007-10-09 to 2009-03-09" in text
    assert "back at its previous high on 2011-02-04" in text
    assert "US_TECH carries 36% of the portfolio's risk with 30% of its weight" in text
    assert "one day in 20 the loss was 1.79% or more" in text


def test_summary_without_benchmark_or_second_holding() -> None:
    prices = sample_prices()[["US_TECH"]]
    result = analyse(prices, pd.Series({"US_TECH": 1.0}))
    text = " ".join(summary_sentences(result))
    assert "benchmark" not in text
    assert "of the portfolio's risk" not in text
