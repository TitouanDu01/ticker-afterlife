"""IPO and offering prospectuses on EDGAR (forms 424B1 and 424B4, 1996-2004) -> dated
(ticker, company, exchange) sightings for the symbol-list pass.

A prospectus usually says where the stock trades: "our common stock is quoted on the Nasdaq
National Market under the symbol "CNCX"". The filing day, the filer's name in the EDGAR
index, the symbol and the market named next to it make one sighting. Only the first
150,000 characters of each filing are read (the cover and the summary). Debt-only
prospectuses name no symbol and give no row.

Output: data/raw/symbol_lists_extra/prospectus_symbols_1996_2004.csv
(item, company, date, date_basis, ticker, exchange), read by backfill_symbol_lists.extra_rows.
Progress is kept per quarter in data/raw/prospectus/, so a stopped run resumes.

    python scripts/backfill_prospectus_symbols.py [first_year] [last_year]
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, http  # noqa: E402

FORMS = ("424B1", "424B4")
FOLDER = config.RAW / "prospectus"
OUT = config.RAW / "symbol_lists_extra" / "prospectus_symbols_1996_2004.csv"
READ_BYTES = 150_000
STOP = {"OF", "THE", "AND", "FOR", "ON", "IN", "A", "AN", "TO", "BY", "IS", "AS", "WILL", "US", "OR", "NO"}
SYMBOL = re.compile(r"(?:under|with)\s+the\s+(?:trading\s+|ticker\s+)?symbols?\s*(?:of\s+)?"
                    r"[\"“'`]{0,2}\s*([A-Z][A-Z.]{0,5})\b")
MARKETS = [("Nasdaq", "NASDAQ"), ("NASDAQ", "NASDAQ"), ("New York Stock Exchange", "NYSE"),
           ("NYSE", "NYSE"), ("American Stock Exchange", "NYSE American"), ("AMEX", "NYSE American")]


def headers() -> dict:
    return {"User-Agent": config.sec_user_agent(), "Accept-Encoding": "gzip, deflate"}


def index_rows(year: int, quarter: int) -> list[dict]:
    url = f"https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{quarter}/form.idx"
    rows = []
    for line in http.get(url, headers=headers()).text.splitlines():
        if not line.startswith(FORMS):
            continue
        parts = re.split(r"\s{2,}", line.strip())
        if len(parts) >= 5 and parts[0] in FORMS:
            rows.append({"form": parts[0], "company": parts[1], "cik": parts[2], "date": parts[3], "path": parts[4]})
    return rows


def plain_text(raw: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))


def symbol_and_market(text: str) -> tuple[str, str]:
    """Most frequent symbol after 'under the symbol', and the market named closest before it."""
    found = [(m.group(1).rstrip("."), m.start()) for m in SYMBOL.finditer(text)]
    found = [(s, p) for s, p in found if s not in STOP and len(s) >= 1]
    if not found:
        return "", ""
    best = Counter(s for s, _ in found).most_common(1)[0][0]
    pos = next(p for s, p in found if s == best)
    window = text[max(0, pos - 400):pos + 50]
    market = ""
    nearest = -1
    for word, name in MARKETS:
        k = window.rfind(word)
        if k > nearest:
            nearest, market = k, name
    return best, market


def quarter(year: int, q: int) -> pd.DataFrame:
    done = FOLDER / f"{year}Q{q}.csv"
    if done.exists():
        return pd.read_csv(done, dtype=str, keep_default_na=False)
    out = []
    for row in index_rows(year, q):
        try:
            resp = http.get("https://www.sec.gov/Archives/" + row["path"],
                            headers={**headers(), "Range": f"bytes=0-{READ_BYTES}"}, ok_status=(200, 206))
        except http.FetchError as exc:
            print("skip", row["path"], type(exc).__name__, flush=True)
            continue
        ticker, market = symbol_and_market(plain_text(resp.text[:READ_BYTES]))
        if ticker:
            out.append({"item": f"prospectus_{row['form']}_{Path(row['path']).stem}", "company": row["company"],
                        "date": row["date"], "date_basis": "prospectus_filing_day", "ticker": ticker,
                        "exchange": market, "cik": row["cik"]})
    frame = pd.DataFrame(out, columns=["item", "company", "date", "date_basis", "ticker", "exchange", "cik"])
    FOLDER.mkdir(parents=True, exist_ok=True)
    frame.to_csv(done, index=False)
    return frame


def main() -> None:
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1996, 2004)
    parts = []
    for year in range(first, last + 1):
        for q in range(1, 5):
            frame = quarter(year, q)
            parts.append(frame)
            print(f"{year}Q{q}: {len(frame)} symbols", flush=True)
    allrows = pd.concat(parts, ignore_index=True).drop_duplicates(["ticker", "company", "date"])
    allrows[["item", "company", "date", "date_basis", "ticker", "exchange"]].to_csv(OUT, index=False)
    print(f"prospectus symbols: {len(allrows)} rows, {allrows['ticker'].nunique()} tickers -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
