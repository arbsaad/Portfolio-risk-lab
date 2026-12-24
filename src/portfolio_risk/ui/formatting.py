"""Turns an ``AnalysisResult`` into display-ready values. Pure: no Streamlit import."""

from __future__ import annotations

import html
import math
import re
from collections.abc import Hashable, Iterable
from typing import cast

import pandas as pd

from portfolio_risk.analysis import AnalysisResult
from portfolio_risk.drawdown import CDAR_LEVEL, summarise_drawdowns
from portfolio_risk.returns import (
    REBALANCING_NOTES,
    annualised_return,
    total_return,
    wealth_index,
)
from portfolio_risk.risk import annualised_volatility, sharpe_ratio, sortino_ratio

NOT_AVAILABLE = "n/a"


REBALANCING_LABELS = {
    "every period": "Every period (constant weights)",
    "monthly": "Monthly",
    "quarterly": "Quarterly",
    "annually": "Annually",
    "never": "Never (buy-and-hold)",
}
REBALANCING_SHORT = {
    "every period": "constant weights",
    "monthly": "rebalanced monthly",
    "quarterly": "rebalanced quarterly",
    "annually": "rebalanced annually",
    "never": "buy-and-hold",
}


_NUMBER = re.compile(r"[+-]?\d|n/a$|-$")


def _is_numeric(column: pd.Series) -> bool:
    """Whether most cells read as figures or dates, so the column should align right."""
    return len(column) > 0 and sum(bool(_NUMBER.match(str(v))) for v in column) * 2 > len(column)


def html_table(frame: pd.DataFrame) -> str:
    """A small read-only table as escaped HTML.

    Streamlit's own table and dataframe elements each pull in several hundred kilobytes of
    script on first use; a plain HTML table does not, and these tables are tiny.
    """
    marks = [' class="num"' if _is_numeric(frame.iloc[:, i]) else "" for i in range(frame.shape[1])]

    def line(tag: str, values: Iterable[object]) -> str:
        cells = zip(marks, values, strict=True)
        body = "".join(f"<{tag}{mark}>{html.escape(str(v))}</{tag}>" for mark, v in cells)
        return f"<tr>{body}</tr>"

    head = line("th", frame.columns)
    rows = "".join(line("td", row) for row in frame.itertuples(index=False, name=None))
    kind = "tbl pair" if frame.shape[1] == 2 else "tbl"
    return f'<table class="{kind}"><thead>{head}</thead><tbody>{rows}</tbody></table>'


def risk_free_note(source: str) -> str:
    """Suffix for the risk-free line in the assumptions; the source is HTML-escaped."""
    source = source.strip()
    return f" (source: {html.escape(source)})" if source else " (source not recorded)"


def percent(value: float, digits: int = 2) -> str:
    """``0.0705`` -> ``'7.05%'``. NaN and infinity become ``'n/a'``."""
    return f"{value:.{digits}%}" if math.isfinite(value) else NOT_AVAILABLE


def ratio(value: float, digits: int = 2) -> str:
    """``0.7127`` -> ``'0.71'``. NaN and infinity become ``'n/a'``."""
    return f"{value:.{digits}f}" if math.isfinite(value) else NOT_AVAILABLE


def day(label: Hashable | None, *, missing: str = "-") -> str:
    """Format a date label as ``YYYY-MM-DD``; ``None`` becomes ``missing``."""
    if label is None:
        return missing
    return str(pd.Timestamp(cast("pd.Timestamp", label)).date())


def headline_metrics(result: AnalysisResult) -> list[tuple[str, str]]:
    performance = result.performance
    return [
        ("Total return", percent(performance.total_return)),
        ("Annualised return", percent(performance.cagr)),
        ("Volatility", percent(performance.annualised_volatility)),
        ("Sharpe", ratio(performance.sharpe_ratio)),
        ("Sortino", ratio(performance.sortino_ratio)),
        ("Max drawdown", percent(performance.drawdown.max_drawdown)),
    ]


def rebalancing_note(result: AnalysisResult) -> str:
    """The rebalancing rule with its trading cost and turnover, for assumptions text."""
    cfg = result.config
    text = f"weights are {REBALANCING_NOTES[cfg.rebalancing]}"
    if cfg.rebalancing == "never":
        return text + "; no trading after the start"
    cost = f"a trading cost of {cfg.cost_bps:g} bp" if cfg.cost_bps else "no trading cost"
    traded = percent(result.annual_turnover, 0)
    return f"{text}; {traded} of the portfolio is traded a year, at {cost}"


def holdings_frame(result: AnalysisResult) -> pd.DataFrame:
    """Held assets, largest weight first: weight, annual return and share of risk."""
    table = result.asset_table[result.asset_table["weight"] > 0].sort_values(
        "weight", ascending=False
    )
    return pd.DataFrame(
        {
            "Holding": [str(name) for name in table.index],
            "Weight": [percent(v, 1) for v in table["weight"]],
            "Return (ann.)": [percent(v) for v in table["annualised_return"]],
            "Share of risk": [percent(v, 1) for v in table["risk_contribution"]],
        }
    )


def benchmark_headline(result: AnalysisResult) -> list[str] | None:
    """The headline figures for the benchmark, in the order of ``headline_metrics``."""
    bench = result.benchmark_returns
    if bench is None:
        return None
    config = result.config
    ppy = config.periods_per_year
    wealth = wealth_index(bench, start=result.start)
    return [
        percent(total_return(bench)),
        percent(annualised_return(bench, ppy)),
        percent(annualised_volatility(bench, ppy)),
        ratio(sharpe_ratio(bench, config.risk_free_per_period, ppy)),
        ratio(sortino_ratio(bench, config.mar_per_period, ppy)),
        percent(summarise_drawdowns(wealth).max_drawdown),
    ]


def drawdown_table(result: AnalysisResult) -> pd.DataFrame:
    summary = result.performance.drawdown
    if summary.trough is None:
        recovery = "-"
    elif summary.recovery is None:
        recovery = "not recovered"
    else:
        recovery = day(summary.recovery)
    if summary.longest_duration_periods == 0:
        spell = "none"
    else:
        status = "ongoing" if summary.longest_ongoing else "recovered"
        spell = f"{summary.longest_duration_periods} periods ({status})"
    rows = [
        ("Maximum drawdown", percent(summary.max_drawdown)),
        ("Peak", day(summary.peak)),
        ("Trough", day(summary.trough)),
        ("Recovery", recovery),
        ("Longest underwater spell", spell),
        ("Current drawdown", percent(summary.current_drawdown)),
        ("Average drawdown (pain index)", percent(-summary.pain_index)),
        ("Ulcer index", percent(summary.ulcer_index)),
        (f"Conditional drawdown ({CDAR_LEVEL:.0%})", percent(-summary.conditional_drawdown)),
        ("Calmar ratio", ratio(result.performance.calmar_ratio)),
        ("Pain ratio", ratio(result.performance.pain_ratio)),
        ("Martin ratio", ratio(result.performance.martin_ratio)),
    ]
    return pd.DataFrame(rows, columns=pd.Index(["Measure", "Value"]))


def var_table(result: AnalysisResult) -> pd.DataFrame:
    """One row per confidence level. Losses are shown as positive percentages."""
    rows = [
        {
            "Confidence": f"{estimate.confidence:.1%}".replace(".0%", "%"),
            "Historical VaR": percent(estimate.historical_var),
            "Historical CVaR": percent(estimate.historical_cvar),
            "Parametric VaR": percent(estimate.parametric_var),
            "Parametric CVaR": percent(estimate.parametric_cvar),
            "EVT VaR": percent(estimate.evt_var),
            "EVT CVaR": percent(estimate.evt_cvar),
        }
        for estimate in result.var
    ]
    return pd.DataFrame(rows)


def asset_table(result: AnalysisResult) -> pd.DataFrame:
    table = result.asset_table
    return pd.DataFrame(
        {
            "Asset": [str(name) for name in table.index],
            "Weight": [percent(value, 1) for value in table["weight"]],
            "Return (ann.)": [percent(value) for value in table["annualised_return"]],
            "Volatility (ann.)": [percent(value) for value in table["annualised_volatility"]],
            "Max drawdown": [percent(value) for value in table["max_drawdown"]],
            "Risk share": [percent(value, 1) for value in table["risk_contribution"]],
        }
    )


def benchmark_table(result: AnalysisResult) -> pd.DataFrame | None:
    stats = result.benchmark
    if stats is None:
        return None
    rows = [
        ("Beta", ratio(stats.beta)),
        ("Alpha (annualised)", percent(stats.alpha_annualised)),
        ("Correlation", ratio(stats.correlation)),
        ("R-squared", ratio(stats.r_squared)),
        ("Active return (annualised)", percent(stats.active_return_annualised)),
        ("Tracking error", percent(stats.tracking_error)),
        ("Information ratio", ratio(stats.information_ratio)),
    ]
    return pd.DataFrame(rows, columns=pd.Index(["Measure", "Value"]))
