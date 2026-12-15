"""The interface with an offline price source, used for documentation screenshots and checks.

The real app downloads prices from Yahoo Finance. Screenshots must not depend on the network, so
this wrapper swaps in a provider that serves the bundled US sample (Kenneth R. French Data
Library) under its own names, for example ``US_TECH``. Nothing here is part of the installed
package.

    streamlit run scripts/demo_app.py
"""

from __future__ import annotations

import datetime as dt

from portfolio_risk.data import PriceSeries, SymbolMatch
from portfolio_risk.errors import DataProviderError
from portfolio_risk.sample_data import sample_prices
from portfolio_risk.ui import app, market

NAMES = {
    "US_CONSUMER": "US consumer industries",
    "US_MANUFACTURING": "US manufacturing industries",
    "US_TECH": "US technology industries",
    "US_HEALTH": "US health industries",
    "US_OTHER": "US other industries",
    "US_MARKET": "US stock market",
}


class DemoProvider:
    name = "Offline copy of the bundled US sample (Kenneth R. French Data Library)"

    def search(self, query: str, limit: int = 10) -> list[SymbolMatch]:
        q = query.strip().lower()
        return [
            SymbolMatch(symbol, name, "French Data Library", "INDEX")
            for symbol, name in NAMES.items()
            if q in symbol.lower() or q in name.lower()
        ][:limit]

    def download(self, symbol: str, start: dt.date, end: dt.date) -> PriceSeries:
        if symbol not in NAMES:
            raise DataProviderError(f"No prices returned for {symbol}.")
        prices = sample_prices()[symbol].loc[str(start) : str(end)].rename(symbol)
        if prices.empty:
            raise DataProviderError(f"No prices returned for {symbol}.")
        return PriceSeries(symbol, prices, "USD")


market.PROVIDER_FACTORY = DemoProvider
app.main()
