"""A short plain-language summary of an analysis, for readers who are not analysts. No Streamlit.

Every sentence is built from figures already in the result; nothing is judged good or bad.
"""

from __future__ import annotations

from portfolio_risk.analysis import AnalysisResult
from portfolio_risk.returns import annualised_return
from portfolio_risk.ui.formatting import day, percent, ratio

_PERIOD_NAMES = {252: "day", 365: "day", 52: "week", 12: "month", 4: "quarter", 1: "year"}


def summary_sentences(result: AnalysisResult) -> list[str]:
    p = result.performance
    ppy = result.config.periods_per_year
    years = result.observations / ppy
    out = [
        f"Over {years:.1f} years ({day(result.start)} to {day(result.end)}) the portfolio "
        f"returned {percent(p.cagr)} a year, {percent(p.total_return)} in total, with annual "
        f"volatility of {percent(p.annualised_volatility)}."
    ]
    if result.benchmark_returns is not None and result.benchmark is not None:
        bench = annualised_return(result.benchmark_returns, ppy)
        out.append(
            f"The benchmark returned {percent(bench)} a year over the same dates. The "
            f"portfolio's beta to it was {ratio(result.benchmark.beta)}, so a 10% market move "
            f"has gone with a move of about {percent(abs(result.benchmark.beta) * 0.1, 1)}."
        )
    d = p.drawdown
    if d.trough is not None:
        back = (
            f"it was back at its previous high on {day(d.recovery)}"
            if d.recovery is not None
            else "it had not regained its previous high by the end of the data"
        )
        out.append(
            f"Its deepest fall was {percent(-d.max_drawdown)}, from {day(d.peak)} to "
            f"{day(d.trough)}; {back}."
        )
    held = result.weights[result.weights > 0]
    if len(held) > 1:
        i = int(result.risk_contribution.to_numpy().argmax())
        out.append(
            f"{result.risk_contribution.index[i]} carries "
            f"{percent(float(result.risk_contribution.iloc[i]), 0)} of the portfolio's risk "
            f"with {percent(float(result.weights.iloc[i]), 0)} of its weight."
        )
    estimate = next((v for v in result.var if v.confidence == 0.95), result.var[0])
    period = _PERIOD_NAMES.get(ppy, "period")
    out.append(
        f"In about one {period} in {round(1 / (1 - estimate.confidence))} the loss was "
        f"{percent(estimate.historical_var)} or more (historical VaR at "
        f"{estimate.confidence:.0%})."
    )
    return out
