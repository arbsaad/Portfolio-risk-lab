"""PDF and Excel exports: contents are checked against the numbers in the AnalysisResult."""

from __future__ import annotations

import datetime as dt
import io
import math

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from portfolio_risk import AnalysisConfig, AnalysisResult, analyse
from portfolio_risk.report import ReportMeta, excel_common
from portfolio_risk.report.excel import build_workbook
from portfolio_risk.report.inputs import ReportInputs
from portfolio_risk.report.pdf import build_pdf
from portfolio_risk.sample_data import BENCHMARK, sample_prices, sample_weights
from portfolio_risk.ui import formatting

META = ReportMeta(
    source_note="US industry sample data",
    risk_free_source="3-month SAIBOR",
    generated=dt.datetime(2026, 11, 8, 12, 0, tzinfo=dt.UTC),
)


@pytest.fixture(scope="module")
def result() -> AnalysisResult:
    return analyse(sample_prices(), sample_weights(), AnalysisConfig(), BENCHMARK)


@pytest.fixture(scope="module")
def no_benchmark() -> AnalysisResult:
    prices = sample_prices().drop(columns=[BENCHMARK])
    return analyse(prices, sample_weights(), AnalysisConfig())


def pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)


def test_pdf_is_a_valid_multi_page_document(result: AnalysisResult) -> None:
    data = build_pdf(result, META)
    assert data.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(data))
    assert len(reader.pages) >= 2
    assert reader.metadata is not None
    assert reader.metadata.title == META.title


def test_pdf_shows_the_headline_numbers_and_context(result: AnalysisResult) -> None:
    text = pdf_text(build_pdf(result, META))
    for label, value in formatting.headline_metrics(result):
        assert label in text
        assert value in text
    assert "US industry sample data" in text
    assert "3-month SAIBOR" in text
    assert "not investment advice" in text
    assert "Portfolio versus benchmark" in text
    for name in result.weights.index:
        assert str(name) in text


def test_pdf_omits_benchmark_section_without_a_benchmark(no_benchmark: AnalysisResult) -> None:
    assert "Portfolio versus benchmark" not in pdf_text(build_pdf(no_benchmark, META))


def test_pdf_escapes_markup_in_free_text(result: AnalysisResult) -> None:
    meta = ReportMeta(source_note="<b>bold</b> & <script>", title="A & B <i>")
    text = pdf_text(build_pdf(result, meta))
    assert "<b>bold</b> & <script>" in text
    assert "A & B <i>" in text


def test_workbook_sheets_and_values_match_the_result(result: AnalysisResult) -> None:
    book = load_workbook(io.BytesIO(build_workbook(result, META)))
    assert book.sheetnames == [
        "Summary", "Performance", "Risk", "Stress", "Correlation", "Benchmark", "Alpha decay",
        "Inputs", "Series",
    ]  # fmt: skip
    summary = {row[0].value: row[1].value for row in book["Summary"].iter_rows() if row[0].value}
    assert summary["Total return"] == pytest.approx(result.performance.total_return)
    assert summary["Sharpe ratio"] == pytest.approx(result.performance.sharpe_ratio)
    assert summary["Maximum drawdown"] == pytest.approx(result.performance.drawdown.max_drawdown)
    assert summary["Data source"] == "US industry sample data"
    assert book["Summary"]["B8"].number_format == "0.00%" or any(
        cell.number_format == "0.00%" for row in book["Summary"].iter_rows() for cell in row
    )


def test_workbook_series_has_one_row_per_date_and_real_numbers(result: AnalysisResult) -> None:
    sheet = load_workbook(io.BytesIO(build_workbook(result, META)))["Series"]
    assert sheet.max_row == len(result.wealth) + 1
    assert sheet["C2"].value == pytest.approx(1.0)
    assert sheet["C3"].value == pytest.approx(float(result.wealth.iloc[1]))
    assert all(isinstance(sheet.cell(row=r, column=3).value, int | float) for r in (2, 50, 300))


def test_workbook_risk_sheet_matches_var_and_assets(result: AnalysisResult) -> None:
    sheet = load_workbook(io.BytesIO(build_workbook(result, META)))["Risk"]
    first = result.var[0]
    assert sheet["A4"].value == pytest.approx(first.confidence)
    assert sheet["B4"].value == pytest.approx(first.historical_var)
    names = [sheet.cell(row=r, column=1).value for r in range(1, sheet.max_row + 1)]
    for asset in result.asset_table.index:
        assert str(asset) in names


def test_workbook_correlation_is_symmetric_with_unit_diagonal(result: AnalysisResult) -> None:
    sheet = load_workbook(io.BytesIO(build_workbook(result, META)))["Correlation"]
    n = result.correlation.shape[0]
    for i in range(n):
        assert sheet.cell(row=4 + i, column=2 + i).value == pytest.approx(1.0)
        for j in range(n):
            assert sheet.cell(row=4 + i, column=2 + j).value == pytest.approx(
                sheet.cell(row=4 + j, column=2 + i).value
            )


def test_workbook_without_benchmark_has_no_benchmark_sheet(no_benchmark: AnalysisResult) -> None:
    assert "Benchmark" not in load_workbook(io.BytesIO(build_workbook(no_benchmark))).sheetnames


def test_workbook_leaves_non_finite_values_empty(result: AnalysisResult) -> None:
    assert excel_common.number(math.nan) is None
    assert excel_common.number(math.inf) is None
    assert excel_common.number(1.5) == 1.5


def test_report_meta_rejects_bad_accent() -> None:
    with pytest.raises(ValueError, match="#RRGGBB"):
        ReportMeta(accent="teal")
    with pytest.raises(ValueError, match="#RRGGBB"):
        ReportMeta(accent="#12345")


def test_asset_names_that_look_like_formulas_are_stored_as_text() -> None:
    """A CSV column named ``=HYPERLINK(...)`` must not become a live formula in the workbook."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    rng = np.random.default_rng(2)
    n = 120
    names = ['=HYPERLINK("http://example.invalid","x")', "+SUM(1,1)"]
    prices = pd.DataFrame(
        {name: 100 * np.cumprod(1 + rng.normal(5e-4, 0.01, n + 1)) for name in names},
        index=pd.bdate_range("2022-01-03", periods=n + 1),
    )
    result = analyse(prices, pd.Series({names[0]: 0.5, names[1]: 0.5}))
    book = load_workbook(io.BytesIO(build_workbook(result)))
    formulas = [
        (sheet.title, cell.coordinate)
        for sheet in book
        for row in sheet.iter_rows()
        for cell in row
        if cell.data_type == "f"
    ]
    assert formulas == []
    assert any(cell.value == names[0] for row in book["Inputs"].iter_rows() for cell in row)


def test_pdf_page_one_reads_in_plain_words(result: AnalysisResult) -> None:
    meta = ReportMeta(title="Family portfolio review", prepared_for="A. Client")
    first = PdfReader(io.BytesIO(build_pdf(result, meta))).pages[0].extract_text()
    assert "Family portfolio review" in first
    assert "Prepared for A. Client" in first
    assert "returned 9.28% a year" in first  # the plain-language summary
    assert "Benchmark 8.47%" in first  # benchmark annual return beside the headline figure
    assert "Holdings" in first
    assert "US_TECH" in first


def test_pdf_stress_section_uses_the_chosen_fall_and_value(result: AnalysisResult) -> None:
    inputs = ReportInputs(stress_shock=-0.10, stress_value=50_000.0)
    text = pdf_text(build_pdf(result, META, inputs, ["stress"]))
    assert "one holding falls by 10%" in text
    assert "the market falls by 10%" in text
    assert "-1,500" in text  # 30% in US_TECH falling 10% on 50,000
    assert "Worst calendar weeks" in text


def test_workbook_summary_and_stress_sheets_hold_numbers(result: AnalysisResult) -> None:
    inputs = ReportInputs(stress_shock=-0.20, stress_value=100_000.0)
    book = load_workbook(io.BytesIO(build_workbook(result, META, inputs)))
    summary = book["Summary"]
    rows = {r[0].value: [c.value for c in r] for r in summary.iter_rows() if r[0].value}
    assert rows["Metric"][:3] == ["Metric", "Value", "Benchmark"]
    assert rows["Annualised return"][2] == pytest.approx(0.0847, abs=5e-5)
    assert rows["US_TECH"][1] == pytest.approx(0.30)
    assert any("returned 9.28% a year" in str(cell.value) for cell in summary["A"])
    stress = {r[0].value: [c.value for c in r] for r in book["Stress"].iter_rows() if r[0].value}
    beta = result.benchmark.beta if result.benchmark else math.nan
    assert stress["Portfolio"][3] == pytest.approx(beta * -0.20)
    assert stress["Portfolio"][4] == pytest.approx(beta * -0.20 * 100_000)


def test_pdf_margins_carry_only_the_page_number(result: AnalysisResult) -> None:
    pages = PdfReader(io.BytesIO(build_pdf(result, META, None, ["summary"]))).pages
    text = "\n".join(page.extract_text() for page in pages)
    assert "0.2.0" not in text  # no version line in the footer
    assert text.count("not investment advice") == 1  # once, at the end, without the Assumptions
