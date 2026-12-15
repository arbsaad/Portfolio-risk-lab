"""Rebuild the bundled sample prices from the Kenneth R. French Data Library.

Writes src/portfolio_risk/data/sample_prices.csv: daily value-weighted returns of the five
US industry portfolios and of the whole US market (Mkt-RF + RF), turned into index levels
that start at 100 on the first day. Returns include dividends. Source and credit:
https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
(Copyright Eugene F. Fama and Kenneth R. French).

    python scripts/fetch_sample_data.py              # download and rebuild
    python scripts/fetch_sample_data.py --from DIR   # use zip files already downloaded
"""

from __future__ import annotations

import argparse
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
INDUSTRIES = "5_Industry_Portfolios_daily_CSV.zip"
FACTORS = "F-F_Research_Data_Factors_daily_CSV.zip"
START = "2000-01-01"
NAMES = {
    "Cnsmr": "US_CONSUMER",
    "Manuf": "US_MANUFACTURING",
    "HiTec": "US_TECH",
    "Hlth": "US_HEALTH",
    "Other": "US_OTHER",
}
OUT = Path(__file__).resolve().parents[1] / "src" / "portfolio_risk" / "data" / "sample_prices.csv"


def _text(name: str, folder: Path | None) -> str:
    if folder is not None:
        raw = (folder / name).read_bytes()
    else:
        with urllib.request.urlopen(BASE + name, timeout=60) as response:
            raw = response.read()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return archive.read(archive.namelist()[0]).decode("latin-1")


def _first_table(text: str) -> pd.DataFrame:
    """The first block of dated rows: a header line starting with a comma, then YYYYMMDD rows."""
    lines = text.splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith(","))
    rows = [lines[head]]
    for line in lines[head + 1 :]:
        if not line[:8].isdigit():
            break
        rows.append(line)
    frame = pd.read_csv(io.StringIO("date" + "\n".join(rows)), skipinitialspace=True)
    frame["date"] = pd.to_datetime(frame["date"].astype(str), format="%Y%m%d")
    frame = frame.set_index("date")
    if (frame <= -99.99).any().any():
        raise ValueError("The source marks some returns as missing (-99.99).")
    return frame / 100.0


def build(folder: Path | None = None) -> pd.DataFrame:
    industries = _first_table(_text(INDUSTRIES, folder)).rename(columns=NAMES)
    factors = _first_table(_text(FACTORS, folder))
    returns = industries[list(NAMES.values())].join(
        (factors["Mkt-RF"] + factors["RF"]).rename("US_MARKET"), how="inner"
    )
    returns = returns.loc[START:]
    levels = 100.0 * (1.0 + returns).cumprod()
    first = levels.index[0] - pd.offsets.BDay(1)
    levels.loc[first] = 100.0  # the day before the first return, so every return is kept
    return levels.sort_index().round(4)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="folder", type=Path, help="folder with the two zip files")
    levels = build(parser.parse_args().folder)
    levels.to_csv(OUT, float_format="%.4f", lineterminator="\n", index_label="date")
    first, last = levels.index[0], levels.index[-1]
    print(f"wrote {OUT} ({len(levels)} rows, {first:%Y-%m-%d} to {last:%Y-%m-%d})")


if __name__ == "__main__":
    main()
