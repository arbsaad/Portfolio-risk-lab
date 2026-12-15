# Portfolio Risk Lab

[![CI](https://github.com/exfps/Portfolio-risk-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/exfps/Portfolio-risk-lab/actions/workflows/ci.yml)
![Python 3.12 to 3.15](https://img.shields.io/badge/python-3.12%20to%203.15-blue)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green)](LICENSE)

Most people who hold a handful of funds or stocks can see a price chart, but not the things that
actually matter when markets turn: how far the portfolio has fallen before, how long it took to
come back, which holding carries most of the risk, and what a bad day might cost. Spreadsheets
can answer those questions, but they get them wrong in quiet ways, like dividing by the wrong
number in the Sortino ratio or filling gaps in the data without telling you.

Portfolio Risk Lab is a Python library with a small web app on top. You give it prices and
weights, and it works out returns, volatility, drawdowns, Value at Risk, concentration, how much
risk each holding contributes, and how the portfolio compares with a benchmark. Every formula is
written down in [docs/methodology.md](docs/methodology.md) and checked against a worked example
in the tests. Read the limits near the end before you rely on it.

![The app showing the built-in US sample](screenshots/overview.png)

## Trying it

On a Mac, the easiest way is the download on the
[latest release](https://github.com/exfps/Portfolio-risk-lab/releases/latest). Get
`Portfolio-Risk-Lab-1.0.0-mac.zip`, unzip it and double-click `Portfolio Risk Lab.command`. The
first time, it sets itself up in its own folder, which takes a minute or two, and then the app
opens in your browser. You need Python 3.12 or newer from
[python.org](https://www.python.org/downloads/macos/). Because the launcher isn't signed, macOS
may block it the first time; click *Open Anyway* under Privacy & Security in System Settings.
The read-me in the zip walks through it.

From the source, the steps are the same on macOS, Linux and Windows:

```bash
git clone https://github.com/exfps/portfolio-risk-lab.git
cd portfolio-risk-lab
python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\Activate.ps1
python -m pip install -e ".[app,data]"
portfolio-risk-lab
```

A browser tab opens at `http://localhost:8501` with the built-in sample loaded. That sample is
real market history: daily returns of five US industry portfolios and the whole US market from
2000 to October 2026, taken from Kenneth French's data library. Switch the sidebar to *Upload CSV
files* to use your own data, or to *Search and download* to pull prices from Yahoo Finance; that
list starts with a mix of six real funds (SPY, VEA, VWO, IEF, LQD, GLD) you can change. If the
`portfolio-risk-lab` command isn't found, `python -m portfolio_risk` does the same thing.

## What it does

The basics are total and annual return, volatility, the Sharpe and Sortino ratios, and the full
drawdown picture: the deepest fall, when it started, when it bottomed and when it recovered. On
top of that it reports the average drawdown, the Ulcer index and the conditional drawdown, along
with the Calmar, pain and Martin ratios, following Geboers, Depaire and Annaert's 2022 review of
drawdown measures. Value at Risk and expected shortfall come three ways: straight from history,
from a normal distribution, and from extreme value theory, which fits the worst tenth of losses
the way Božović (2020) describes. The last one matters because real losses have fatter tails
than the normal curve allows.

You can choose how often the portfolio is rebalanced (every day, monthly, quarterly, yearly or
never) and charge a trading cost on each reset, and every number follows that choice. The
Compare tab puts up to five portfolios side by side on the same dates and can suggest two of
its own: the lowest-risk mix and an equal-risk mix. Following Kolm, Tütüncü and Fabozzi (2014),
those suggestions use a shrunk covariance so they don't chase noise, and you can cap how much
any one holding gets. There's also a stress test for a sudden fall in one holding or the whole
market, a classic tearsheet, a Monte Carlo projection, and a rolling check of whether recent
results are holding up.

Everything can be exported as a PDF report or an Excel workbook. Page 1 opens with a short
summary in plain words, the benchmark next to each headline figure and a table of holdings, and
you pick which sections go in. Example files built from the sample are in
[examples/](examples/sample_report.pdf).

| | |
|---|---|
| ![Risk tab](screenshots/risk.png) | ![Comparing portfolios](screenshots/compare.png) |
| ![Monte Carlo projection](screenshots/monte-carlo.png) | ![Page 1 of the PDF report](screenshots/report-pdf.png) |

More screenshots are in [screenshots/](screenshots/), and the
[user guide](docs/user-guide.md) walks through every tab.

## What the sample shows

The sample portfolio holds 30% technology, 20% consumer, 20% health, 15% manufacturing and 15%
everything else, reset to those weights every day. Over the 26.8 years it returned 9.28% a year
(977.75% in total) with 18.65% annual volatility, a Sharpe ratio of 0.57, and a beta of 0.95 to
the US market. Its worst fall was 50.15%, from October 2007 to March 2009, and it took until
February 2011 to get back to its old high. On a bad day, one in a hundred, it lost 3.28% or
more; the normal distribution would have guessed 2.69%, and the extreme-value fit says 3.33%.

## Using it from Python

Prices are a CSV with a `date` column and one column per ticker. Weights are a two-column CSV
of `ticker,weight` with fractions that add up to 1.

```python
from portfolio_risk import AnalysisConfig, analyse, load_prices, load_weights

prices = load_prices("src/portfolio_risk/data/sample_prices.csv")  # or your own file
weights = load_weights("examples/sample_weights.csv")
config = AnalysisConfig(rebalancing="monthly", cost_bps=10)
result = analyse(prices, weights, config, benchmark="US_MARKET")

print(result.performance.sharpe_ratio)
print(result.performance.drawdown.max_drawdown)
print(result.risk_contribution)
```

Bad files are rejected with a message that names the line and the problem, and anything
doubtful, like a short history or a suspicious jump in price, comes back in `result.warnings`.
The [user guide](docs/user-guide.md) has the file formats, every setting and every error message.

## How it's built

The core is plain Python with NumPy and pandas. It has no interface, makes no network calls
and writes no files. The app uses Streamlit and Altair, the reports use reportlab and openpyxl,
and price download uses the unofficial `yfinance` package. Installing with `.[app]` gives you
the app without download, and plain `-e .` gives you just the library. More on the layout is in
[docs/architecture.md](docs/architecture.md).

To run the checks:

```bash
python -m pip install -e ".[dev]"
python -m pytest --cov
ruff check . && ruff format --check . && mypy
```

There are 570 tests, with 96% line coverage. Each measure is tested against a number worked out
by hand, against rules that must always hold (risk contributions add up to 1, expected shortfall
is never below VaR), and against broken input. CI runs them on Linux and Windows with Python
3.12 to 3.15. `scripts/browser_check.py` also drives the running app in a real browser; it last
passed 28 of 28 checks on macOS with Python 3.15.

## Limits

This describes the past and nothing more. VaR and the ratios assume the history you supply is
representative and that returns are roughly independent from day to day, which real markets
don't quite honour. Tail figures from less than about a year of daily data are shaky. Trading
costs are a flat rate on what's traded, with no taxes or market impact, and only long positions
are supported. Prices are assumed to be adjusted for dividends and splits and in one currency;
only downloaded prices can be converted. The Monte Carlo projection describes a model fitted to
your data, not the future. Download and screenshot import have only been tested against fake
services, and the reports have been checked by reading the files back and in LibreOffice, not in
Microsoft Excel. The full list is in [docs/methodology.md](docs/methodology.md#15-limitations),
and what's planned next is in [docs/roadmap.md](docs/roadmap.md). None of this is investment
advice.

## Data and credits

The sample prices in `src/portfolio_risk/data/sample_prices.csv` are built from the
[Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html),
using the daily value-weighted returns of the five industry portfolios and of the market, with
dividends included. The library's files are marked "Copyright Eugene F. Fama and Kenneth R.
French". They are free to download and widely used in teaching and research, and they are
credited here; check that notice before any commercial use. `scripts/fetch_sample_data.py`
rebuilds the file.

Prices from *Search and download* come from Yahoo Finance, whose terms limit them to personal
use. Nothing downloaded is stored in this repository. For commercial use, plug in a licensed
provider through `portfolio_risk.data.base`.

The app bundles the Inter font under the SIL Open Font License 1.1, so it never calls a font
service.

## Privacy

The library sends nothing anywhere, and the app keeps uploads in memory only. Two optional
features make requests, and only when you use them: price download sends ticker symbols and
dates to Yahoo, and screenshot import sends the image to the AI provider you pick, with the API
key you type in. That key is kept for the session and never saved. Please don't commit real
holdings to a public repository. [SECURITY.md](SECURITY.md) has the details.

## Contributing and licence

Contributions are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) explains how. Any change to a
formula needs a test worked out by hand and an update to the methodology. The code is under the
MIT licence; see [LICENSE](LICENSE).
