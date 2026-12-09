"""OpenFIGI last tickers -> low-confidence issuer claims (runs source "openfigi_last").

OpenFIGI keeps the last ticker of most delisted US securities but gives no dates.
Each (ticker, name) is linked to an SEC CIK only when its normalized name equals a
current or former SEC name held by exactly one CIK. The claim is placed in the last
year the CIK filed under that name, capped at today.

build.trim_undated_claims then drops it where the ticker already has dated evidence and
moves it right after the CIK's dated listing history when there is one. Identity periods
made only of these rows carry identity_quality_flags=undated_last_ticker, confidence
<= 0.30, and api.resolve reports them as "uncertain".

    python scripts/compile_openfigi_last.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config, matching, runs, symbols  # noqa: E402

SOURCE = "openfigi_last"
EQUITY_TYPES = {"Common Stock", "Depositary Receipt", "Preference", "REIT", "Partnership Shares", "Unit"}
LAST_YEAR_DAYS = 365


NOT_A_TICKER = r"^(?:XX|YY|ZZ)"          # Bloomberg placeholders for untraded partnerships
WHEN_ISSUED = r"W/I"                    # when-issued lines are not listed securities


def candidates() -> pd.DataFrame:
    ref = pd.read_parquet(config.OUT / "ref_openfigi_us_equity.parquet")
    ref = ref[ref["securityType2"].isin(EQUITY_TYPES) & ~ref["placeholder_ticker"]].copy()
    ref = ref[~ref["ticker"].str.match(NOT_A_TICKER) & ~ref["name"].str.contains(WHEN_ISSUED, regex=False)]
    ref["ticker"] = ref["ticker"].map(symbols.canonical)
    # Bloomberg prefixes some retired tickers with a digit (3AFAP); the bare symbol is not certain
    ref = ref[ref["ticker"].ne("") & ~ref["ticker"].str.match(r"^\d") & ref["name"].str.strip().ne("")]
    return ref.drop_duplicates(["ticker", "name"])


def name_windows(lifetimes: dict) -> dict[str, list[tuple[str, str, str]]]:
    """normalized SEC name -> [(cik, first day, last day)] the CIK filed under that name.
    A name without dated history (current name only) gets the whole filing lifetime."""
    out: dict[str, list[tuple[str, str, str]]] = {}
    history = pd.read_parquet(config.OUT / "sec_name_history.parquet").fillna("")
    seen = set()
    for cik, name, start, end in history[["cik", "name", "from", "to"]].itertuples(index=False, name=None):
        cik = str(cik)
        if cik in lifetimes and name and start and end:
            key = matching.normalize_name(name)
            out.setdefault(key, []).append((cik, start, end))
            seen.add((cik, key))
    for cik, names in build.sec_names_by_cik().items():
        if cik not in lifetimes:
            continue
        for name in names:
            key = matching.normalize_name(name)
            if (cik, key) not in seen:
                out.setdefault(key, []).append((cik, *lifetimes[cik]))
                seen.add((cik, key))
    return out


def claims(ref: pd.DataFrame, windows: dict, lifetimes: dict, today: str) -> pd.DataFrame:
    """Only exact normalized SEC names, held by one CIK. The 2026-11-13 audit found that
    fuzzy matches (token_sort_ratio >= 90) were mostly different companies (Crowd Media ->
    Crown Media), so they are no longer used. The claim sits in the last year the CIK
    filed under that name: a former name puts the ticker in the former name's years."""
    rows = []
    for rec in ref.itertuples(index=False):
        hits = windows.get(matching.normalize_name(rec.name), [])
        if len({cik for cik, _, _ in hits}) != 1:
            continue                               # no exact name, or several companies share it
        cik = hits[0][0]
        name_first, name_last = min(h[1] for h in hits), max(h[2] for h in hits)
        last = min(name_last, lifetimes[cik][1], today)
        first = max(name_first, lifetimes[cik][0], build._shift(last, -LAST_YEAR_DAYS))
        if first > last:
            continue
        rows.append({"source": SOURCE, "ticker": rec.ticker, "cik": cik, "figi": rec.figi, "key_name": "",
                     "name": rec.name, "exchange": "", "sec_type": rec.securityType2,
                     "first_seen": first, "last_seen": last, "n_obs": 1})
    return pd.DataFrame(rows, columns=runs.RUN_COLS)


def main() -> None:
    ref = candidates()
    lifetimes = build.sec_lifetimes()
    out = claims(ref, name_windows(lifetimes), lifetimes, date.today().isoformat())
    runs.save_runs(SOURCE, out)
    print(f"openfigi_last: {len(ref)} (ticker, name) pairs -> {len(out)} claims, "
          f"{out['ticker'].nunique()} tickers, {out['cik'].nunique()} CIKs", flush=True)


if __name__ == "__main__":
    main()
