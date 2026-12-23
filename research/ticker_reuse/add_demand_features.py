"""Demand for a released symbol: new companies whose name fits it, and filings that claim it.

1. Name demand (SEC submissions bulk file, every registrant): a company "appears" on its first
   EDGAR filing, under the name it had then (former names are dated). At the landmark L
   (release + 30 days) we count companies that appeared in the year before L and whose name
   fits the symbol T:
   - word fit: the first meaningful word starts with T ("ACME HOLDINGS" fits ACME, AC);
   - initials fit: the initials of the meaningful words start with T ("Ares Acquisition Corp"
     fits AAC). People (Form 3/4 filers) are dropped: only names with a company word or an
     operating-company flag count.
2. Filing claims (collect_symbol_claims.py): another company (not the old holder) names the
   symbol as its own in an S-1/F-1/424B/S-4 filed between the release and L. Filings dated
   after L are never used.

    python research/ticker_reuse/add_demand_features.py
"""
from __future__ import annotations

import bisect
import json
import os
import re
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUBMISSIONS = Path(os.environ.get("SUBMISSIONS", ROOT / "data" / "raw" / "submissions.zip"))   # SEC bulk file
REGISTRANTS = ROOT / "data" / "raw" / "sec_registrants.parquet"
CLAIMS = HERE / "symbol_claims.parquet"
LANDMARK, WINDOW = 30, 365
MAX_PREFIX = 5
COMPANY = re.compile(r"\b(INC|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|LLC|L\.?P|PLC|TRUST|FUND|HOLDINGS?|GROUP|"
                     r"BANCORP|BANK|ACQUISITION|PARTNERS|N\.?V|S\.?A|AG|SE|ETF|CAPITAL|TECHNOLOGIES|THERAPEUTICS|"
                     r"PHARMACEUTICALS|ENERGY|RESOURCES|SYSTEMS|INDUSTRIES|ENTERPRISES|INTERNATIONAL)\b", re.I)
SKIP = {"THE", "INC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "LLC", "LP", "PLC", "OF", "AND", "&"}


def words(name: str) -> list[str]:
    clean = re.sub(r"[^A-Z0-9 ]", " ", name.upper().replace("&", " "))
    return [w for w in clean.split() if w not in SKIP]


PUBLIC_FORMS = {"S-1", "S-1/A", "F-1", "F-1/A", "424B1", "424B4", "10-K", "10-Q", "20-F", "40-F", "8-A12B",
                "8-A12G", "S-4", "F-4", "10-12B", "10-12G", "N-1A", "485APOS"}


def name_on(day: str, name: str, former: list[dict]) -> str:
    """The name on that day. The SEC sometimes starts its list of former names after the first filing: then the oldest one."""
    old = sorted(((x.get("from") or "")[:10], (x.get("to") or "9999")[:10], x["name"]) for x in former)
    covers = [n for a, b, n in old if a <= day <= b]
    return covers[0] if covers else old[0][2] if old and day < old[0][0] else name


def registrants() -> pd.DataFrame:
    """cik, first day of a listed-company filing (S-1, 10-K, 20-F, 8-A, N-1A...), the name on
    that day. Private funds and LLCs that only file Form D, and people (Forms 3/4), never get a
    public-form date and are left out. Cached (about 15 min to build)."""
    if REGISTRANTS.exists():
        return pd.read_parquet(REGISTRANTS)
    first: dict[str, str] = {}
    meta: dict[str, tuple] = {}
    skipped = 0
    with zipfile.ZipFile(SUBMISSIONS) as z:
        for i, f in enumerate(z.namelist()):
            try:
                d = json.loads(z.read(f))
            except json.JSONDecodeError:       # a few empty members in the bulk file
                skipped += 1
                continue
            cik = re.sub(r"\D", "", f.split("-")[0]).lstrip("0")
            block = d if "-submissions-" in f else d.get("filings", {}).get("recent", {})
            if "-submissions-" not in f:
                meta[cik] = (d.get("name") or "", d.get("formerNames") or [], d.get("entityType") or "")
            days = [day for day, form in zip(block.get("filingDate") or [], block.get("form") or [])
                    if day and form in PUBLIC_FORMS]
            if days:
                first[cik] = min(min(days), first.get(cik, "9999"))
            if i % 100_000 == 0:
                print(f"  {i} files", flush=True)
    print(f"  unreadable members skipped: {skipped}", flush=True)
    rows = []
    for cik, day in first.items():
        name, former, etype = meta.get(cik, ("", [], ""))
        rows.append({"cik": cik, "first_day": day, "name": name_on(day, name, former), "is_company": True})
    out = pd.DataFrame(rows)
    out.to_parquet(REGISTRANTS, index=False)
    return out


def prefix_index(reg: pd.DataFrame) -> dict[tuple[str, str], list]:
    """(kind, prefix) -> sorted (day, cik) of companies whose first word / initials start with prefix."""
    idx: dict[tuple[str, str], list] = defaultdict(list)
    for cik, day, name in reg[["cik", "first_day", "name"]].itertuples(index=False):
        w = words(name)
        if not w:
            continue
        initials = "".join(x[0] for x in w)
        for n in range(1, MAX_PREFIX + 1):
            if len(w[0]) >= n:
                idx[("word", w[0][:n])].append((day, cik))
            if len(initials) >= n:
                idx[("init", initials[:n])].append((day, cik))
    return {k: sorted(v) for k, v in idx.items()}


def count(idx, kind, ticker, lo, hi, holder) -> int:
    v = idx.get((kind, ticker), [])
    a, b = bisect.bisect_left(v, (lo, "")), bisect.bisect_right(v, (hi, "~"))
    return sum(1 for _, c in v[a:b] if c != holder)


def demand_features(r: pd.DataFrame, reg: pd.DataFrame, claims: pd.DataFrame) -> pd.DataFrame:
    idx = prefix_index(reg[reg["is_company"]])
    by_t = {t: g for t, g in claims.groupby("ticker")} if len(claims) else {}
    rows = []
    for t, day, holder in zip(r["ticker"], r["release_day"], r["holder_cik"].fillna("").astype(str)):
        rel = pd.Timestamp(day)
        lm = rel + pd.Timedelta(days=LANDMARK)
        lo = (lm - pd.Timedelta(days=WINDOW)).date().isoformat()
        hi = lm.date().isoformat()
        row = {"name_word_fit_365": np.nan, "name_init_fit_365": np.nan}
        if 2 <= len(t) <= MAX_PREFIX:
            row = {"name_word_fit_365": count(idx, "word", t, lo, hi, holder),
                   "name_init_fit_365": count(idx, "init", t, lo, hi, holder)}
        g = by_t.get(t)
        claimed, before = 0, 0
        if g is not None:
            past = g[(g["file_date"] <= day) & (g["cik"] != holder.lstrip("0"))]
            before = past["cik"].nunique()   # other companies that ever named this symbol before the release
            seen = g[(g["file_date"] > day) & (g["file_date"] <= hi) & (g["cik"] != holder.lstrip("0"))]
            claimed = seen["cik"].nunique()
        row["claim_by_other_30"] = float(claimed > 0) if len(t) >= 2 else np.nan
        row["claims_before_release"] = float(before) if len(t) >= 2 else np.nan
        rows.append(row)
    return pd.DataFrame(rows, index=r.index)


def main() -> None:
    r = pd.read_parquet(HERE / "releases_plus.parquet")
    reg = registrants()
    claims = pd.read_parquet(CLAIMS) if CLAIMS.exists() else pd.DataFrame(columns=["ticker", "cik", "file_date"])
    feats = demand_features(r, reg, claims)
    out = pd.concat([r[["ticker", "release_day"]], feats], axis=1)
    out.to_parquet(HERE / "demand_features.parquet", index=False)
    s = pd.concat([r, feats], axis=1)
    print(f"registrants {len(reg)} (companies {int(reg['is_company'].sum())}); releases {len(s)}")
    for c in ("name_word_fit_365", "name_init_fit_365"):
        print(c, "median", s[c].median(), "| 1-y reuse when >0:",
              round(((s.reused) & (s.days <= 395))[s[c] > 0].mean(), 3), "vs 0:", round(((s.reused) & (s.days <= 395))[s[c] == 0].mean(), 3))
    print("claimed within 30 d:", int(s["claim_by_other_30"].sum()), "releases")


if __name__ == "__main__":
    main()
