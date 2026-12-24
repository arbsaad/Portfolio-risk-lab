# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.1.0] - 2026-12-24

A calmer interface that puts the benchmark next to your results. The calculations are unchanged.

### Added

- The benchmark's figure under each headline figure, and the benchmark as a grey line on the
  growth chart.
- The plain-language summary from the PDF report, in the Performance tab.

### Changed

- A quieter look: neutral greys, one typeface, no glows or gradients behind the page, sentence-case
  labels and right-aligned figures in tables. Colour is kept for charts, ratings and the selection.
- *Weights* and *Export report* are buttons beside the title, so the results start higher up.
- Settings that rarely change moved into *Advanced settings* in the sidebar.
- The risk contribution chart uses horizontal bars, largest first.

## [1.0.0] - 2026-12-15

The first release. On a Mac, download `Portfolio-Risk-Lab-1.0.0-mac.zip` from the
release page, unzip it and double-click `Portfolio Risk Lab.command`.

### Added

- A double-click launcher for macOS (`packaging/mac/`) that installs the app into its own folder
  on first run and opens it in the browser, and `scripts/build_release.sh`, which builds the
  wheel and the Mac zip.
- Drawdown measures from Geboers, Depaire and Annaert (2022): pain index (average drawdown),
  Ulcer index and conditional drawdown at 95%, with Calmar, pain and Martin ratios, in the
  drawdown table of the app and both reports.
- EVT VaR and CVaR (Bozovic 2020): a generalized Pareto fit to the worst 10% of losses by
  maximum likelihood, shown next to the historical and normal figures.
- Trading cost on rebalancing (`AnalysisConfig.cost_bps`) charged on turnover, and the annual
  turnover in captions, the Assumptions tab and the reports (Kolm, Tutuncu and Fabozzi 2014).
- Suggested weights use a Ledoit-Wolf shrunk covariance, and minimum risk accepts a largest
  weight per holding.
- `scripts/fetch_sample_data.py` rebuilds the built-in sample from the Kenneth R. French Data
  Library.

- Rebalancing choice (`AnalysisConfig.rebalancing`): every period (the default, constant
  weights), monthly, quarterly, annually or never (buy-and-hold). Holdings drift between resets.
  A Settings control; captions, the Assumptions tab, the comparison and both reports state it.
- Suggested weights (`portfolio_risk.suggest`): long-only minimum-variance and equal-risk (risk
  parity) weights in NumPy. *Compare with suggested weights* adds both to the Compare tab.
- Stress tests (`portfolio_risk.stress`) and a Stress tab: the cost of a fall in one holding or,
  with a benchmark, in the market through each holding's beta, in percent and in money; the
  worst single periods, calendar weeks and months.
- Reports read in plain words: page 1 of the PDF and the Excel Summary sheet open with a short
  summary written from the figures (return, benchmark and beta, deepest fall and recovery, the
  holding with the most risk, a VaR sentence), the benchmark's value under each headline figure,
  and a holdings table with weight, annual return and share of risk.
- A Stress tests report section (PDF pages and an Excel sheet) using the fall and portfolio value
  set in the Stress tab.
- A report title and an optional "Prepared for" line, set under *Export report*.
- Default list of 25 stocks and 12 index funds (symbols only).
- Monte Carlo projection (`portfolio_risk.simulation`): Gaussian, Student-t, historical-bootstrap
  and block-bootstrap models, rebalancing, transaction costs, seeded runs, per-path and
  across-path statistics, scenarios; a Monte Carlo tab.
- Alpha decay (`portfolio_risk.decay`): ten rolling-window statistics, oriented z-scores and
  ratings; an Alpha Decay tab.
- Classic tearsheet (`portfolio_risk.tearsheet`): 20 statistics plus benchmark-relative rows,
  monthly and calendar-year tables, rolling statistics, deepest drawdown episodes; a Tearsheet tab.
- Portfolio comparison (`portfolio_risk.comparison`): up to five constant-weight portfolios on
  common dates, concentration, return correlation, validated JSON for saved weight sets; a
  Compare tab.
- Reports with selectable sections (`ReportInputs`, `resolve`, `unavailable`); the PDF and the
  workbook include the tearsheet, comparison, Monte Carlo and alpha decay.
- A chosen file name for exports (`report.filename.safe_stem`): forbidden characters removed,
  reserved Windows names suffixed, a typed extension dropped, length capped.
- Report style customiser (`report.style`, `report.look`): presets (Classic, Colour-blind safe,
  Black and white print, Editorial), accent, line colours, width, dash mode, per-series
  overrides, paper tone and font, JSON save and load, `?pdf=` preset in the address. Excel charts
  take the same colours, widths and dashes.
- Colour-blind-safe chart lines and a line width in Appearance (`?lines=`, `?lw=`).
- `docs/verification.md`: what is checked, what is not, and a live-data checklist.

### Fixed

- The browser check and the screenshot script waited a fixed time after each click, which was
  too short for 27 years of daily data. They now wait for the result itself, and the README
  screenshots are re-captured from the real sample.
- Charts failed on more than 5,000 rows (Altair's default limit), so about 20 years of daily
  data could not be shown.
- Excel export: asset names beginning with `=` were written as live formulas; they are now
  stored as text (spreadsheet formula injection).
- A return series that is constant up to rounding no longer gives an astronomically large
  Sharpe ratio; it is treated as constant (undefined).
- The screenshot-import client no longer follows HTTP redirects, so the API key header cannot be
  resent to another address.
- `assert` statements used for type narrowing replaced by explicit errors.
- `docs/audit.md`: findings of the self-review.
- Ticker box: a ticker typed (or removed) by hand was undone when another ticker was then added
  from search or the default list.
- Downloads now include the chosen end date. yfinance treats the end date as exclusive, so the
  last day, and today by default, was missing.
- *Search and download* is hidden when the `yfinance` package is not installed, instead of
  failing on the first click.
- The launcher's install hint no longer names the PyPI package `portfolio-risk-lab`, which is an
  unrelated project; it gives the source-checkout command.
- The screenshot-import client closes HTTP error responses after reading them (three tests
  failed on Python 3.15 because of the unclosed response).
- Type errors under current mypy and pandas-stubs, which stopped CI before the tests ran.
- The six headline figures wrap onto a second row in a narrow window instead of overlapping.

### Changed

- The built-in sample is real data: daily US industry and market returns, 2000 to 2026, from
  the Kenneth R. French Data Library, replacing the simulated series (`sample_prices()` replaces
  `generate_sample_prices()`; the US market is the benchmark). The download source starts with
  a ready mix of real funds (SPY, VEA, VWO, IEF, LQD, GLD).
- PDF pages carry only the page number at the foot; the version and not-advice line are gone
  from the margin. A report without the Assumptions section ends with the disclaimer instead.

- Quieter interface: headline figures without boxes, hairline-framed charts and tables.
- Table builders moved out of the Streamlit views into `ui/*_tables.py`, so reports can share them.
- The workbook's default contents now include an alpha-decay sheet.
- CI tests Python 3.12 to 3.15 on Linux and Windows, with actions that run on Node 24.
- Dependabot opens weekly dependency update pull requests for pip and GitHub Actions.
- The Assumptions tab describes currency handling for downloaded prices and links to the
  methodology online.
- The README Quick start installs the `data` extra, so price download works out of the box.

### Added before the first release

- Core analytics library: simple, total and annualised returns; constant-weight portfolio
  returns; volatility, Sharpe and Sortino ratios; drawdown series with maximum drawdown, peak,
  trough, recovery and longest underwater duration; historical and parametric VaR and CVaR;
  correlation, covariance, HHI, effective number of positions and contribution to risk; beta,
  alpha, tracking error and information ratio against a benchmark.
- `analyse()` entry point returning a single `AnalysisResult` with warnings.
- CSV loaders for prices and weights, with line-specific error messages.
- Validation of dates, prices, missing data, observation counts, large single-period moves,
  weights, column alignment and annualisation frequency.
- Seeded synthetic sample data, clearly labelled, and the script that generates it.
- Test suite with hand-calculated fixtures, property-based tests and malformed-input tests.
- Methodology, architecture and user documentation.
- CI workflow running ruff, mypy (strict) and pytest with a coverage floor.
- Streamlit interface (`portfolio-risk-lab` command, `python -m portfolio_risk`, and
  `streamlit_app.py` for hosted use): sample or CSV input, weights editor, benchmark selection,
  performance, risk, correlation and benchmark tabs, assumptions summary, specific error messages.
- Default instrument list (`data/universe.json`, 25 stocks and 12 index funds; symbols only) with
  a validated loader and a sidebar picker.
- PDF report and Excel workbook export (`portfolio_risk.report`, reportlab and openpyxl), built
  on click, with data source, assumptions and disclaimer; example files in `examples/`.
- Theme customiser: presets, custom accent with automatic contrast correction, text sizes,
  persisted in the page address; print-safe accent for exports.
- In-memory TTL cache and parallel downloads for the price provider; cached analysis, lazy tabs
  and lightweight HTML tables in the interface.
- `scripts/capture_screenshots.py`, `scripts/demo_app.py` (synthetic provider) and
  `scripts/generate_example_reports.py`; CI now also runs on Windows.
- Optional price download (`portfolio_risk.data`, `pip install -e ".[data]"`): ticker search and
  adjusted-price download through a replaceable provider interface with a Yahoo Finance adapter,
  alignment of markets that trade on different days (common days or weekly), warnings for
  mixed or unreported currencies, and optional conversion to a base currency (refuses unknown
  or minor-unit quote currencies rather than guessing). Tested with a fake client only; not yet run against the live
  service, and Gulf exchange coverage is unverified. New "Search and download" source in the
  interface; `PORTFOLIO_RISK_DISABLE_DOWNLOAD=1` removes it.
- Interface: single bundled Inter font for readability, lazy-rendered tabs and cached analysis
  for smoother interaction, screenshot panel isolated as a fragment.
- Optional screenshot import (`portfolio_risk.vision`): reads positions from an image with the
  user's own Anthropic, OpenAI or DeepSeek key, validates the answer against a strict schema,
  and requires review in the interface before use. The clients are tested against a local fake
  server only.
- Screenshot import verifies TLS certificates with the `certifi` bundle, fixing
  CERTIFICATE_VERIFY_FAILED on macOS Python installs without root certificates.
- A test that fails if anything shaped like an API key is committed.
- Interface styling: bundled Inter font (offline, OFL), card-style metrics,
  gradient chart fills, subtle entrance and hover animations that respect reduced-motion settings.
- Interface tests using Streamlit's test harness, and `scripts/browser_check.py`, an optional
  real-browser check.

### Not yet implemented

- Time-weighted and money-weighted returns, factor regression and regimes.
- Screenshot import does not yet downscale images or strip metadata, and has not been run against the real provider APIs.
