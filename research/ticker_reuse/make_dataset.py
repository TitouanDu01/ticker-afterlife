"""Released tickers -> one row per release, with time to reuse by another company.

A release is the end of a listed holder's period (NYSE, NASDAQ, NYSE American, NYSE Arca,
Cboe) on a plain symbol (1-5 letters). It counts only if the same issuer does not come back
and the next holder is not its successor (a holding-company reorganization keeps the symbol).
The event is the first later period of the ticker held by a different company on a listed
venue. Releases are kept from 2004 to the cut-off minus 30 days: before 2004 period ends are
dated by snapshots. Censoring: the last day of the data.

    python research/ticker_reuse/make_dataset.py [identity.parquet]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from wordfreq import zipf_frequency

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LISTED = {"NYSE", "NASDAQ", "NYSE American", "NYSE Arca", "Cboe"}
PLAIN = re.compile(r"^[A-Z]{1,5}$")
FIRST_RELEASE, LAST_DAY = "2004-01-01", "2026-11-14"
VOWELS = set("AEIOUY")
FUNDS = {"ETF", "ETN", "ETS", "ETV", "FUND", "INDEX"}
SAME_NAME = 85          # a later holder with nearly the same name is the same business re-filed
                        # (fund series moving between trust CIKs, re-registrations), not a reuse


HANDOVER_DAYS = 30      # a symbol taken over within a month is a re-attribution, not a new company
CONTINUITY_DAYS = 180   # a quick hand-over to the same first word or to another fund is the same line
GENERIC = {"THE", "INC", "CORP", "CO", "LTD", "TRUST", "FUND", "GROUP", "HOLDINGS", "ETF", "SHARES"}


def first_word(name: str) -> str:
    words = [w for w in re.sub(r"[^A-Z0-9 ]", " ", (name or "").upper()).split() if w not in GENERIC]
    return words[0] if words else ""


def continuity(seg: dict, nxt: dict) -> bool:
    """Sponsor renames of funds (PowerShares -> Invesco) and legal-form conversions (Calumet LP ->
    Calumet Inc) pass the symbol on within weeks: not a reuse by another company."""
    gap = (pd.Timestamp(nxt["valid_from"]) - pd.Timestamp(seg["valid_to"])).days
    if gap <= HANDOVER_DAYS:
        return True             # vendor re-attributions (ETNs moved to the bank's CIK in May 2026)
    if gap > CONTINUITY_DAYS:
        return False
    both_funds = holder_kind(seg["sec_type"], seg["security_class"], seg["issuer_name"]) == "fund" ==         holder_kind(nxt["sec_type"], nxt["security_class"], nxt["issuer_name"])
    return both_funds or first_word(seg["issuer_name"]) == first_word(nxt["issuer_name"]) != ""


def same_name(a: str, b: str) -> bool:
    clean = lambda x: re.sub(r"[^A-Z0-9 ]", " ", (x or "").upper())
    return fuzz.token_set_ratio(clean(a), clean(b)) >= SAME_NAME


def holder_kind(sec_type: str, security_class: str, name: str) -> str:
    t = (sec_type or "").upper()
    if t in FUNDS or security_class == "fund":
        return "fund"
    if re.search(r"\b(ACQUISITION|SPAC|CAPITAL CORP [IVX]+|MERGER CORP)\b", (name or "").upper()):
        return "spac"
    if t in {"WARRANT", "UNIT", "RIGHT", "PFD", "SP"} or security_class in {"warrant", "preferred", "unit", "right"}:
        return "other_security"
    return "operating_company"


def symbol_features(ticker: str) -> dict:
    letters = ticker.lower()
    return {
        "length": len(ticker),
        "zipf": zipf_frequency(letters, "en"),            # 0 = not an English word
        "is_word": zipf_frequency(letters, "en") >= 2.5 and len(ticker) >= 2,
        "vowel_share": sum(c in VOWELS for c in ticker) / len(ticker),
        "has_vowel": any(c in VOWELS for c in ticker),
        "first_letter": ticker[0],
    }


def prior_reuse_gaps(held: list[dict]) -> list[float]:
    """Years between one holder's end and the next different holder's start, for the
    reuses of this ticker that happened before the release (only fully known gaps)."""
    gaps = []
    for a, b in zip(held, held[1:]):
        if a["issuer_id"] != b["issuer_id"] and a["valid_to"] and b["valid_from"] > a["valid_to"]:
            gaps.append((pd.Timestamp(b["valid_from"]) - pd.Timestamp(a["valid_to"])).days / 365.25)
    return gaps


def free_same_length(d: pd.DataFrame) -> dict[tuple[int, int], int]:
    """(year, length) -> how many listed plain tickers of that length were used before and
    are free on 31 December of that year: the choice a new company had."""
    listed = d[d["exchange_group"].isin(LISTED)]
    spans = listed.groupby("ticker").agg(first=("valid_from", "min"))
    out = {}
    for year in range(2003, 2027):
        day = f"{year}-12-31"
        used = spans[spans["first"] <= day].index
        busy = set(listed.loc[(listed["valid_from"] <= day) & ((listed["valid_to"] == "") | (listed["valid_to"] >= day)), "ticker"])
        for t in used:
            if t not in busy:
                out[(year, len(t))] = out.get((year, len(t)), 0) + 1
    return out


def releases(identity: pd.DataFrame) -> pd.DataFrame:
    d = identity.copy()
    d["valid_to"] = d["valid_to"].fillna("")
    d = d[d["ticker"].str.match(PLAIN)].sort_values(["ticker", "valid_from"])
    rows = []
    for ticker, g in d.groupby("ticker", sort=False):
        g = g.to_dict("records")
        for i, seg in enumerate(g):
            end = seg["valid_to"]
            if not end or seg["exchange_group"] not in LISTED or not (FIRST_RELEASE <= end <= LAST_DAY):
                continue
            later = [x for x in g[i + 1:] if x["valid_from"] > end]
            if any(x["issuer_id"] == seg["issuer_id"] or same_name(x["issuer_name"], seg["issuer_name"])
                   for x in later):
                continue                                    # the same company comes back: no release
            nxt = next((x for x in later if x["exchange_group"] in LISTED), None)
            if nxt is not None and nxt["relation_to_previous"] == "successor" and nxt is later[0]:
                continue                                    # reorganization keeps the symbol
            if nxt is not None and continuity(seg, nxt):
                continue
            prior = [x for x in g[:i] if x["issuer_id"] != seg["issuer_id"]]
            end_day = pd.Timestamp(end)
            gaps = prior_reuse_gaps(g[:i + 1])
            stop = pd.Timestamp(nxt["valid_from"]) if nxt is not None else pd.Timestamp(LAST_DAY)
            rows.append({
                "ticker": ticker, "release_day": end, "release_year": end_day.year,
                "holder_name": seg["issuer_name"], "holder_cik": str(seg["cik"] or ""), "holder_exchange": seg["exchange_group"],
                "holder_kind": holder_kind(seg["sec_type"], seg["security_class"], seg["issuer_name"]),
                "holder_years": (end_day - pd.Timestamp(seg["valid_from"])).days / 365.25,
                "end_reason": seg["end_reason"] or "unknown",
                "n_prior_holders": len({x["issuer_id"] for x in prior}),
                "mean_prior_gap_years": float(np.mean(gaps)) if gaps else np.nan,
                "days": max((stop - end_day).days, 1), "reused": nxt is not None,
                "next_name": nxt["issuer_name"] if nxt is not None else "",
                "next_exchange": nxt["exchange_group"] if nxt is not None else "",
                "next_kind": holder_kind(nxt["sec_type"], nxt["security_class"], nxt["issuer_name"]) if nxt is not None else "",
                **symbol_features(ticker)})
    out = pd.DataFrame(rows)
    free = free_same_length(d)
    out["free_same_length"] = [free.get((y - 1, n), 0) for y, n in zip(out["release_year"], out["length"])]
    return out


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "release" / "identity.parquet"
    out = releases(pd.read_parquet(path))
    out.to_parquet(HERE / "releases.parquet", index=False)
    print(f"{len(out)} releases, {out['reused'].mean():.1%} reused, years {out['release_year'].min()}-{out['release_year'].max()}")


if __name__ == "__main__":
    main()
