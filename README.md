# Portfolio Performance & Risk Lab

[![CI](https://github.com/exfps/Portfolio-risk-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/exfps/Portfolio-risk-lab/actions/workflows/ci.yml)
![Python 3.12 to 3.15](https://img.shields.io/badge/python-3.12%20to%203.15-blue)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green)](LICENSE)

A Python library, with a local web interface, for measuring the performance and risk of a
multi-asset portfolio from price and weight files. It computes returns, volatility,
risk-adjusted ratios, drawdowns, Value at Risk, concentration, risk contribution and
benchmark-relative statistics, rejects malformed input with specific messages, and documents
every formula and assumption.

**Status: early development (0.2.0 in preparation).** The calculation core, input validation,
the Streamlit interface with tearsheet, comparison, Monte Carlo and alpha-decay views, PDF and
Excel reports with selectable sections and a style customiser, and optional price download all
work. Several parts have only been tested offline; see [Known limitations](#known-limitations),
[docs/verification.md](docs/verification.md), the self-review in [docs/audit.md](docs/audit.md) and [Roadmap](#roadmap).

## Quick start

Requires Python 3.12 or newer. The same steps work on macOS, Linux and Windows.

```bash
git clone https://github.com/exfps/portfolio-risk-lab.git
cd portfolio-risk-lab
python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
python -m pip install -e ".[app,data]"
portfolio-risk-lab
```

A browser tab opens at `http://localhost:8501` showing the built-in sample: 27 years of real US
industry and market returns. Switch
the sidebar to **Upload CSV files** to analyse your own prices and weights. If the
`portfolio-risk-lab` command is not found, `python -m portfolio_risk` does the same thing.
Stop the app with Ctrl+C in the terminal. The `data` extra adds price download from Yahoo
Finance; leave it out (`".[app]"`) and the *Search and download* option is hidden.

![Overview](screenshots/overview.png)

## Screenshots

The screenshots are regenerated with `python scripts/capture_screenshots.py`, which serves the
bundled US sample through an offline stand-in for the download provider (`scripts/demo_app.py`).
Most were taken before the sample switched to real data and still show the earlier simulated
series; the PDF report image is current.

| | |
|---|---|
| ![Risk tab](screenshots/risk.png) Risk: drawdown, VaR, contribution to risk | ![Correlation](screenshots/correlation.png) Correlation heatmap |
| ![Benchmark](screenshots/benchmark.png) Benchmark-relative statistics | ![Assumptions](screenshots/assumptions.png) Assumptions in force |
| ![Tearsheet](screenshots/tearsheet.png) Classic tearsheet | ![Compare](screenshots/compare.png) Portfolio comparison |
| ![Monte Carlo](screenshots/monte-carlo.png) Monte Carlo projection | ![Alpha decay](screenshots/alpha-decay.png) Alpha decay |
| ![Export contents](screenshots/export-contents.png) Report sections and file name | ![Export look](screenshots/export-look.png) Report style |
| ![Default list](screenshots/default-list.png) Default stock and index-fund list |
| ![Search and download](screenshots/download-search.png) Ticker search | ![Downloaded](screenshots/download-result.png) Downloaded, aligned, base-currency result |
| ![Screenshot import](screenshots/import-review.png) Screenshot import: review before use | ![Appearance](screenshots/appearance.png) Appearance controls |
| ![Obsidian gold](screenshots/theme-obsidian-gold.png) Preset theme | ![Graphite large](screenshots/theme-graphite-large.png) Graphite, large text |
| ![PDF](screenshots/report-pdf.png) PDF report, page 1 | ![Excel](screenshots/report-excel.png) Excel workbook, summary sheet |
| ![Colour-blind PDF](screenshots/report-pdf-colour-blind.png) Colour-blind-safe style, Monte Carlo page | |

Example exports (bundled US sample, every section): [examples/sample_report.pdf](examples/sample_report.pdf),
[examples/sample_report.xlsx](examples/sample_report.xlsx) and the colour-blind-safe style,
[examples/sample_report_colour_blind.pdf](examples/sample_report_colour_blind.pdf).

## Problem

Retail investors, students and junior analysts often hold several assets and can see price
charts but not risk-adjusted performance: how much of the portfolio's risk comes from one
position, how deep and how long the worst drawdown was, or what a bad day is likely to cost.
Spreadsheets get these wrong in quiet ways (the wrong Sortino denominator, volatility annualised
by the wrong factor, silently filled gaps in the data). This project implements the standard
measures carefully, tests each against a hand-worked example, and states its assumptions.

## Features

Implemented:

- Total return, annualised return, wealth index
- Annualised volatility, Sharpe ratio, Sortino ratio
- Drawdown series, maximum drawdown with peak, trough and recovery dates, longest underwater
  duration, current drawdown; average drawdown (pain index), Ulcer index and conditional
  drawdown at risk, with Calmar, pain and Martin ratios (Geboers et al. 2022)
- Historical, parametric (normal) and extreme-value (generalized Pareto tail) VaR and CVaR at
  configurable confidence levels (Bozovic 2020)
- Correlation and covariance, Herfindahl-Hirschman concentration, effective number of
  positions, contribution to risk
- Beta, annualised alpha, tracking error, information ratio against a benchmark
- CSV loading with line-specific errors, and validation of dates, prices, missing data, sample
  length, suspicious price jumps, weights, column alignment and annualisation frequency
- Built-in sample of real data: daily US industry and market returns, 2000 to 2026, from the
  Kenneth R. French Data Library
- Streamlit interface: sample or uploaded CSV data, editable weights, benchmark selection,
  tabs for performance, risk, correlation, benchmark, tearsheet, comparison, Monte Carlo and
  alpha decay, and an assumptions summary
- Optional price download by ticker (Yahoo Finance via `yfinance`, replaceable provider), with
  search, common-day or weekly alignment and optional conversion to a base currency using daily
  exchange rates from the same source. Downloads run in parallel and results are cached in memory
  for 15 minutes. Offline-tested only.
- Default list: 25 stocks (US, a few global US listings, and five Saudi names) and 12 index
  funds, chosen from a picker in the sidebar. The list holds symbols only, no prices, and the
  symbols have not been checked against the live service from the build environment.
- PDF report and Excel workbook (summary, performance, risk, stress tests, correlation,
  benchmark, tearsheet, comparison, Monte Carlo, alpha decay, assumptions; vector PDF charts,
  native Excel charts), built only when you click the download button. Page 1 opens with a short
  plain-language summary, the benchmark beside each headline figure and the holdings. Each report
  can carry your own title and a "Prepared for" line, and states the data source, assumptions and
  a not-advice notice.
- Theme customiser: four presets, a custom accent colour (automatically lightened if its contrast
  against the background is too low), three text sizes, colour-blind-safe chart lines and a line
  width, kept in the page address so a bookmark restores it. Exports use a print-safe accent.
- Optional import of positions from a screenshot, using your own Anthropic, OpenAI or DeepSeek
  API key. The result is shown for review and editing before it becomes weights.

- **Classic tearsheet:** 20 statistics side by side for the portfolio, benchmark and up to four
  holdings, plus benchmark-relative statistics, a monthly return grid, calendar-year returns,
  rolling volatility, Sharpe and beta, and the five deepest drawdown episodes.
- **Rebalancing choice:** every period (constant weights), monthly, quarterly, annually or never
  (buy-and-hold), with an optional trading cost on each reset and the annual turnover it implies.
  Every figure, comparison and report follows the choice.
- **Portfolio comparison:** save weight sets under a name (kept in the session, or as JSON) and
  compare up to five on identical dates: statistics, holdings, concentration, return correlation.
  One click adds suggested weights to compare against: minimum risk (with an optional largest
  weight) and equal risk (risk parity), both from a Ledoit-Wolf shrunk covariance (Kolm et al.
  2014).
- **Stress tests:** what a fall of one holding, or of the market (through each holding's beta),
  would cost, in percent and in money, plus the worst days, weeks and months in the data.
- **Monte Carlo projection:** Gaussian, Student-t, historical-bootstrap and block-bootstrap
  models, rebalancing and transaction costs, a seeded fan chart, percentile tables, loss, drawdown
  and target probabilities, horizon VaR and expected shortfall, and bull, base, bear and severe
  scenarios. Model output, not a forecast.
- **Alpha decay:** ten statistics over rolling windows, each rated Excellent, Good, Warning or
  Critical by how the latest window compares with the earlier ones. A rough flag, not a test.
- **Reports with selectable sections:** the PDF and Excel files contain the sections you tick,
  under a file name you choose. Monte Carlo and the comparison are included only if you have run
  them. Nothing is simulated at export time.
- **Report style customiser:** presets (including a colour-blind-safe palette and a black and
  white print style), accent, line colours, width and dash pattern, per-series overrides, paper
  tone and font, saved and loaded as JSON. The app's chart lines can also be colour-blind safe.

Not implemented yet: time-weighted and money-weighted returns, factor regression, regimes.

## Example

Results for the bundled sample: five US industry portfolios (30% technology, 20% consumer, 20%
health, 15% manufacturing, 15% other), 6,748 daily returns from 3 January 2000 to 30 October
2026, constant weights, against the whole US market.

| Statistic | Value |
|---|---|
| Total return | 977.75% |
| Annualised return | 9.28% |
| Annualised volatility | 18.65% |
| Sharpe ratio (risk-free 0%) | 0.57 |
| Maximum drawdown | -50.15% (peak 2007-10-09, trough 2009-03-09, recovered 2011-02-04) |
| 95% one-day VaR: historical, normal, EVT | 1.79%, 1.89%, 1.80% |
| 99% one-day VaR: historical, normal, EVT | 3.28%, 2.69%, 3.33% |
| Beta to the US market | 0.95 |

The 99% row shows why the tail model matters: real daily losses have heavier tails than the
normal distribution allows.

## Technology

Python 3.12+, NumPy, pandas. Interface: Streamlit and Altair. Exports: reportlab (PDF) and
openpyxl (Excel). Optional price data: yfinance. Development: pytest, Hypothesis,
ruff, mypy (strict). No database. Files in, results out.

## Architecture

The core is a plain library with no UI, network or environment dependencies. Metrics are pure
functions; loaders and validators turn untrusted files into clean pandas objects; `analyse()`
runs the pipeline and returns one immutable result with warnings. The Streamlit interface
(`portfolio_risk.ui`) only collects inputs and displays that result; the core never imports it.
Details are in
[docs/architecture.md](docs/architecture.md).

## Installation

```bash
git clone https://github.com/exfps/portfolio-risk-lab.git
cd portfolio-risk-lab
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e .          # library only
python -m pip install -e ".[app]"   # library and interface
python -m pip install -e ".[app,data]" # plus price download (yfinance)
```

For development, install `".[dev]"` instead. The interface needs Streamlit 1.58 or newer
(older releases fail with current Altair or lack the test helpers).

## Configuration

`AnalysisConfig` holds every parameter that changes a result:

| Parameter | Default | Meaning |
|---|---|---|
| `periods_per_year` | 252 | Annualisation factor (365 daily incl. weekends, 52 weekly, 12 monthly) |
| `risk_free_annual` | 0.0 | Effective annual risk-free rate |
| `mar_annual` | 0.0 | Minimum acceptable annual return for Sortino |
| `confidence_levels` | (0.95, 0.99) | VaR and CVaR levels |
| `min_observations` | 60 | Fewest returns accepted |
| `rebalancing` | "every period" | How often weights are reset: every period, monthly, quarterly, annually, never |

Three environment variables are read, all optional and all documented in `.env.example`:
`PORTFOLIO_RISK_DISABLE_DOWNLOAD=1` hides the price download, `PORTFOLIO_RISK_DISABLE_IMPORT=1`
hides the screenshot import (both useful for a hosted demo), and `PORTFOLIO_RISK_VISION_BASE_URL`
points the screenshot import at a local test server. No API key is ever read from the
environment or a file: the screenshot-import key is typed into the page and kept in
memory for the session. The interface exposes the same settings as `AnalysisConfig` in its sidebar. Its colours
are set in `.streamlit/config.toml` and `src/portfolio_risk/ui/theme.py`.

## Usage

Input files are a wide price table and a weights file:

```csv
date,US_TECH,US_HEALTH,US_MARKET
2000-01-03,101.6300,99.4200,99.3100
```

```csv
ticker,weight
US_TECH,0.30
US_HEALTH,0.70
```

To use the interface instead, run `portfolio-risk-lab`; see [Quick start](#quick-start) and
[docs/user-guide.md](docs/user-guide.md#the-interface). From Python:

```python
from portfolio_risk import AnalysisConfig, analyse, load_prices, load_weights

prices = load_prices("src/portfolio_risk/data/sample_prices.csv")  # or your own file
weights = load_weights("examples/sample_weights.csv")
config = AnalysisConfig(rebalancing="monthly", cost_bps=10)
result = analyse(prices, weights, config, benchmark="US_MARKET")

print(result.performance.sharpe_ratio)
print(result.performance.drawdown.max_drawdown)
print(result.risk_contribution)
for note in result.warnings:
    print("warning:", note)
```

The full file format, result fields and error messages are in
[docs/user-guide.md](docs/user-guide.md).

## Project structure

```
src/portfolio_risk/   library (see docs/architecture.md)
  data/               optional price providers, alignment, FX, cache
  simulation/         Monte Carlo models, engine and statistics (NumPy only)
  report/             PDF and Excel exporters, report styles, selectable sections
  vision/             optional screenshot import (bring your own key)
  ui/                 Streamlit interface, tab views, charts, theme and report-style panels
tests/                unit, property-based, malformed-input, report and interface tests
examples/             sample weights, holdings image and example reports
scripts/              sample data, example reports, screenshot capture, browser check
screenshots/          interface screenshots
streamlit_app.py      entry point for Streamlit Community Cloud
docs/                 methodology, architecture, user guide, roadmap, verification checklist
```

## Testing

```bash
python -m pytest --cov
ruff check . && ruff format --check . && mypy
```

The suite has 570 tests. Each metric is checked against a value worked by hand (the working is
in the test and in [docs/methodology.md](docs/methodology.md)), against properties that must
always hold (contributions sum to 1, CVaR is at least VaR, drawdown is within [-1, 0]), and
against malformed input. Reports are checked by reading the generated PDF and workbook back.
Line coverage is 96% (measured with `pytest --cov`). The coverage figure excludes `ui/app.py`,
because Streamlit's test harness runs the script in a way coverage cannot trace; the
interface tests exercise it. `scripts/browser_check.py` is an optional end-to-end check that
drives the running app in Chromium; it needs `pip install playwright` and
`python -m playwright install chromium`. It was last run on Linux with Python 3.13 before the
0.2 views were added; `scripts/capture_screenshots.py` drives the newer views in a real browser.
Windows has not been tested on real hardware; CI runs the tests on Windows and Linux with
Python 3.12, 3.13, 3.14 and 3.15.

## Roadmap

Detailed status is in [docs/roadmap.md](docs/roadmap.md).

1. **0.2.0:** verify price download and Gulf coverage against the live provider
   ([checklist](docs/verification.md)), deploy on Streamlit Community Cloud, confirm on Windows.
2. **GCC support:** Gulf trading calendars, local benchmark shortcuts, Shariah-screen flag,
   Arabic and right-to-left layout.
3. **Done:** price download, base-currency conversion, PDF and Excel export with selectable
   sections and styles, theme customiser, Monte Carlo, alpha decay, tearsheet, comparison,
   rebalancing choice, suggested weights, stress tests.
4. **Next:** harden the screenshot import (real provider tests, downscale images, strip metadata).
5. **Then:** transactions input, time-weighted and money-weighted returns (XIRR).
6. **Later:** regimes, factor regression.

## Known limitations

- Long-only weights, reset by a rebalancing rule at no cost. No shorts or leverage.
- Currency conversion exists only for downloaded prices (provider exchange rates, last rate on or
  before each date); uploaded CSVs are never converted. Prices assumed adjusted; no fees, taxes or dividends are modelled.
- VaR and the annualised ratios rely on assumptions (a representative sample, serially
  uncorrelated returns, normality for the parametric variants) that real returns violate.
- Tail estimates from fewer than about 250 observations are unreliable.
- Monte Carlo output describes a fitted model, not the future. A calm estimation window gives
  calm futures, the historical average return is a noisy input, and a bootstrap cannot create an
  event absent from the history.
- Alpha-decay ratings compare the latest window with overlapping earlier windows, so the
  z-score is a rough flag and the thresholds are conventions.
- Reports are checked in LibreOffice and by reading the files back, not in Microsoft Excel.
- The library checks for corrupt input, not for incorrect input.

The full list is in [docs/methodology.md](docs/methodology.md#15-limitations). These are
analytical tools, not investment advice or a guarantee of future performance.

## Data sources and attribution

The interface bundles one font, Inter, under the SIL Open Font License 1.1
(`src/portfolio_risk/ui/fonts/`, licence text alongside). It is embedded in the page, so the
interface requests nothing from a font service.

The built-in sample (`src/portfolio_risk/data/sample_prices.csv`) is built from the
[Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html):
daily value-weighted returns of the five industry portfolios and of the US market (Mkt-RF plus
RF), with dividends, turned into index levels. The library's files carry "Copyright Eugene F.
Fama and Kenneth R. French" and are built from CRSP data; they are free to download and widely
used in research and teaching, credited here. `scripts/fetch_sample_data.py` rebuilds the file.

The optional *Search and download* feature fetches prices from Yahoo Finance at the user's
request through the unofficial `yfinance` library. Yahoo's terms limit that data to personal use;
nothing downloaded is stored in or redistributed by this repository. It has been tested against a
fake client only, so live behaviour and Gulf exchange coverage are unverified. Use a licensed
provider (the interface in `portfolio_risk.data.base`) for any commercial use.

## Security considerations

The core library performs no network access and writes no files. The interface runs on your own
machine and keeps uploads in memory only; Streamlit usage statistics are switched off in
`.streamlit/config.toml`. Two optional features make requests, and only when you use them:
screenshot import sends the image to the provider you choose, with your API key, and price
download sends ticker symbols and dates to Yahoo Finance. Portfolio files can be sensitive: do not
commit real holdings. See [SECURITY.md](SECURITY.md) for exactly what that feature does and does
not protect.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Formula changes need a hand-calculated test and a
methodology update.

## Licence

MIT. See [LICENSE](LICENSE).
