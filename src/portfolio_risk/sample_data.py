"""Bundled sample data: real US market history from the Kenneth R. French Data Library.

Daily value-weighted returns, dividends included, of five US industry portfolios (consumer,
manufacturing, technology, health and other) and of the whole US stock market, from 2000 to
the latest month in the library, turned into index levels that start at 100. The file is
rebuilt with ``scripts/fetch_sample_data.py``.

Source: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
Copyright Eugene F. Fama and Kenneth R. French. These are portfolios built from CRSP data, not
funds that can be bought; they show how real markets behaved, including 2000-02, 2008 and 2020.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files

import pandas as pd

BENCHMARK = "US_MARKET"
SOURCE_NOTE = "US industry and market returns, Kenneth R. French Data Library"
_WEIGHTS = {
    "US_TECH": 0.30,
    "US_CONSUMER": 0.20,
    "US_HEALTH": 0.20,
    "US_MANUFACTURING": 0.15,
    "US_OTHER": 0.15,
}


def sample_weights() -> pd.Series:
    """Target weights for the sample portfolio. The benchmark is not part of the portfolio."""
    return pd.Series(_WEIGHTS, name="weight").rename_axis("ticker")


@cache
def _load() -> pd.DataFrame:
    with files("portfolio_risk.data").joinpath("sample_prices.csv").open() as handle:
        return pd.read_csv(handle, index_col="date", parse_dates=["date"])


def sample_prices() -> pd.DataFrame:
    """Daily index levels for the five industries and the market benchmark (a fresh copy)."""
    return _load().copy()
