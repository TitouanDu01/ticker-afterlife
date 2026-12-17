"""Forbes 500s issues (1980-1989) and the S&P Stockpak 1980 sample list -> confirming sightings.

The lists were re-read from archive.org page images (collection "statistical-reference-index"
and item "standard-poors-stockpak-and-portfolio-management-system") into
data/raw/pre1990_lists/*.csv (item, company, date, date_basis, ticker, exchange). The OCR
leaves one wrong ticker or name in roughly 10 to 30 rows, so these rows only confirm a company
already known under the same ticker (flag start_from_magazine_list): they never add a company
and never stop a walk-back.

    python scripts/build_magazine_lists.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

FOLDER = config.RAW / "pre1990_lists"
OUT = config.OUT / "magazine_list_sightings.parquet"
TICKER = re.compile(r"^[A-Z]{1,5}$")


def load(folder: Path = FOLDER) -> pd.DataFrame:
    frames = [pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(folder.glob("*.csv"))]
    if not frames:
        return pd.DataFrame(columns=["date", "ticker", "company", "exchange", "item"])
    frame = pd.concat(frames, ignore_index=True)
    frame["ticker"] = frame["ticker"].str.strip().str.upper()
    frame = frame[frame["ticker"].str.match(TICKER) & frame["company"].str.count(r"[A-Za-z]").ge(3)]
    return frame[["date", "ticker", "company", "exchange", "item"]].drop_duplicates(["date", "ticker", "company"])


def main() -> None:
    out = load()
    config.write_parquet_atomic(out.reset_index(drop=True), OUT)
    print(f"magazine lists: {len(out)} rows, {out['ticker'].nunique()} tickers, {out['date'].min()} to {out['date'].max()}")


if __name__ == "__main__":
    main()
