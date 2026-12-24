"""Nasdaq Reg SHO threshold lists -> dated issuer claims (runs source "regsho").

Each list row gives a ticker and a company name on a known day. The name is linked to an
SEC CIK only when its normalized form equals a current or former SEC name held by exactly
one CIK among those that filed under that name around the listing days. The dates are
the days the ticker was on the list: sparse, but observed.

    python scripts/compile_regsho.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config, matching, runs  # noqa: E402

SOURCE = "regsho"
NAME_SLACK_DAYS = 365           # SEC name-change dates lag or lead the market name
TICKER = r"^[A-Z][A-Z.]{0,5}$"
MARKETS = {"Q": "NASDAQ", "G": "NASDAQ", "S": "NASDAQ", "U": "OTC", "u": "OTC"}   # Nasdaq tiers; U/u = OTC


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


def claims(evidence: pd.DataFrame, windows: dict) -> pd.DataFrame:
    rows = []
    for rec in evidence.itertuples(index=False):
        lo, hi = build._shift(rec.first_date, -NAME_SLACK_DAYS), build._shift(rec.last_date, NAME_SLACK_DAYS)
        hits = {cik for cik, start, end in windows.get(matching.normalize_name(rec.name), [])
                if start <= hi and end >= lo}
        if len(hits) != 1:
            continue                               # unknown name, or several companies share it
        rows.append({"source": SOURCE, "ticker": rec.ticker, "cik": next(iter(hits)), "figi": "", "key_name": "",
                     "name": rec.name, "exchange": MARKETS.get(rec.market, ""), "sec_type": "",
                     "first_seen": rec.first_date, "last_seen": rec.last_date, "n_obs": int(rec.n_days)})
    return pd.DataFrame(rows, columns=runs.RUN_COLS)


def main() -> None:
    evidence = pd.read_parquet(config.OUT / "regsho_evidence.parquet")
    evidence = evidence[evidence["ticker"].str.match(TICKER) & evidence["name"].str.strip().ne("")]
    out = claims(evidence, name_windows(build.sec_lifetimes()))
    runs.save_runs(SOURCE, out)
    print(f"regsho: {len(evidence)} list runs -> {len(out)} claims, "
          f"{out['ticker'].nunique()} tickers, {out['cik'].nunique()} CIKs", flush=True)


if __name__ == "__main__":
    main()
