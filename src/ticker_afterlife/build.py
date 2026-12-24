"""Build the identity database: who used each ticker, from when to when.

1. Claims: every observation run from a source that carries an issuer id
   (CIK, else FIGI) claims "ticker T belonged to issuer I from first_seen to last_seen".
2. Vote: per ticker, the timeline is cut at every claim boundary; each piece goes to
   the issuer with the largest source weight. Pieces claimed by two issuers are
   counted as conflict days.
3. Merge: consecutive pieces of the same issuer join; an unclaimed gap between the
   same issuer is bridged (inferred days); a gap between two issuers becomes the
   boundary uncertainty window [valid_to, valid_to_max].
4. Events (symbol changes, Massive delisting dates, SEC Form 25) inside an
   uncertainty window pin the boundary date.
5. Name-only sources (Nasdaq directory) attach to the overlapping issuer of the same
   ticker when the names agree (see matching.py); otherwise they add NAME: issuers.
"""
from __future__ import annotations

import math
import re
import hashlib
import os
import json
from collections import Counter, defaultdict
from collections.abc import Iterable
from functools import lru_cache
from datetime import date, timedelta
from itertools import groupby
from urllib.parse import urlparse

import pandas as pd

from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from . import (config, cross_checks, events, historical, identity_gaps, listing, matching, observed, permanent_id, scope, security, security_types,
               symbols, start_constraints)
from .runs import load_runs, load_state

CIK_SOURCES = {           # source -> vote weight
    "sec_daily": 1.0,
    "sec_verified_additions": 1.0,  # bounded native-profile confirmations, not a full daily universe
    "sec_primary_additions": 1.0,   # explicitly attributed filing-date symbol observations
    "curated_primary": 1.5,         # periods read by hand from exchange notices / SEC filings (data/reference)
    "sec_verified_round2": 1.0,
    "sec_primary_round2": 1.0,
    "wb_sec_company_tickers": 1.0,
    "wb_sec_ticker_txt": 0.8,
    "massive_hist": 1.0,
    "massive_daily": 1.0,
    "edgar_fts": 0.6,      # 2001-2003 owners found in 8-K press releases (mid-year points)
    "nasdaq_com": 0.5,     # 2000-03 Nasdaq.com lists, CIK linked by name (see backfill_nasdaq_com.py)
    "tenk_item5": 0.6,     # 1993-2003 symbol stated by the filer in 10-K Item 5; dated by report year only
    "prospectus_424b": 0.6,  # 1996-2004 symbol stated in the filer's own IPO/offering prospectus, on the filing day
    "regsho": 0.5,         # Nasdaq Reg SHO threshold lists 2005+: dated ticker + name, CIK by exact SEC name
    "openfigi_last": 0.25,  # OpenFIGI last ticker, undated: placed in the CIK's last filing year
}
UNDATED_SOURCES = {"openfigi_last"}
UNDATED_CONFIDENCE_CAP = 0.30
OBSERVED_SOURCE = "openfigi_last_observed"   # an undated last ticker whose dates were then seen in trading files
OBSERVED_WEIGHT = 0.4
OBSERVED_CONFIDENCE_CAP = 0.50
OBSERVED_SLACK_DAYS = 90        # a placed window may miss the real trading days by this much
YEAR_SOURCES = {"tenk_item5"}    # exact issuer, dates known to the report year only
DATED_NAME_SOURCES = {"regsho"}  # a ticker and a company name printed on a known day
FICHE_SOURCE = "sec_fiche"       # 1974-1992 filings on microfiche: symbol stated in a report of a known period
FICHE_WEIGHT = 0.5
FICHE_YEAR_DAYS = 364            # a report describes trading over the year that ends on its period date
LIST_SOURCE = "symbol_list"      # 1990-1996 public symbol lists: ticker, company, exchange on the list's date
LIST_WEIGHT = 0.5
PRE_EDGAR_BRIDGE_DAYS = 2200     # snapshots years apart: a gap between two of them is not an absence
NASD_SOURCE = "nasd_notice"      # 1984-1996 NASD Notices to Members: NMS entries, deletions, symbol changes
NASD_WEIGHT = 0.5
PRE_EDGAR_SOURCES = {FICHE_SOURCE, LIST_SOURCE, NASD_SOURCE}
UNDATED_AFTER_LISTING_DAYS = 365   # length given to a last ticker placed after the dated history
SOURCE_PRIORITY = {"sec_daily": 3, "sec_verified_additions": 3, "sec_primary_additions": 3, "sec_verified_round2": 3, "sec_primary_round2": 3, "wb_sec_company_tickers": 2, "wb_sec_ticker_txt": 2,
                   "massive_daily": 1, "massive_hist": 1}
NAME_SOURCES = ["nasdaq_daily", "rr_symbols", "nasdaq_cross", "cmu_2008", "wb_nasdaq_traded", "wb_nasdaq_other", "wb_nasdaq_listed"]
SOURCE_FAMILIES = {
    **{s: "sec" for s in ("sec_daily", "sec_verified_additions", "sec_primary_additions", "sec_verified_round2", "sec_primary_round2", "wb_sec_company_tickers", "wb_sec_ticker_txt", "edgar_fts", "tenk_item5", "prospectus_424b")},
    **{s: "massive" for s in ("massive_hist", "massive_daily")},
    "openfigi_last": "openfigi",
    OBSERVED_SOURCE: "openfigi",
    "regsho": "regsho",
    FICHE_SOURCE: FICHE_SOURCE,
    LIST_SOURCE: LIST_SOURCE,
    **{s: "nasdaq" for s in ("nasdaq_com", "nasdaq_daily", "rr_symbols", "nasdaq_cross",
                              "wb_nasdaq_traded", "wb_nasdaq_other", "wb_nasdaq_listed")},
}


def source_families(sources) -> set[str]:
    """Publisher families; mirrors and archived copies are not independent votes."""
    return {SOURCE_FAMILIES.get(source, source) for source in sources if source}


def source_assessments() -> dict:
    """Explicit source policy; quarantined observations remain on disk/evidence."""
    path = config.STATE / "source_assessments.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("sources"), dict):
        raise ValueError("source_assessments.json has an unsupported schema")
    return data["sources"]


def quarantined_source_claims() -> pd.DataFrame:
    parts = []
    for source, assessment in source_assessments().items():
        if assessment.get("status") == "quarantined":
            frame = load_runs(source).copy()
            frame["assessment_status"] = "quarantined"
            frame["assessment_reason"] = assessment.get("reason", "")
            frame["assessment_urls"] = ";".join(assessment.get("source_urls", []))
            parts.append(frame)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(
        columns=["source", "ticker", "cik", "name", "first_seen", "last_seen", "assessment_status", "assessment_reason", "assessment_urls"])


def verified_issuer_transitions(path=None) -> pd.DataFrame:
    """Curated primary-filing facts, not name-derived lifetime approximations.

    Dates represent legal corporate effectiveness at day end, not automatically
    the first regular trading session. Every correction is limited to one ticker
    and the two specifically documented CIKs.
    """
    path = path or config.DATA / "reference" / "verified_issuer_transitions.csv"
    columns = ["ticker", "old_cik", "new_cik", "effective_date", "date_basis", "source_url", "old_source_url", "verification_status", "notes"]
    if not path.exists():
        return pd.DataFrame(columns=columns)
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if not set(columns) <= set(frame):
        raise ValueError("Verified issuer transition reference is missing required columns")
    for r in frame.itertuples(index=False):
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9.]{0,14}", r.ticker) or symbols.canonical(r.ticker) != r.ticker:
            raise ValueError("Verified transition ticker must be canonical")
        if not all(re.fullmatch(r"[1-9]\d{0,9}", c) for c in (r.old_cik, r.new_cik)) or r.old_cik == r.new_cik:
            raise ValueError("Verified transition CIK pair must be distinct positive integers")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.effective_date):
            raise ValueError("Verified transition date must be exact ISO format")
        date.fromisoformat(r.effective_date)
        if r.verification_status != "primary_verified" or r.date_basis != "corporate_effective_date_end_of_day_not_trading_start":
            raise ValueError("Verified transition needs explicit primary verification and date basis")
        for url, cik in ((r.source_url, r.new_cik), (r.old_source_url, r.old_cik)):
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname != "www.sec.gov" or not parsed.path.startswith("/Archives/edgar/data/") or parsed.query:
                raise ValueError("Verified transition needs canonical primary SEC filing URLs")
            if not parsed.path.startswith(f"/Archives/edgar/data/{cik}/"):
                raise ValueError("Verified transition source CIK disagrees with filing URL")
    if frame.duplicated(["ticker", "effective_date"]).any() or frame.duplicated("ticker").any():
        raise ValueError("Multiple verified transitions for a ticker need an explicit ordered-chain implementation")
    return frame[columns]


def apply_verified_issuer_transitions(claims: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    """Correct only documented ticker/CIK pairs after the filing-window heuristic.

    Original vendor/raw CIKs remain available. A primary transition can replace
    the heuristic's wrong split; unrelated recycled-ticker issuers are untouched.
    """
    out = claims.copy()
    for column in ("verified_transition_date", "verified_transition_url", "verified_transition_basis"):
        if column not in out:
            out[column] = ""
    if "cik_lifetime_heuristic" not in out:
        out["cik_lifetime_heuristic"] = False
    if "raw_claim_cik" not in out:
        out["raw_claim_cik"] = out["cik"]
    if "pre_verified_cik" not in out:
        out["pre_verified_cik"] = out["cik"]
    for record in reference.itertuples(index=False):
        ids = {record.old_cik, record.new_cik}
        candidate = out["cik"].isin(ids) | out["raw_claim_cik"].isin(ids)
        if "vendor_cik" in out:
            candidate |= out["vendor_cik"].isin(ids)
        mask = out["ticker"].eq(record.ticker) & candidate
        if "cik_check" in out:
            mask &= out["cik_check"].ne("suspect")
        rows = []
        for _, row in out.loc[mask].iterrows():
            for lo, hi, cik in (
                (row["first_seen"], min(row["last_seen"], _shift(record.effective_date, -1)), record.old_cik),
                (max(row["first_seen"], record.effective_date), row["last_seen"], record.new_cik)):
                if lo > hi:
                    continue
                part = row.copy()
                part["first_seen"], part["last_seen"], part["cik"] = lo, hi, cik
                part["verified_transition_date"] = record.effective_date
                part["verified_transition_url"] = record.source_url
                part["verified_transition_basis"] = record.date_basis
                part["cik_lifetime_heuristic"] = False
                part["cik_check"] = "verified_transition"
                rows.append(part)
        if rows:
            out = pd.concat([out.loc[~mask], pd.DataFrame(rows)], ignore_index=True)
    return out


def pin_verified_issuer_transition(ticker: str, segments: list[dict], reference: pd.DataFrame, as_of: int) -> None:
    """Preserve documented legal transition bounds after generic event pinning."""
    for record in reference[reference["ticker"].eq(ticker)].itertuples(index=False):
        d = _d(record.effective_date)
        if d > as_of:
            continue
        old = [s for s in segments if s["issuer"] == record.old_cik and s["lo"] < d]
        new = [s for s in segments if s["issuer"] == record.new_cik and s["hi"] >= d]
        # A filing is evidence for the legal transition, not arbitrary decades of
        # unobserved continuity. Never extend the latest old segment forward.
        if old:
            s = old[-1]
            s["hi"], s["hi_max"] = min(s["hi"], d - 1), min(s["hi_max"], d - 1)
            s["is_active"] = False
            s["end_reason"] = "verified_issuer_transition"
        if new:
            s = new[0]
            if abs(s["lo"] - d) <= START_PIN_MAX_GAP:
                s["lo"] = s["lo_min"] = d
        for s in old + new:
            s["verified_transition_date"] = record.effective_date
            s["verified_transition_url"] = record.source_url
            s["verified_transition_basis"] = record.date_basis


def _progress(message: str) -> None:
    if os.environ.get("TICKER_AFTERLIFE_PROGRESS"):
        print(f"[build] {message}", flush=True)


START_KINDS = {"symbol_change_in", "listing", "listing_coarse"}
START_PIN_MAX_GAP = 400      # a listing event pins a first start only if within this many days
# Used only to establish the latest observation clock. The verified additions
# source is a partial batch and never closes the full sec_daily source's runs.
DAILY_SOURCES = ["sec_daily", "nasdaq_daily", "massive_daily", "sec_verified_additions", "sec_verified_round2"]
FORM25_EFFECTIVE_LAG = 10   # a 25-NSE takes effect 10 days after filing (Rule 12d2-2(d))
EVENT_WINDOW_AFTER_END = 120
CIK_EVENT_MAX_WINDOW = 400      # days
EVENT_LAG_SLACK_DAYS = 7
MAX_BRIDGE_DAYS = 730          # same issuer seen again after a longer gap: separate segment
CIK_EVENT_LOOKBACK = 365       # a company-level form only pins a ticker the CIK used alone
ACTIVE_TOLERANCE_DAYS = 5       # a ticker missing from the last daily file or two is still active


def _d(x: str) -> int:
    return date.fromisoformat(x).toordinal()


def _iso(o: int | None) -> str | None:
    return None if o is None else date.fromordinal(o).isoformat()


def issuer_id(cik: str, figi: str, name: str) -> str:
    if cik:
        return cik
    if figi:
        return f"FIGI:{figi}"
    return f"NAME:{matching.normalize_name(name)}"


VENDOR_SOURCES = {"massive_hist", "massive_daily"}
SUSPECT_BELOW = 0.60      # vendor name vs every SEC name of the CIK: below = wrong CIK


NAME_ADOPTION_SLACK_DAYS = 2 * 365


def _shift_iso(day: str, days: int) -> str:
    return (pd.Timestamp(day) + pd.Timedelta(days=days)).date().isoformat()


def sec_name_adoptions() -> dict[tuple[str, str], str]:
    """(normalized name, cik) -> first day the CIK filed under a name it took after an earlier
    one. A CIK's earliest recorded name is left out: it may be much older than EDGAR. A
    current name missing from the dated history was taken at the end of the last former one."""
    out: dict[tuple[str, str], str] = {}
    hist_path, prof_path = config.OUT / "sec_name_history.parquet", config.OUT / "sec_issuers.parquet"
    if not hist_path.exists():
        return out
    hist = pd.read_parquet(hist_path, columns=["cik", "name", "from", "to"]).dropna(subset=["from"])
    hist["cik"] = hist["cik"].astype(str)
    last_to: dict[str, str] = {}
    dated: set[tuple[str, str]] = set()
    for cik, group in hist.groupby("cik"):
        first = group["from"].min()
        last_to[cik] = group["to"].fillna("").max()
        for name, frm in group.groupby("name")["from"].min().items():
            key = matching.normalize_name(name)
            dated.add((key, cik))
            if key and frm > _shift_iso(first, 365):
                out[(key, cik)] = min(frm, out.get((key, cik), frm))
    if prof_path.exists():
        for cik, name in pd.read_parquet(prof_path, columns=["cik", "name"]).itertuples(index=False):
            key, cik = matching.normalize_name(name or ""), str(cik)
            if key and (key, cik) not in dated and last_to.get(cik):
                out[(key, cik)] = last_to[cik]
    return out


def sec_names_by_cik() -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for file in ("sec_issuers.parquet", "sec_name_history.parquet"):
        path = config.OUT / file
        if path.exists():
            for cik, name in pd.read_parquet(path, columns=["cik", "name"]).itertuples(index=False):
                if name:
                    out[str(cik)].append(name)
    return out


EXCHANGE_PRODUCTS = ("ETF", "ETS", "ETN", "ETV")     # types of the quarterly lists


def _numbers_taken_with_the_ticker(vendor: pd.DataFrame) -> set[tuple[str, str]]:
    """(cik, name) of the ETFs that have the SEC number of a company with shares on the same ticker.

    The vendor copies the number of the last holder. The LionShares U.S. Equity Total Return ETF (TOT)
    has the number of TOTAL SE, and the two names are too much alike for the check by name.
    """
    if "sec_type" not in vendor:
        return set()
    shares = vendor.loc[vendor["sec_type"].isin(cross_checks.STOCK_TYPES), ["ticker", "cik"]]
    held = set(shares.itertuples(index=False, name=None))
    products = vendor.loc[vendor["sec_type"].isin(EXCHANGE_PRODUCTS), ["ticker", "cik", "name"]]
    return {(cik, name) for ticker, cik, name in products.itertuples(index=False, name=None) if (ticker, cik) in held}


def vet_vendor_ciks(claims: pd.DataFrame, sec_names: dict[str, list[str]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Check vendor (Massive) CIKs against SEC names; wrong ones lose their CIK.

    Returns (claims with cik_check column, one row per vendor (cik, name) checked).
    cik_check: ok | suspect (name matches no SEC name of that CIK, or an ETF with the number of the
    company that had the ticker before) | investor_number (see _investor_numbers) |
    unverified (CIK not in the SEC table) | "" (not a vendor claim).
    """
    claims = claims.copy()
    claims["vendor_cik"] = ""
    claims["cik_check"] = ""
    vend = claims["source"].isin(VENDOR_SOURCES) & claims["cik"].ne("")
    if not vend.any() or not sec_names:
        return claims, pd.DataFrame(columns=["cik", "name", "best_score", "cik_check"])
    pairs = claims.loc[vend, ["cik", "name"]].drop_duplicates()
    checks = []
    for cik, name in pairs.itertuples(index=False):
        cands = sec_names.get(cik)
        if not cands:
            checks.append((cik, name, None, "unverified"))
            continue
        best = max(matching.name_score(name, c) for c in cands) if name else 1.0
        checks.append((cik, name, round(best, 3), "ok" if best >= SUSPECT_BELOW else "suspect"))
    table = pd.DataFrame(checks, columns=["cik", "name", "best_score", "cik_check"])
    table.loc[table["cik"].isin(_investor_numbers(table)), "cik_check"] = "investor_number"
    taken = _numbers_taken_with_the_ticker(claims[vend])
    table.loc[[pair in taken for pair in zip(table["cik"], table["name"])], "cik_check"] = "suspect"
    claims.loc[vend, "vendor_cik"] = claims.loc[vend, "cik"]
    status = claims.loc[vend, ["cik", "name"]].merge(table, on=["cik", "name"], how="left")["cik_check"]
    claims.loc[vend, "cik_check"] = status.to_numpy()
    bad = claims["cik_check"].isin(["suspect", "investor_number"])
    claims.loc[bad, "cik"] = ""
    return claims, table


def _investor_numbers(checks: pd.DataFrame) -> set[str]:
    """CIKs that belong to a fund manager, not to the company.

    The vendor sometimes copies the number of the investor who filed about a stock: 1037389
    stands behind Actel, IDT, Stamps.com and twenty others. Such a number is absent from the
    list of companies filing reports and carries at least two unrelated names.
    """
    unknown = checks[checks["cik_check"].eq("unverified")]
    found = set()
    for cik, names in unknown.groupby("cik")["name"]:
        first, *others = [n for n in names if n] or [""]
        if any(matching.name_score(first, other) < SUSPECT_BELOW for other in others):
            found.add(cik)
    return found


LIFETIME_FLOOR = "1997-01-01"   # EDGAR is complete from here: a later first filing means a new CIK
BEFORE_FIRST_FILING_DAYS = 90   # a listed issuer registers (files) before it trades
AFTER_LAST_FILING_DAYS = 730    # a listed issuer files at least yearly


def sec_lifetimes() -> dict[str, tuple[str, str]]:
    path = config.OUT / "sec_issuers.parquet"
    if not path.exists():
        return {}
    frame = pd.read_parquet(path, columns=["cik", "first_filing", "last_filing"]).dropna()
    return {str(c): (f, l) for c, f, l in frame.itertuples(index=False)}


def _shift(day: str, days: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def _lifetime_window(cik: str, lifetimes: dict) -> tuple[str, str] | None:
    life = lifetimes.get(cik)
    if not life:
        return None
    first, last = life
    lo = _shift(first, -BEFORE_FIRST_FILING_DAYS) if first >= LIFETIME_FLOOR else "1900-01-01"
    return lo, _shift(last, AFTER_LAST_FILING_DAYS)


FUND_WORDS = re.compile(r"\b(SERIES|FUNDS?|PORTFOLIO|TRUST)\b", re.I)


class _NameIndex:
    """normalized SEC name -> CIKs, for finding the predecessor / successor CIK."""

    def __init__(self, sec_names: dict[str, list[str]], adopted: dict[tuple[str, str], str] | None = None):
        self.adopted = adopted or {}               # (normalized name, cik) -> day the CIK took that name
        self.by_name: dict[str, set] = defaultdict(set)
        self.fundlike: set[tuple[str, str]] = set()
        for cik, names in sec_names.items():
            for n in names:
                key = matching.normalize_name(n)
                if key:
                    self.by_name[key].add(cik)
                    if FUND_WORDS.search(n):
                        self.fundlike.add((key, cik))
        self.keys = list(self.by_name)
        # normalize_name emits ASCII tokens. Sorting them once is exactly the
        # token_sort_ratio preprocessing; retain every original list index so
        # duplicate sorted spellings and score ties keep their former order.
        self._sorted_keys = [" ".join(sorted(key.split())) for key in self.keys]
        self._lexical_hits: dict[str, list] = {}

    def find(self, name: str, start: str | None, end: str | None, lifetimes: dict, exclude: str = "") -> str:
        """Best unique CIK for `name`; start=None skips the lifetime-covers-dates check."""
        from rapidfuzz import fuzz, process
        key = matching.normalize_name(name)
        if not key:
            return ""
        if key not in self._lexical_hits:
            hits = process.extract(" ".join(sorted(key.split())), self._sorted_keys,
                                   scorer=fuzz.ratio, score_cutoff=90, limit=25)
            self._lexical_hits[key] = [(self.keys[index], score, index) for _, score, index in hits]
        best = []
        for cand, score, _ in self._lexical_hits[key]:
            for cik in self.by_name[cand]:
                win = _lifetime_window(cik, lifetimes)
                if cik == exclude or not win:
                    continue
                if (cand, cik) in self.fundlike and not FUND_WORDS.search(name):
                    continue                                   # "BlackRock Inc" is not "BlackRock Series"
                took = self.adopted.get((cand, cik))
                if start is not None and took and start < _shift_iso(took, -NAME_ADOPTION_SLACK_DAYS):
                    continue                                   # the CIK took this name later (CMB 1988 is not 19617)
                if start is None or (win[0] <= start and win[1] >= end):   # lifetime covers the part
                    best.append((score, lifetimes[cik][0], cik))
        # same score: the most recently created entity is the closest predecessor
        # (old Disney 1001039 beats Walt Disney Productions 29082); still tied: do not guess
        best = sorted(set(best), reverse=True)
        if not best or (len(best) > 1 and best[1][:2] == best[0][:2]):
            return ""
        return best[0][2]


def vet_cik_lifetimes(claims: pd.DataFrame, lifetimes: dict, sec_names: dict[str, list[str]]) -> pd.DataFrame:
    """Vendor runs dated outside their CIK's EDGAR lifetime are split; the outside part gets
    the predecessor / successor CIK found by name (cik_check = 'relinked'), else loses its CIK
    (cik_check = 'outside_lifetime'). Catches vendors stamping a reorganized company's new
    CIK on years before it existed (DIS 2003-2018 under the 2018 holding company)."""
    claims = claims.copy()
    if "cik_lifetime_heuristic" not in claims:
        claims["cik_lifetime_heuristic"] = False
    if not lifetimes:
        return claims
    vend = claims["source"].isin(VENDOR_SOURCES) & claims["cik"].ne("")
    keep, extra = [], []
    index = None
    for idx, row in claims[vend].iterrows():
        win = _lifetime_window(row["cik"], lifetimes)
        if not win or (row["first_seen"] >= win[0] and row["last_seen"] <= win[1]):
            continue
        keep.append(idx)
        parts = [(row["first_seen"], min(row["last_seen"], _shift(win[0], -1)), True),
                 (max(row["first_seen"], win[0]), min(row["last_seen"], win[1]), False),
                 (max(row["first_seen"], _shift(win[1], 1)), row["last_seen"], True)]
        for a, b, outside in parts:
            if a > b:
                continue
            new = row.copy()
            new["first_seen"], new["last_seen"] = a, b
            # BOTH sides of a synthetic cut depend on the unverified filing
            # window, even the part retaining the vendor's original CIK.
            new["cik_lifetime_heuristic"] = True
            if outside:
                index = index or _NameIndex(sec_names)
                found = index.find(row["name"], a, b, lifetimes, exclude=row["cik"])
                new["cik"] = found
                new["cik_check"] = "relinked" if found else "outside_lifetime"
            extra.append(new)
    if not keep:
        return claims
    return pd.concat([claims.drop(index=keep), pd.DataFrame(extra)], ignore_index=True)


def load_claims(sec_names: dict[str, list[str]] | None = None, seen: dict | None = None) -> pd.DataFrame:
    parts = []
    assessments = source_assessments()
    for source, weight in CIK_SOURCES.items():
        if assessments.get(source, {}).get("status") == "quarantined":
            continue
        r = load_runs(source)
        if r.empty:
            continue
        r = r[(r["cik"] != "") | (r["figi"] != "")].copy()
        r["weight"] = weight
        parts.append(r)
    claims = pd.concat(parts, ignore_index=True)
    claims["raw_claim_cik"] = claims["cik"]
    sec_names = sec_names if sec_names is not None else sec_names_by_cik()
    lifetimes = sec_lifetimes()
    claims, _ = vet_vendor_ciks(claims, sec_names)
    claims = correct_vendor_ciks(claims)
    claims = drop_contradicted_search_claims(claims)
    claims = vet_cik_lifetimes(claims, lifetimes, sec_names)
    claims = apply_verified_issuer_transitions(claims, verified_issuer_transitions())
    claims = trim_undated_claims(claims)
    claims = date_from_observed(claims, observed.load() if seen is None else seen, lifetimes)
    claims["issuer"] = [issuer_id(c, f, n) for c, f, n in zip(claims.cik, claims.figi, claims.name)]
    claims["start"] = claims["first_seen"].map(_d)
    claims["end"] = claims["last_seen"].map(_d)
    return claims


def trim_undated_claims(claims: pd.DataFrame) -> pd.DataFrame:
    """Undated last-ticker claims only fill holes; they never move a dated boundary.

    - Dropped when the ticker already has a dated claim for the same CIK at any time:
      the dated history is the evidence, and an adjacent undated claim would otherwise be
      merged into it and push valid_to out to the CIK's last filing date (2026-11-13 audit:
      ATVI ended 2024-06-11 instead of 2023-10-13).
    - Dropped when the ticker has a dated claim of another issuer overlapping the window.
    - When the CIK has dated claims under other tickers, the last ticker is what it carried
      right after them (a bankruptcy "Q" symbol after the exchange delisting), so the claim
      is moved to the UNDATED_AFTER_LISTING_DAYS that follow the CIK's last dated day,
      not left in the last filing year, which can be many years later.
    """
    undated = claims["source"].isin(UNDATED_SOURCES)
    if not undated.any():
        return claims
    dated = claims[~undated]
    cik_end = dated[dated["cik"].ne("")].groupby("cik")["last_seen"].max().to_dict()
    by_ticker = defaultdict(list)
    for t, c, a, b in dated[["ticker", "cik", "first_seen", "last_seen"]].itertuples(index=False, name=None):
        by_ticker[t].append((c, a, b))
    keep = []
    for idx, row in claims[undated].iterrows():
        first, last = row["first_seen"], row["last_seen"]
        owners = by_ticker.get(row["ticker"], ())
        if any(c == row["cik"] for c, _, _ in owners):
            continue
        if row["cik"] in cik_end:
            first = _shift(cik_end[row["cik"]], 1)
            last = min(last, _shift(first, UNDATED_AFTER_LISTING_DAYS))
        if first > last:
            continue
        if any(a <= last and b >= first for _, a, b in owners):
            continue
        keep.append((idx, first, last))
    out = claims[~undated].copy()
    if keep:
        extra = claims.loc[[i for i, _, _ in keep]].copy()
        extra["first_seen"] = [f for _, f, _ in keep]
        extra["last_seen"] = [l for _, _, l in keep]
        out = pd.concat([out, extra], ignore_index=True)
    return out


SEARCH_SOURCES = {"edgar_fts"}    # owner guessed from a text search: weaker than the filer's own statement


def drop_contradicted_search_claims(claims: pd.DataFrame) -> pd.DataFrame:
    """A full-text-search owner is dropped when the filer of a 10-K states the same ticker
    as its own over the same days (2026-11-13 audit: NKE given to Finish Line for a day)."""
    stated = claims[claims["source"].isin(YEAR_SOURCES)]
    searched = claims[claims["source"].isin(SEARCH_SOURCES)]
    if stated.empty or searched.empty:
        return claims
    by_ticker = defaultdict(list)
    for t, c, a, b in stated[["ticker", "cik", "first_seen", "last_seen"]].itertuples(index=False, name=None):
        by_ticker[t].append((c, a, b))
    drop = [idx for idx, row in searched.iterrows()
            if any(c != row["cik"] and a <= row["last_seen"] and b >= row["first_seen"]
                   for c, a, b in by_ticker.get(row["ticker"], ()))]
    return claims.drop(index=drop)


def correct_vendor_ciks(claims: pd.DataFrame) -> pd.DataFrame:
    """A vendor CIK contradicted by a dated list is replaced by the CIK of that list.

    The vendor stamps one CIK on a whole ticker history and is sometimes wrong while its
    name still passes the name check (ALXN on Vanda, TASR on a shell). A Reg SHO row names
    the company on a known day. The vendor claim is corrected when it overlaps such a row
    of another CIK, the two names agree, and no SEC source backs the vendor CIK on that
    ticker. Runs before vet_cik_lifetimes, which then trims what the new CIK cannot cover.
    """
    named = claims[claims["source"].isin(DATED_NAME_SOURCES) & claims["cik"].ne("")]
    if named.empty:
        return claims
    by_ticker = defaultdict(list)
    for t, c, n, a, b in named[["ticker", "cik", "name", "first_seen", "last_seen"]].itertuples(index=False, name=None):
        by_ticker[t].append((c, n, a, b))
    other = claims[~claims["source"].isin(VENDOR_SOURCES | DATED_NAME_SOURCES | UNDATED_SOURCES)]
    backed = set(zip(other["ticker"], other["cik"]))
    claims = claims.copy()
    vend = claims[claims["source"].isin(VENDOR_SOURCES) & claims["cik"].ne("") & claims["ticker"].isin(by_ticker)]
    for idx, row in vend.iterrows():
        if (row["ticker"], row["cik"]) in backed:
            continue
        rivals = {c for c, n, a, b in by_ticker[row["ticker"]]
                  if c != row["cik"] and a <= row["last_seen"] and b >= row["first_seen"]
                  and matching.name_score(row["name"], n) >= SUSPECT_BELOW}
        agree = any(c == row["cik"] for c, _, _, _ in by_ticker[row["ticker"]])
        if len(rivals) == 1 and not agree:
            claims.loc[idx, ["cik", "cik_check"]] = [next(iter(rivals)), "corrected_by_dated_name"]
    return claims


def date_from_observed(claims: pd.DataFrame, seen: dict, lifetimes: dict) -> pd.DataFrame:
    """Give observed trading days to claims whose dates are placed or sparse.

    An undated last ticker that the trading files show around its placed window takes the
    observed days and becomes OBSERVED_SOURCE (the company still comes from a name match).
    A Reg SHO claim, seen only on threshold-list days, is widened to the whole cluster of
    days the ticker traded. The result never overlaps a dated claim of another issuer on
    the ticker and never leaves the CIK's filing lifetime.
    """
    target = claims["source"].isin(UNDATED_SOURCES | DATED_NAME_SOURCES)
    if not target.any() or not seen:
        return claims
    dated = claims[~claims["source"].isin(UNDATED_SOURCES)]
    owners = defaultdict(list)
    for t, c, a, b in dated[["ticker", "cik", "first_seen", "last_seen"]].itertuples(index=False, name=None):
        owners[t].append((c, a, b))
    claims = claims.copy()
    for idx, row in claims[target & claims["ticker"].isin(seen)].iterrows():
        undated = row["source"] in UNDATED_SOURCES
        slack = OBSERVED_SLACK_DAYS if undated else 0
        first, last = row["first_seen"], row["last_seen"]
        found = observed.best_cluster(seen[row["ticker"]], _shift(first, -slack), _shift(last, slack))
        if not found:
            continue
        rivals = [(a, b) for cik, a, b in owners.get(row["ticker"], ()) if cik != row["cik"]]
        if undated and any(a <= found[1] and b >= found[0] for a, b in rivals):
            continue                        # those trading days belong to a dated issuer of the ticker
        lo, hi = found if undated else (min(found[0], first), max(found[1], last))
        window = _lifetime_window(row["cik"], lifetimes)
        if window:
            lo, hi = max(lo, window[0]), min(hi, window[1])
        for cik, a, b in owners.get(row["ticker"], ()):
            if cik == row["cik"]:
                continue
            if b < first:
                lo = max(lo, _shift(b, 1))
            elif a > last:
                hi = min(hi, _shift(a, -1))
            else:
                lo, hi = first, last        # contested on its own days: keep what the source said
        if lo > hi or (not undated and (lo > first or hi < last)):
            continue
        claims.loc[idx, ["first_seen", "last_seen"]] = [lo, hi]
        if undated:
            claims.loc[idx, ["source", "weight"]] = [OBSERVED_SOURCE, OBSERVED_WEIGHT]
    return claims


def _vote(ticker_claims: pd.DataFrame) -> list[dict]:
    """Elementary-interval vote for one ticker -> list of pieces."""
    rows = ticker_claims[["issuer", "start", "end", "weight", "source"]].to_numpy()
    cuts = sorted({int(s) for _, s, _, _, _ in rows} | {int(e) + 1 for _, _, e, _, _ in rows})
    pieces = []
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        votes: dict[str, float] = defaultdict(float)
        source_votes: dict[tuple[str, str], float] = {}
        srcs: dict[str, set] = defaultdict(set)
        for iss, s, e, w, src in rows:
            if s <= lo and e >= hi - 1:
                # A source may publish two FIGIs / spellings for the same issuer.
                # Those are one publisher's evidence, not independent extra votes.
                family = SOURCE_FAMILIES.get(src, src)
                source_votes[(iss, family)] = max(source_votes.get((iss, family), 0.0), w)
                srcs[iss].add(src)
        for (iss, _), weight in source_votes.items():
            votes[iss] += weight
        if not votes:
            pieces.append({"issuer": None, "lo": lo, "hi": hi - 1})
            continue
        # ties: prefer the issuer backed by the most authoritative source (SEC first)
        winner = max(sorted(votes), key=lambda k: (round(votes[k], 6),
                                                   max(SOURCE_PRIORITY.get(x, 0) for x in srcs[k])))
        pieces.append({"issuer": winner, "lo": lo, "hi": hi - 1, "sources": srcs[winner],
                       "conflict": len(votes) > 1})
    return pieces


def _merge(pieces: list[dict]) -> list[dict]:
    segs: list[dict] = []
    pending_gap = None
    for p in pieces:
        if p["issuer"] is None:
            pending_gap = p
            continue
        length = p["hi"] - p["lo"] + 1
        last = segs[-1] if segs else None
        sparse = bool(last) and set(last["sources"]) <= PRE_EDGAR_SOURCES and set(p["sources"]) <= PRE_EDGAR_SOURCES
        bridge = PRE_EDGAR_BRIDGE_DAYS if sparse else MAX_BRIDGE_DAYS
        long_gap = pending_gap is not None and pending_gap["hi"] - pending_gap["lo"] + 1 > bridge
        if last and last["issuer"] == p["issuer"] and not long_gap:
            if pending_gap:
                last["inferred_days"] += pending_gap["hi"] - pending_gap["lo"] + 1
            last["hi"] = p["hi"]
            last["sources"] |= p["sources"]
            last["conflict_days"] += length if p["conflict"] else 0
        else:
            if last and pending_gap:
                last["hi_max"] = pending_gap["hi"]          # uncertainty window
            segs.append({"issuer": p["issuer"], "lo": p["lo"], "hi": p["hi"],
                         "lo_min": pending_gap["lo"] if (pending_gap and last) else p["lo"],
                         "hi_max": p["hi"], "sources": set(p["sources"]),
                         "conflict_days": length if p["conflict"] else 0, "inferred_days": 0})
        pending_gap = None
    for s in segs:
        s["hi_max"] = max(s["hi_max"], s["hi"])
    return segs


TEMPORARY_SUFFIXES = {"D", "E"}   # Nasdaq 5th letter: reverse split (D), late filing (E)


def temporary_suffix_change(old: str, new: str) -> bool:
    """FNCB -> FNCBE or MRVCD -> MRVC: the same security with a temporary status letter,
    not a change of ticker (audit 2026-11-15)."""
    longer, shorter = (new, old) if len(new) > len(old) else (old, new)
    return (len(longer) == len(shorter) + 1 and longer.startswith(shorter)
            and longer[-1] in TEMPORARY_SUFFIXES and len(shorter) >= 4)


def _event_index(evts: pd.DataFrame) -> tuple[dict, dict, dict]:
    """(ticker -> [(date, kind, other_ticker)], cik -> [(date, kind)], (ticker,cik) -> delist date)."""
    by_ticker: dict[str, list] = defaultdict(list)
    by_cik: dict[str, list] = defaultdict(list)
    delist: dict[tuple, int] = {}
    for r in evts.itertuples(index=False):
        # Price availability is not a listing/delisting date.  Old releases used
        # Tiingo's coverage bounds as events; exclude that legacy cache too.
        if r.source == "tiingo":
            continue
        if not r.date:
            continue
        try:
            d = _d(r.date[:10])
        except ValueError:
            continue
        if (r.event_type == "symbol_change" and r.old_ticker and r.new_ticker and r.old_ticker != r.new_ticker
                and not temporary_suffix_change(r.old_ticker, r.new_ticker)):
            by_ticker[r.old_ticker].append((d, "symbol_change_out", r.new_ticker))
            by_ticker[r.new_ticker].append((d, "symbol_change_in", r.old_ticker))
        elif r.event_type in ("delisting_exchange", "delisting_voluntary", "deregistration"):
            if r.source == "massive_delisted":
                delist[(r.old_ticker, r.cik)] = d
            elif r.cik:
                lag = FORM25_EFFECTIVE_LAG if r.form.startswith("25") else 0
                by_cik[r.cik].append((d + lag, r.event_type))
            elif r.old_ticker:
                by_ticker[r.old_ticker].append((d, r.event_type, ""))
        elif r.event_type in ("deletion", "merger", "ticker_end", "ticker_end_coarse") and r.old_ticker:
            by_ticker[r.old_ticker].append((d, r.event_type, ""))
        elif r.event_type in ("listing", "listing_coarse") and (r.new_ticker or r.old_ticker):
            by_ticker[r.new_ticker or r.old_ticker].append((d, r.event_type, ""))
    return by_ticker, by_cik, delist


def cik_ticker_spans(claims: pd.DataFrame) -> dict[str, list[tuple[str, int, int]]]:
    out: dict[str, list] = defaultdict(list)
    sub = claims[claims["cik"] != ""]
    for cik, t, a, b in zip(sub["cik"], sub["ticker"], sub["start"], sub["end"]):
        out[cik].append((t, int(a), int(b)))
    return out


def _sole_ticker(cik: str, ticker: str, day: int, spans: dict | None) -> bool:
    """True when `ticker` is the only ticker the CIK used in the year before `day`
    (a trust's Form 25 for one fund must not close its 300 other funds)."""
    if spans is None:
        return True
    near = {t for t, a, b in spans.get(cik, []) if a <= day and b >= day - CIK_EVENT_LOOKBACK}
    return near == {ticker}


def _pin_boundaries(ticker: str, segs: list[dict], ev: tuple, last_snapshot: int,
                    cik_spans: dict | None = None) -> None:
    by_ticker, by_cik, delist = ev
    for i, s in enumerate(segs):
        cik = s["issuer"] if s["issuer"].isdigit() else ""
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        window_hi = s["hi_max"] if nxt else s["hi"] + EVENT_WINDOW_AFTER_END
        if s["sources"] and set(s["sources"]) <= PRE_EDGAR_SOURCES:
            # a microfiche or list period ends in the early 1990s; an event years later belongs to another holder
            window_hi = min(window_hi, s["hi"] + EVENT_WINDOW_AFTER_END)
        s["end_reason"], s["next_ticker"] = "", ""
        s["is_active"] = nxt is None and s["hi"] >= last_snapshot - ACTIVE_TOLERANCE_DAYS
        # (priority, date, reason, other ticker): ticker-specific evidence beats company-level
        cands = []
        if (ticker, cik) in delist:
            cands.append((0, delist[(ticker, cik)], "delisted", ""))
        for d, kind, other in by_ticker.get(ticker, []):
            if kind not in START_KINDS and not kind.endswith("_coarse"):
                cands.append((1, d - 1 if kind == "symbol_change_out" else d,
                              "ticker_change" if kind == "symbol_change_out" else kind, other))
        still_listed_now = s["hi"] >= last_snapshot - ACTIVE_TOLERANCE_DAYS
        if window_hi - s["hi"] <= CIK_EVENT_MAX_WINDOW and not still_listed_now:
            # a Form 25 may concern a bond or a preferred: only trust it in a short window, and
            # never while the ticker is still in the latest daily files (IBM, VZ, MCK notes)
            for d, kind in by_cik.get(cik, []):
                if _sole_ticker(cik, ticker, d, cik_spans):
                    cands.append((2, d, kind, ""))
        # published files lag the event by a few days, so accept events slightly before last_seen
        inside = [c for c in cands if s["hi"] - EVENT_LAG_SLACK_DAYS <= c[1] <= window_hi
                  and s["lo"] <= c[1] <= last_snapshot]
        if inside:
            _, d, kind, other = min(inside)
            s["end_reason"], s["next_ticker"] = kind, other
            s["is_active"] = False
            s["hi"] = s["hi_max"] = d                      # the event pins the end date
            if nxt:
                nxt["lo_min"] = max(nxt["lo_min"], d + 1)
    starts = sorted((d, k) for d, k, _ in by_ticker.get(ticker, []) if k in START_KINDS)
    for i, s in enumerate(segs):
        prev = segs[i - 1] if i else None
        if prev is None:
            # first known user: earlier listing evidence widens valid_from_min, and pins the
            # start when it is close to the first observation
            close = [(d, k) for d, k in starts if 0 <= s["lo"] - d <= START_PIN_MAX_GAP]
            exact = [d for d, k in close if k != "listing_coarse"]
            if exact:                                       # older listings may be another company
                s["lo"] = s["lo_min"] = max(exact)
            elif close:
                # Wikidata often supplies only a year (rendered January 1).
                # Keep it as an uncertainty bound, never an exact start date.
                s["lo_min"] = min(s["lo_min"], min(d for d, _ in close))
            continue
        # a symbol change into / listing of this ticker pins the start of the next user
        # only near the first observation: a change years earlier is another security (BTC 2021 vs 2024)
        ins = [d for d, k in starts if k != "listing_coarse" and s["lo_min"] <= d <= s["lo"]
               and s["lo"] - d <= START_PIN_MAX_GAP]
        if ins:
            s["lo"] = s["lo_min"] = max(ins)
            prev["hi_max"] = min(prev["hi_max"], s["lo"] - 1)


def _confidence(seg: dict, n_obs: int) -> float:
    length = max(1, seg["hi"] - seg["lo"] + 1)
    base = 0.45 + 0.2 * (len(source_families(seg["sources"])) - 1) + 0.08 * math.log10(n_obs + 1)
    penalty = 1 - min(1.0, seg["conflict_days"] / length)
    return round(max(0.05, min(1.0, base)) * penalty, 3)


def collision_risk(n_issuers: int, gap_days: int, conflict_days: int, single_share: float,
                   n_companies: int | None = None) -> float:
    """0-100. Higher = more likely that a ticker-only join picks the wrong company.

    A new CIK for the same business (holding-company reorganization, successor
    issuer) counts 0.3; a genuinely different company counts 1.
    """
    n_companies = n_issuers if n_companies is None else n_companies
    reuse = (n_companies - 1) + 0.3 * (n_issuers - n_companies)
    raw = (1.0 * reuse + 0.5 * min(gap_days / 365, 4)
           + 1.0 * min(conflict_days / 365 + single_share, 2))
    return round(100 * (1 - math.exp(-raw)), 1)


def _relation(prev_names: list[str], next_names: list[str]) -> str:
    """successor = new issuer id, same business name (e.g. a holding-company reorganization)."""
    from rapidfuzz import fuzz
    # The directory matcher intentionally tolerates abbreviated/subset names.
    # A subset such as "FIRST NATIONAL" is insufficient evidence that two legal
    # issuers are the same business: require their full normalized names to agree.
    prev = [matching.normalize_name(x) for x in prev_names]
    nxt = [matching.normalize_name(x) for x in next_names]
    best = max((fuzz.token_sort_ratio(a, b) for a in prev for b in nxt if a and b), default=0.0)
    return "successor" if best >= 90 else "different_company"


def _last_known(claims: pd.DataFrame) -> pd.DataFrame:
    """Latest CIK, FIGI, name, exchange and type of each (ticker, issuer).

    The Reg SHO rows of a ticker are all widened to the same trading window, so they end on the same day.
    The sort has to be stable: it keeps them in the order of the lists. Without that the exchange was a
    lottery between NASDAQ and OTC, and it changed from one computer to the other (AKNS, SAPX)."""
    last_nonempty = lambda s: next((x for x in s[::-1] if x), "")  # noqa: E731
    return claims.sort_values("end", kind="stable").groupby(["ticker", "issuer"]).agg(
        cik=("cik", "last"), figi=("figi", last_nonempty), name=("name", last_nonempty),
        vendor_cik_rejected=("vendor_cik", lambda s: next((v for v, c in zip(s[::-1], claims.loc[s.index[::-1], "cik_check"])
                                                             if c == "suspect"), "")),
        exchange=("exchange", last_nonempty), sec_type=("sec_type", last_nonempty))


def _issuer_names(claims: pd.DataFrame, limit: int | None = 8) -> dict[str, list[str]]:
    """Names per issuer id: names seen in runs, SEC current name, SEC former names. The
    default keeps eight for display; limit=None keeps every name, which the pre-EDGAR
    matching needs (Alcoa's former name "ALUMINUM CO OF AMERICA" is its ninth)."""
    seen = claims.sort_values("end", kind="stable").groupby("issuer")["name"].agg(lambda s: list(s[::-1]))
    extra: dict[str, list[str]] = defaultdict(list)
    prof, hist = config.OUT / "sec_issuers.parquet", config.OUT / "sec_name_history.parquet"
    if prof.exists():
        for cik, name in pd.read_parquet(prof, columns=["cik", "name"]).itertuples(index=False):
            extra[str(cik)].append(name)
    if hist.exists():
        for cik, name in pd.read_parquet(hist, columns=["cik", "name"]).itertuples(index=False):
            extra[str(cik)].append(name)
    out = {}
    for iss in seen.index.union(pd.Index(list(extra))):
        allnames = list(seen.get(iss, [])) + extra.get(iss, [])
        out[iss] = [x for x in dict.fromkeys(allnames) if x][:limit]
    return out


FUND_TYPES = {"ETF", "ETN", "ETS", "ETV", "INDEX", "FUND"}
LIFETIME_HEURISTIC_CONFIDENCE_CAP = 0.60


def _name_reference_signature() -> str:
    """Invalidate name-match cache when either SEC reference table is refreshed."""
    versions = ["rule:name-adoption-dates-v1"]      # bump when the matching rule changes
    for filename in ("sec_issuers.parquet", "sec_name_history.parquet"):
        path = config.OUT / filename
        if path.exists():
            stat = path.stat()
            versions.append(f"{filename}:{stat.st_size}:{stat.st_mtime_ns}")
        else:
            versions.append(filename + ":missing")
    return hashlib.sha256("|".join(versions).encode()).hexdigest()[:20]


def fill_missing_ciks(identity: pd.DataFrame, today: str) -> pd.DataFrame:
    """Periods with no CIK from any source (mostly old delisted names) get the SEC CIK
    whose current or former name matches and whose filing lifetime covers the period
    (unique match only). cik_source tells which: 'source' | 'name_match' | ''.
    ETF-like types are skipped: trust CIKs carry the trust name, not the fund's.
    Results are cached by (ticker, name, from, to) so the daily build stays fast."""
    identity = identity.copy()
    has = identity["cik"].fillna("") != ""
    identity["cik_source"] = has.map({True: "source", False: ""})
    todo = identity[~has & ~identity["sec_type"].fillna("").isin(FUND_TYPES) & identity["issuer_name"].fillna("").ne("")]
    cache_path = config.STATE / "name_cik_cache.parquet"
    cache_cols = ["ticker", "issuer_name", "valid_from", "valid_to", "checked_as_of", "reference_signature", "found"]
    cache = pd.read_parquet(cache_path) if cache_path.exists() else pd.DataFrame(columns=cache_cols)
    cache = cache.reindex(columns=cache_cols).fillna("")
    known = {tuple(row[:-1]): row[-1] for row in cache.itertuples(index=False, name=None)}
    signature = _name_reference_signature()
    index, lifetimes, new = None, None, []
    found = []
    for t, n, f, v in zip(todo["ticker"], todo["issuer_name"], todo["valid_from"], todo["valid_to"]):
        v = v if isinstance(v, str) else ""                    # NaN = still active
        # Open periods must still be covered by the candidate's filing lifetime
        # today; yesterday's cached match cannot certify that indefinitely.
        key = (t, n, f, v, today if not v else "", signature)
        if key not in known:
            if index is None:
                index, lifetimes = _NameIndex(sec_names_by_cik(), sec_name_adoptions()), sec_lifetimes()
            known[key] = index.find(n, f, v or today, lifetimes, exclude="")
            new.append((*key, known[key]))
        found.append(known[key])
    if new:
        cache = pd.concat([cache, pd.DataFrame(new, columns=cache.columns)], ignore_index=True)
        cache = cache.drop_duplicates(["ticker", "issuer_name", "valid_from", "valid_to"], keep="last")
        config.write_parquet_atomic(cache, cache_path)
    identity.loc[todo.index, "cik"] = found
    identity.loc[todo.index[[x != "" for x in found]], "cik_source"] = "name_match"
    if "identity_quality_flags" not in identity:
        identity["identity_quality_flags"] = ""
    for idx in todo.index[[x != "" for x in found]]:
        flags = set(filter(None, str(identity.at[idx, "identity_quality_flags"]).split(",")))
        flags.add("name_based_cik")
        identity.at[idx, "identity_quality_flags"] = ",".join(sorted(flags))
    if "issuer_id" in identity:
        matched = todo.index[[x != "" for x in found]]
        identity.loc[matched, "issuer_id"] = identity.loc[matched, "cik"]
    return identity


BACKFILL_SOURCES = ["massive_hist", "wb_sec_company_tickers", "wb_sec_ticker_txt", "edgar_fts", "nasdaq_com"]
ALIVE_SOURCES = ["nasdaq_daily", "rr_symbols"]
IPO_FILE = "ritter_ipos.parquet"


def ipo_dates(path=None) -> dict[str, list[tuple[int, str]]]:
    """ticker -> [(offer day, company name)] from the Ritter IPO list (1975 onwards)."""
    path = path or config.OUT / IPO_FILE
    if not path.exists():
        return {}
    frame = pd.read_parquet(path, columns=["date", "ticker", "name"])
    frame = frame[frame["ticker"].fillna("").ne("") & frame["date"].fillna("").ne("")]
    out: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for day, ticker, name in frame.itertuples(index=False, name=None):
        out[ticker].append((_d(day), name))
    return out


DIRECTORY_FILE = "nasdaq_factbook_listings.parquet"


FICHE_FILE = "sec_fiche_symbols.parquet"
DIRECTORY_FLAG = "start_from_directory_sighting"
FICHE_FLAG = "start_from_sec_fiche"
LIST_FILE = "symbol_list_sightings.parquet"
LIST_FLAG = "start_from_symbol_list"
NYSE_DATES_FILE = "nyse_listing_dates.parquet"
NYSE_FLAG = "start_from_nyse_listing_date"
NASD_FILE = "nasd_notice_sightings.parquet"
NASD_FLAG = "start_from_nasd_notice"
MAGAZINE_FILE = "magazine_list_sightings.parquet"   # Forbes 500s 1980-89, S&P Stockpak 1980: confirm only
MAGAZINE_FLAG = "start_from_magazine_list"
SNAPSHOT_FLAGS = {LIST_FLAG, NASD_FLAG}      # a dated document printing who held the symbol that day
DAMAGED_LISTS = {"digitaltrader_1997"}       # lost its small t and d when it was read: "Sarbucks Corporaion"
DAMAGED_LEGAL_WORDS = re.compile(r"\b(CORPORAION|INCORPORAE|LIMIE|L|HOLINGS?|RUS|SOCK|ORINARY|UNIS?|INERESS?|RIGHS?)\b")   # what is left of them there
NAME_WORD = re.compile(r"[A-Za-z']+")
GLUED_LEGAL_WORD = re.compile(r"(?<=[a-z])(?=(?:Inc|Incorporae|Corp|Corporaion|Limie|L)\.?$)")   # "InernaionalInc"
LAST_L = re.compile(r"(?<!N\.)\bL\.?$")     # "Magal Securiy Sysems L", but not "Grea Cenral Mines N.L"
CARE_OF = re.compile(r"(?:\s+|(?<=\.))c/?o\s.*$")   # the address after the name: "Tramfor Inernaional, L. co Jing Tai"
MISPRINT_SCORE = 0.80                        # GREENBERG and GREENBURG, MINAURE and MINIATURE
MISPRINT_LETTERS = 8                         # in a shorter word one other letter is another name (NOVAN, NOVEN)
LOOK_ALIKE = ("IL1JT", "OQ0DCG", "UV", "BE8RP", "SZ5", "MNHW", "FPET", "KX")   # letters that a scan confuses


def usable_fiche_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Reject OCR disclosure metadata mistaken for a registrant name.

    Keep the extracted source table unchanged. A fiscal-year/SIC header is not
    an issuer, even if a short symbol happens to fit letters in that header.
    """
    metadata = frame["company"].fillna("").str.match(
        r"^\s*Fiscal\s+Year\s+Ends\s*:", case=False)
    return frame.loc[~metadata]


def _without_t_and_d(name: str) -> str:
    """The name as the damaged list prints it, without the legal words ("CORPORAION")."""
    return DAMAGED_LEGAL_WORDS.sub(" ", re.sub("[TD]", "", " ".join(_start_tokens(name))))


def _letters(word: str) -> str:
    return re.sub("[TD']", "", word.upper())


def _first_words_found(mine: str, theirs: str) -> bool:
    """The first two words are in the other name too, maybe shortened or misprinted. HUDSON CHARTERED
    is not HUDSON CITY, and FIRST ALLIANCE is not FIRST ALA, even if the score of the names is high."""
    words, others = mine.split(), theirs.split()
    return "".join(words) == "".join(others) or all(
        any(_first_words_agree(word, other) or _token_set(word, other) >= MISPRINT_SCORE for other in others) for word in words[:2])


def _usual_words(names: Iterable[str]) -> dict[str, str]:
    """Letters without t and d -> the word printed most often with these letters (INERNAIONAL -> INTERNATIONAL)."""
    usual: dict[str, str] = {}
    for word, _ in Counter(word for name in names for word in NAME_WORD.findall(name.upper())).most_common():
        usual.setdefault(_letters(word), word)
    return usual


def _letters_back(damaged: str, near: list[str], usual: dict[str, str]) -> str:
    """The damaged name with its t and d put back in each word: as printed on the same ticker, or else
    the usual word with these letters. Empty when a word is found nowhere."""
    here = {_letters(word): word for name in reversed(near) for word in NAME_WORD.findall(name)}      # the first name wins
    unknown = []

    def back(found: re.Match) -> str:
        word = found.group()
        if word.isupper() or len(word) == 1:           # the list only lost small letters
            return word
        right = here.get(_letters(word)) or usual.get(_letters(word))
        if not right:
            unknown.append(word)
            return word
        return right.capitalize() if word[0].isupper() else right.lower()

    name = GLUED_LEGAL_WORD.sub(" ", CARE_OF.sub("", damaged))
    full = NAME_WORD.sub(back, LAST_L.sub("Ltd", name))
    return "" if unknown else full


def read_lists(path) -> pd.DataFrame:
    """The dated symbol lists. A damaged list prints "Sarbucks Corporaion": such a name is replaced
    by the one that the other lists print most often for the same company on the same ticker, if any
    (the nearest list decides between equals). When that one is shortened ("Hertz Tech Group"), the
    damaged name gets its letters back instead: the SEC number is found with the full name only."""
    frame = pd.read_parquet(path).fillna("")
    damaged = frame["item"].isin(DAMAGED_LISTS)
    others: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    rest = frame[~damaged & frame["date"].ne("") & frame["ticker"].isin(set(frame.loc[damaged, "ticker"]))]
    for day, ticker, company in rest[["date", "ticker", "company"]].itertuples(index=False, name=None):
        others[ticker][company].append(_d(day))
    usual = _usual_words(frame.loc[~damaged, "company"]) if damaged.any() else {}

    def right(day: str, ticker: str, company: str) -> str:
        if not day or re.search("[td]", company) or any(_start_tokens(name) == _start_tokens(company) for name in others[ticker]):
            return company                         # nothing is lost
        printed = _without_t_and_d(GLUED_LEGAL_WORD.sub(" ", company))
        same = sorted((-len(days), min(abs(seen - _d(day)) for seen in days), name) for name, days in others[ticker].items()
                      if _same_company(printed, [_without_t_and_d(name)]))
        if not same:
            return company
        full = _letters_back(company, [other for *_, other in same], usual)
        name = next((other for *_, other in same if _first_words_found(printed, _without_t_and_d(other))), "")
        if not name:
            return full or company
        shortened = matching.normalize_name(full) != matching.normalize_name(name) and len(_start_tokens(name)) <= len(_start_tokens(full))
        return full if shortened and _same_company(full, [name]) else name

    names = {index: right(*row) for index, *row in frame.loc[damaged, ["date", "ticker", "company"]].itertuples(name=None)}
    return frame.assign(company=[names.get(index, company) for index, company in frame["company"].items()])


def _look_alikes(ticker: str) -> set[str]:
    """The tickers that a scan can turn into this one: one letter replaced by a similar one."""
    return {ticker[:at] + other + ticker[at + 1:] for at, letter in enumerate(ticker)
            for group in LOOK_ALIKE if letter in group for other in group if other != letter}


def correct_misread_tickers(fiche: pd.DataFrame, lists: pd.DataFrame, notices: pd.DataFrame | None = None) -> pd.DataFrame:
    """A scan can read HAL as HAI. The row takes the ticker that printed lists give to the same
    company before and after the report, when one look-alike letter differs and no list or notice
    gives the ticker as read to this company. Common words are not enough: FIRST NATIONAL of Ohio
    is not FIRST NATIONAL of Canton. The column read_as keeps what was read."""
    confirmed: dict[str, set[str]] = defaultdict(set)
    for frame in (lists, notices) if notices is not None else (lists,):
        for ticker, company in frame[["ticker", "company"]].itertuples(index=False, name=None):
            confirmed[ticker].add(company)
    printed: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for day, ticker, company in lists[["date", "ticker", "company"]].itertuples(index=False, name=None):
        if day:
            printed[ticker][company].append(day)

    def own_word(name: str, company: str) -> bool:
        return bool((set(_start_tokens(name)) & set(_start_tokens(company))) - COMMON_FIRST_WORDS)

    def right(ticker: str, company: str, report: str) -> str:
        if ticker in confirmed and _same_company(company, sorted(confirmed[ticker])):
            return ticker
        seen = {other: [day for name, days in printed[other].items() if own_word(name, company) and _same_company(name, [company]) for day in days]
                for other in sorted(_look_alikes(ticker)) if other in printed}
        around = {other: len(d) for other, d in seen.items() if d and min(d) < report < max(d)}
        return max(around, key=around.get) if around else ticker

    return fiche.assign(read_as=fiche["ticker"],
                        ticker=[right(*row) for row in fiche[["ticker", "company", "date"]].itertuples(index=False, name=None)])


def read_fiche(path) -> pd.DataFrame:
    """The microfiche rows, corrected with the printed lists and notices that sit next to them."""
    frame = usable_fiche_rows(pd.read_parquet(path).fillna(""))
    columns = ["date", "ticker", "company"]

    def printed(*files: str) -> pd.DataFrame:
        found = [(read_lists if f == LIST_FILE else pd.read_parquet)(path.parent / f)[columns].fillna("")
                 for f in files if (path.parent / f).exists()]
        return pd.concat(found, ignore_index=True) if found else pd.DataFrame(columns=columns)

    return correct_misread_tickers(frame, printed(LIST_FILE, MAGAZINE_FILE), printed(NASD_FILE))


def directory_sightings(path=None, fiche_path=None) -> dict[str, list[tuple[int, str, str, str]]]:
    """ticker -> [(day, printed name, flag, exchange)]: NASDAQ Fact Books 1982-1992 (year-end days),
    SEC filings on microfiche 1974-1992 (report period days), public symbol lists 1990-1996
    (list days) and the NYSE's November 2000 directory (original listing days)."""
    out: dict[str, list[tuple[int, str, str, str]]] = defaultdict(list)
    path = path or config.OUT / DIRECTORY_FILE
    if path.exists():
        frame = pd.read_parquet(path, columns=["date", "ticker", "printed_name"])
        for day, ticker, name in frame.itertuples(index=False, name=None):
            out[ticker].append((_d(day), name, DIRECTORY_FLAG, "NASDAQ"))
    fiche_path = fiche_path or config.OUT / FICHE_FILE
    if fiche_path.exists():
        frame = read_fiche(fiche_path)[["date", "ticker", "company", "exchange"]]
        for day, ticker, name, exchange in frame.itertuples(index=False, name=None):
            out[ticker].append((_d(day), name, FICHE_FLAG, exchange))
    if path.parent == fiche_path.parent:            # the two other files sit next to them
        folder = path.parent
        if (folder / LIST_FILE).exists():
            frame = read_lists(folder / LIST_FILE)[["date", "ticker", "company", "exchange"]]
            for day, ticker, name, exchange in frame.itertuples(index=False, name=None):
                out[ticker].append((_d(day), name, LIST_FLAG, exchange))
        if (folder / NASD_FILE).exists():
            frame = pd.read_parquet(folder / NASD_FILE, columns=["date", "ticker", "company", "exchange"]).fillna("")
            for day, ticker, name, exchange in frame.itertuples(index=False, name=None):
                out[ticker].append((_d(day), name, NASD_FLAG, exchange))
        if (folder / MAGAZINE_FILE).exists():
            frame = pd.read_parquet(folder / MAGAZINE_FILE, columns=["date", "ticker", "company", "exchange"]).fillna("")
            for day, ticker, name, exchange in frame.itertuples(index=False, name=None):
                out[ticker].append((_d(day), name, MAGAZINE_FLAG, exchange))
        if (folder / NYSE_DATES_FILE).exists():
            frame = pd.read_parquet(folder / NYSE_DATES_FILE, columns=["listing_date", "ticker", "company"])
            for day, ticker, name in frame[frame["listing_date"].fillna("").ne("")].itertuples(index=False, name=None):
                out[ticker].append((_d(day), name, NYSE_FLAG, "NYSE"))
    return out


OBSERVED_FLAGS = {DIRECTORY_FLAG, FICHE_FLAG, LIST_FLAG, NASD_FLAG, MAGAZINE_FLAG}     # the ticker and the name were printed together that day
WEAK_OWNER_SOURCES = YEAR_SOURCES | SEARCH_SOURCES | {"prospectus_424b"}          # owner read from a filing's text


def drop_sandwiched_weak_claims(claims: pd.DataFrame, sightings: dict, names: dict) -> pd.DataFrame:
    """Drop an owner read from a filing's text (10-K sentence, full-text search) when the
    same other company is printed on the ticker before it and holds the ticker after it:
    a 1990-1996 list shows DEERE & CO on DE and Deere holds DE from 2003, so a 10-K-derived
    owner of DE for 1996-2003 is a misread. The NYSE listing date is not used here: it
    assumes the ticker never changed, which is the very thing a real earlier owner refutes."""
    weak_rows = claims["source"].isin(WEAK_OWNER_SOURCES)
    tickers = set(claims.loc[weak_rows, "ticker"]) & set(sightings)
    drop: list = []
    for ticker, rows in claims[claims["ticker"].isin(tickers)].groupby("ticker"):
        weak = rows[rows["source"].isin(WEAK_OWNER_SOURCES)]
        strong = rows[~rows["source"].isin(WEAK_OWNER_SOURCES | UNDATED_SOURCES | PRE_EDGAR_SOURCES)]
        printed = [(day, name) for day, name, *rest in sightings[ticker] if not rest or rest[0] in OBSERVED_FLAGS]
        for issuer, own in strong.groupby("issuer"):
            known = list(own["name"].unique()) + (names.get(issuer) or [])
            seen = [day for day, name in printed if _same_company(name, known)]
            if not seen:
                continue
            between = weak[(weak["issuer"] != issuer) & (weak["start"] > min(seen)) & (weak["start"] < own["start"].min())]
            drop += [index for index, name in zip(between.index, between["name"]) if not _possibly_same(name, known)]
    return claims.drop(index=sorted(set(drop)))


def ticker_fits_name(ticker: str, name: str) -> bool:
    """True when the ticker's letters appear in order in the company name, starting with
    the first letter of one of its words ("LIZC" in "LIZ CLAIBORNE", "FUR" in "FIRST UNION
    REAL ESTATE"). A cheap guard against a symbol read on the wrong document."""
    words = re.sub(r"[^A-Z ]", " ", name.upper()).split()
    for first in range(len(words)):
        if not words[first].startswith(ticker[0]):
            continue
        letters, at = " ".join(words[first:]), 0
        for wanted in ticker:
            at = letters.find(wanted, at) + 1
            if not at:
                break
        else:
            return True
    return False


COMMON_FIRST_WORDS = frozenset("""FIRST AMERICAN NATIONAL UNITED GENERAL NEW INTERNATIONAL NORTH SOUTH WEST EAST
    NORTHERN SOUTHERN WESTERN EASTERN CENTRAL PACIFIC ATLANTIC STANDARD UNIVERSAL GLOBAL ADVANCED APPLIED ALLIED
    ASSOCIATED CONSOLIDATED CONTINENTAL COMMUNITY CITIZENS PEOPLES SECURITY HOME FEDERAL BANK THE US""".split())
POSSIBLY_SAME_SCORE = 0.60


def _possibly_same(printed: str, known: list[str]) -> bool:
    """Looser than _same_company: the names share a distinctive first word ("TYCO
    LABORATORIES" / "TYCO INTERNATIONAL") or score 0.60. Used to hold back a new issuer
    when the company may simply have been renamed; never used to assert identity."""
    mine = list(_norm_tokens(str(printed or "")))
    for other in dict.fromkeys(known):
        theirs = list(_norm_tokens(SEC_NAME_TAG.sub("", str(other or ""))))
        if mine and theirs and mine[0] == theirs[0] and mine[0] not in COMMON_FIRST_WORDS:
            return True
        if mine and theirs and _share_a_word(mine, theirs) and _name_score(str(printed), str(other)) >= POSSIBLY_SAME_SCORE:
            return True
    return False


@lru_cache(maxsize=None)
def _norm_tokens(name: str) -> tuple[str, ...]:
    return tuple(matching.normalize_name(name).split())


@lru_cache(maxsize=2_000_000)
def _name_score(a: str, b: str) -> float:
    return matching.name_score(a, b)


def _share_a_word(mine: list[str], theirs: list[str]) -> bool:
    """A distinctive word in common, or first words where one abbreviates the other
    ("AMER" / "AMERICAN"). The name score works on characters and alone would pair
    "EXXON" with "INTREXON" and "PAN AM" with "PN SMART ENERGY"."""
    if (set(mine) & set(theirs)) - COMMON_FIRST_WORDS:
        return True
    a, b = mine[0], theirs[0]
    return min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a))


RENAME_GAP_DAYS = 3 * 365
DATED_FILES_START = "2003-10-02"   # first day of the dated daily ticker files


def _unknown_owners(frame: pd.DataFrame, known: dict, known_ciks: dict, first_known: dict):
    """(ticker, owner) for companies a pre-EDGAR source gives under a ticker and that no
    other source knows there. An owner groups the spellings of one company and keeps only
    the days before the ticker's first claim from the other sources."""
    for ticker, group in frame.groupby("ticker", sort=True):
        owners: list[dict] = []                    # spellings of one company are one owner
        for rec in group.sort_values("date", kind="stable").itertuples(index=False):
            # spellings of one company on one ticker ("ROHR INDS INC", "ROHR INDUSTRIES") are one owner
            owner = next((o for o in owners if _same_company(rec.company, o["names"])
                          or _possibly_same(rec.company, o["names"][-3:])), None)
            if owner is None:
                owner = {"names": [], "cik": "", "days": set(), "items": set(), "exchange": rec.exchange}
                owners.append(owner)
            owner["names"].append(rec.company)
            owner["cik"] = owner["cik"] or rec.cik
            owner["exchange"] = owner["exchange"] or rec.exchange
            owner["days"].add(rec.date)
            owner["items"].add(rec.item)
        for owner in owners:
            name = owner["names"][0]
            if not owner["exchange"] or not (ticker_fits_name(ticker, name) or len(owner["items"]) >= 2):
                continue
            owner["other_days"] = sorted(set().union(*[o["days"] for o in owners if o is not owner]))
            spellings = set(owner["names"])
            # a loose name match means "maybe the same company renamed" only when the known
            # holders start soon after the printed days, counting from the start of the dated
            # files when the lists are older (Tyco Laboratories 1990 / Tyco International 1996 may
            # be one company; Mobil Corp, lists to 1999, is not Mobilicom, MOB from 2022)
            seen_until = max(max(_d(day) for day in owner["days"]), _d(DATED_FILES_START))
            near = first_known.get(ticker, 10 ** 9) <= seen_until + RENAME_GAP_DAYS
            if (owner["cik"] and owner["cik"] in known_ciks[ticker]) or any(
                    _same_company(n, known[ticker]) or (near and _possibly_same(n, known[ticker])) for n in spellings):
                continue                           # known, or maybe the same company renamed: no new issuer
            owner["days"] = {day for day in owner["days"] if _d(day) < first_known.get(ticker, 10 ** 9)}
            if owner["days"]:
                yield ticker, owner


def _claim_row(source: str, weight: float, ticker: str, owner: dict, first: str, last: str, n_obs: int) -> dict:
    name = owner["names"][0]
    return {"source": source, "ticker": ticker, "cik": owner["cik"], "figi": "",
            "key_name": "" if owner["cik"] else name.upper(), "name": name, "exchange": owner["exchange"],
            "sec_type": "", "first_seen": first, "last_seen": last, "n_obs": n_obs, "weight": weight,
            "raw_claim_cik": owner["cik"]}


def _day_runs(days: list[str], other_days: list[str]) -> list[list[str]]:
    """Days grouped into runs; a run stops where another company is printed on the ticker
    between two of its days."""
    runs: list[list[str]] = []
    for day in sorted(days):
        if runs and not any(runs[-1][-1] < other < day for other in other_days):
            runs[-1].append(day)
        else:
            runs.append([day])
    return runs


def fiche_claims(claims: pd.DataFrame, names: dict, path=None, list_path=None, nasd_path=None) -> pd.DataFrame:
    """Claims for companies the other sources do not know under a ticker: firms that died
    or changed symbol before the other sources start. Two pre-EDGAR sources feed it.

    - Microfiche (1974-1992): a claim over the year ending on the report date.
    - Symbol lists (1990-1996): a claim from the first to the last list that prints the
      pair, cut where a list in between prints another company on the ticker.

    Conditions, for both: (a) the row (for lists: one of the lists) names the exchange, (b) the ticker fits the company
    name or two documents give the pair, (c) no known owner of the ticker has a matching
    or possibly matching name, (d) the day is before the ticker's first other claim."""
    known: dict[str, list[str]] = defaultdict(list)
    known_ciks: dict[str, set] = defaultdict(set)
    for ticker, issuer, name, cik in claims[["ticker", "issuer", "name", "cik"]].drop_duplicates().itertuples(index=False, name=None):
        known[ticker] += [name] + (names.get(issuer) or [])
        known_ciks[ticker].add(cik)
    known = defaultdict(list, {t: list(dict.fromkeys(v)) for t, v in known.items()})   # one entry per name
    first_known = claims.groupby("ticker")["start"].min().to_dict() if len(claims) else {}
    rows = []
    path = path or config.OUT / FICHE_FILE
    if path.exists():
        frame = read_fiche(path)
        frame = frame[frame["exchange"].ne("") & frame["date"].ne("")]
        as_read = frame["ticker"].eq(frame["read_as"])
        corrected = {ticker: rows for ticker, rows in frame[~as_read].groupby("ticker")}
        for ticker, owner in _unknown_owners(frame[as_read], known, known_ciks, first_known):
            # a corrected ticker adds its year to an owner but makes none: the lists before and after give the whole period
            more = corrected[ticker][["date", "company"]].itertuples(index=False, name=None) if ticker in corrected else ()
            years = owner["days"] | {day for day, company in more if _same_company(company, owner["names"]) and _d(day) < first_known.get(ticker, 10 ** 9)}
            for day in sorted(years):
                rows.append(_claim_row(FICHE_SOURCE, FICHE_WEIGHT, ticker, owner, _shift(day, -FICHE_YEAR_DAYS), day, 1))
            known[ticker] = known[ticker] + list(dict.fromkeys(owner["names"]))   # the lists must not re-create it
    list_path = list_path or config.OUT / LIST_FILE
    if list_path.exists():
        frame = read_lists(list_path)
        frame = frame[frame["date"].ne("")]
        for ticker, owner in _unknown_owners(frame, known, known_ciks, first_known):
            for run in _day_runs(list(owner["days"]), owner["other_days"]):
                rows.append(_claim_row(LIST_SOURCE, LIST_WEIGHT, ticker, owner, run[0], run[-1], len(run)))
    nasd_path = nasd_path or list_path.parent / NASD_FILE
    if nasd_path.exists():
        frame = pd.read_parquet(nasd_path).fillna("")
        frame = frame[frame["date"].ne("")]
        for ticker, owner in _unknown_owners(frame, known, known_ciks, first_known):
            for run in _day_runs(list(owner["days"]), owner["other_days"]):
                rows.append(_claim_row(NASD_SOURCE, NASD_WEIGHT, ticker, owner, run[0], run[-1], len(run)))
    out = pd.DataFrame(rows).reindex(columns=claims.columns)
    if out.empty:
        return out
    for column in claims.columns:                  # same defaults as the other sources
        if out[column].isna().all():
            out[column] = False if claims[column].dtype == bool or column == "cik_lifetime_heuristic" else ""
    out["issuer"] = [issuer_id(c, "", n) for c, n in zip(out["cik"], out["name"])]
    out["start"] = out["first_seen"].map(_d)
    out["end"] = out["last_seen"].map(_d)
    return out


SEC_NAME_TAG = re.compile(r"\s*(?:/[A-Z]{2,3}/?|/NEW/?|\(NEW\))\s*$", re.I)   # EDGAR state / "new" tags


STRICT_START_SCORE = 0.85       # start extensions move dates by decades: no substring matches
_FILLER = {"OF", "AND", "THE"}
NEW_CIK_FROM = 1_000_000        # CIKs from here were assigned from about 1995: a new registrant
OLD_NYSE_LISTING = "1997-01-01"  # an older NYSE listing date needs a list or microfiche on the same symbol


ABBREVIATIONS = {   # list and vendor abbreviations -> the word in SEC names
    "INDS": "INDUSTRIES", "IND": "INDUSTRIES", "INTL": "INTERNATIONAL", "INTERNATL": "INTERNATIONAL",
    "MGMT": "MANAGEMENT", "MGT": "MANAGEMENT", "TECH": "TECHNOLOGIES", "TECHS": "TECHNOLOGIES",
    "TECHNOLOGY": "TECHNOLOGIES", "FINL": "FINANCIAL", "FINAN": "FINANCIAL", "SVCS": "SERVICES",
    "SVC": "SERVICES", "SERV": "SERVICES", "COMMUN": "COMMUNICATIONS", "COMM": "COMMUNICATIONS",
    "COMMS": "COMMUNICATIONS", "MTR": "MOTOR", "MTRS": "MOTORS", "ELEC": "ELECTRIC", "ELECS": "ELECTRONICS",
    "ELECTRS": "ELECTRONICS", "NATL": "NATIONAL", "AMER": "AMERICA", "PPTYS": "PROPERTIES",
    "PROPS": "PROPERTIES", "SYS": "SYSTEMS", "SYST": "SYSTEMS", "LABS": "LABORATORIES", "LAB": "LABORATORIES",
    "PHARM": "PHARMACEUTICALS", "PHARMS": "PHARMACEUTICALS", "PHARMACEUTICAL": "PHARMACEUTICALS",
    "RES": "RESOURCES", "RESRCS": "RESOURCES", "ENTMT": "ENTERTAINMENT", "ENTMNT": "ENTERTAINMENT",
    "CHEM": "CHEMICAL", "CHEMS": "CHEMICALS", "MFG": "MANUFACTURING", "PRODS": "PRODUCTS", "PROD": "PRODUCTS",
    "ENTERPR": "ENTERPRISES", "ENTERS": "ENTERPRISES", "DEV": "DEVELOPMENT", "DEVL": "DEVELOPMENT",
    "INVT": "INVESTMENT", "INVTS": "INVESTMENTS", "ASSN": "ASSOCIATION", "ASSOC": "ASSOCIATES",
    "BANCSHS": "BANCSHARES", "BANCSHRS": "BANCSHARES", "SVGS": "SAVINGS", "SAV": "SAVINGS",
    "CNSLTNTS": "CONSULTANTS", "CONSLT": "CONSULTANTS", "DIST": "DISTRIBUTION", "EQUIP": "EQUIPMENT",
    "INSTRS": "INSTRUMENTS", "INSTR": "INSTRUMENTS", "INS": "INSURANCE", "MED": "MEDICAL",
    "TEL": "TELEPHONE", "TELECOMMUN": "TELECOMMUNICATIONS", "TRANSN": "TRANSPORTATION", "UTILS": "UTILITIES",
    "BK": "BANK", "BKS": "BANKS", "MINES": "MINING", "MNG": "MINING", "MTG": "MORTGAGE", "RLTY": "REALTY",
    "STRS": "STORES", "HLTH": "HEALTH", "HLTHCARE": "HEALTHCARE", "SCIENTIF": "SCIENTIFIC", "SCI": "SCIENTIFIC",
    "CTR": "CENTER", "CTRS": "CENTERS", "ENGR": "ENGINEERING", "ENGRG": "ENGINEERING", "GEN": "GENERAL",
    "SOUTHN": "SOUTHERN", "NORTHN": "NORTHERN", "WESTN": "WESTERN", "EASTN": "EASTERN",
}


@lru_cache(maxsize=None)
def _start_tokens_cached(name: str) -> tuple[str, ...]:
    raw = [t for t in matching.normalize_name(SEC_NAME_TAG.sub("", name)).split() if t not in _FILLER]
    joined: list[str] = []                         # "T S R" -> "TSR", "U S WIRELESS" -> "US WIRELESS"
    run = ""
    for t in raw:
        if len(t) == 1 and t.isalpha():
            run += t
            continue
        if run:
            joined.append(run)
            run = ""
        joined.append(t)
    if run:
        joined.append(run)
    return tuple(ABBREVIATIONS.get(t, t) for t in joined)


def _initials(tokens: list[str]) -> str:
    return "".join(t[0] for t in tokens)


def _start_tokens(name: str) -> list[str]:
    return list(_start_tokens_cached(str(name or "")))


@lru_cache(maxsize=2_000_000)
def _token_set(a: str, b: str) -> float:
    return fuzz.token_set_ratio(a, b) / 100


def _first_words_agree(a: str, b: str) -> bool:
    """FORD = FORD; INTL ~ INTERNATIONAL (abbreviation: same first three letters, one short)."""
    if a == b:
        return True
    return min(len(a), len(b)) >= 3 and a[:3] == b[:3] and (a.startswith(b) or b.startswith(a) or min(len(a), len(b)) <= 5)


def _same_company(printed: str, known: list[str]) -> bool:
    """Strict name match for start dates (audit 2026-11-15). A one-word name must equal the
    other name; the first words must agree; and the token-set score must reach
    STRICT_START_SCORE. No partial (substring) score: BALL is not BALLSTON SPA BANK, AIRO is
    not AIRONET, ELECTRONIC ARTS is not ELECTRONIC ASSOCIATES."""
    mine = _start_tokens(printed)
    if not mine:
        return False
    for other in dict.fromkeys(known):
        theirs = _start_tokens(other)
        if not theirs:
            continue
        if "".join(mine) == "".join(theirs):
            return True                            # PURECYCLE = PURE CYCLE
        if (len(mine) == 1 and len(theirs) >= 2 and mine[0] == _initials(theirs)) or \
                (len(theirs) == 1 and len(mine) >= 2 and theirs[0] == _initials(mine)):
            return True                            # IBM = INTERNATIONAL BUSINESS MACHINES
        if min(len(mine), len(theirs)) < 2:
            continue
        if not _first_words_agree(mine[0], theirs[0]):
            continue
        if _token_set(" ".join(mine), " ".join(theirs)) >= STRICT_START_SCORE:
            return True
    return False


def sec_dated_names() -> dict[str, list[tuple[int, int, str]]]:
    """cik -> [(from, to, name)] from the SEC name history."""
    path = config.OUT / "sec_name_history.parquet"
    if not path.exists():
        return {}
    out: dict[str, list] = defaultdict(list)
    for cik, name, a, b in pd.read_parquet(path, columns=["cik", "name", "from", "to"]).itertuples(index=False):
        if not name or not isinstance(a, str) or not a:
            continue
        out[str(cik)].append((_d(a), _d(b) if isinstance(b, str) and b else _d("2100-01-01"), name))
    return out


def _names_at(issuer: str, day: int, mine: list[str], dated_names: dict | None) -> list[str]:
    """Names an issuer had around `day`. Before its SEC history starts, only its earliest
    recorded name counts: a successor's later name must not inherit a predecessor's symbol
    (JPMorgan Chase was Chemical Banking in 1994; 'Morgan J P & Co' is another company)."""
    hist = (dated_names or {}).get(issuer)
    if not hist:
        return mine
    first = min(a for a, _, _ in hist)
    last = max(b for _, b, _ in hist)              # the SEC file dates former names only:
    current = [n for n in mine if day >= last - 365]   # the current name runs from the last change on
    return [n for a, b, n in hist if (a == first or a - 365 <= day) and day <= b + 3 * 365] + current


def _sibling_ticker(a: str, b: str) -> bool:
    ra, rb = re.split(r"[.\-/ ]", a)[0], re.split(r"[.\-/ ]", b)[0]
    return ra == rb or (abs(len(ra) - len(rb)) == 1 and (ra.startswith(rb) or rb.startswith(ra)))


def start_floor(ticker: str, seg: dict, cik_spans: dict | None, lifetimes: dict | None) -> int | None:
    """Earliest day a start extension may reach: after any other (non share-class) ticker the
    same CIK used before the period (EA after ERTS, JPM after CMB), and not long before a new
    registrant's first filing (a 1996 CIK cannot hold a symbol from 1964)."""
    cik = seg["issuer"] if str(seg["issuer"]).isdigit() else ""
    if not cik:
        return None
    floor = None
    for other, a, b in (cik_spans or {}).get(cik, []):
        if other == ticker or _sibling_ticker(other, ticker) or a >= seg["lo"]:
            continue
        f = min(b, seg["lo"] - 1) + 1
        floor = f if floor is None else max(floor, f)
    life = (lifetimes or {}).get(cik)
    if life and (life[0] >= LIFETIME_FLOOR or int(cik) >= NEW_CIK_FROM):
        f = _d(life[0]) - BEFORE_FIRST_FILING_DAYS
        floor = f if floor is None else max(floor, f)
    return floor


START_KEYS = ("lo", "lo_min", "ipo_start", "directory_start", "directory_exchange",
              "verified_transition_date", "verified_transition_url", "verified_transition_basis")


def rejoin_same_issuer(segs: list[dict]) -> list[dict]:
    """Start extensions can bring a later period of the same issuer within the bridge of the
    earlier one (MSFT: 10-K years 1986-1995, then lists from 1996): one period again.
    Returns new dicts; the start comes from the earlier period, the end from the later one."""
    out: list[dict] = []
    for seg in segs:
        prev = out[-1] if out else None
        if prev and prev["issuer"] == seg["issuer"] and 0 < seg["lo"] - prev["hi"] <= MAX_BRIDGE_DAYS:
            joined = {k: v for k, v in seg.items() if k not in START_KEYS}
            joined.update({k: prev[k] for k in START_KEYS if k in prev})
            joined["sources"] = set(prev["sources"]) | set(seg["sources"])
            joined["conflict_days"] = prev.get("conflict_days", 0) + seg.get("conflict_days", 0)
            joined["inferred_days"] = prev["inferred_days"] + seg["inferred_days"] + seg["lo"] - prev["hi"] - 1
            out[-1] = joined
        else:
            out.append(dict(seg))
    return out


def _misprinted(printed: str, known: list[str]) -> bool:
    """The first word is long and one letter is wrong, missing or added: "HALIBURTON" for
    "HALLIBURTON". It can also be another company (MEDIPLEX, MEDIAPLEX), so such a row never
    gives a start: the search only goes on, until a list prints the right name again."""
    mine = _start_tokens(printed)[:1]
    for other in dict.fromkeys(known):
        theirs = _start_tokens(other)[:1]
        if mine and theirs and not {*mine, *theirs} & COMMON_FIRST_WORDS \
                and min(len(mine[0]), len(theirs[0])) >= MISPRINT_LETTERS and Levenshtein.distance(mine[0], theirs[0]) == 1:
            return True
    return False


def _documented_start(s: dict) -> bool:
    """Only the new issuer's first day of a verified transition is a documented start."""
    d = s.get("verified_transition_date")
    return bool(d) and _d(d) == s["lo"]


def start_from_directory(ticker: str, segs: list[dict], sightings: dict, names: dict,
                         floor: int | None = None, dated_names: dict | None = None) -> None:
    """Move the first known start back to the earliest directory, microfiche report, symbol
    list or NYSE listing date that gives the same symbol with a matching company name, without
    going past a symbol list that shows another company on the symbol. The symbol was in use on that day; when it
    was first used is still unknown, so the start stays left-censored."""
    if not segs or ticker not in sightings:
        return
    s = segs[0]
    if _documented_start(s):
        return                                     # a documented start is not moved
    mine = names.get(s["issuer"]) or []
    best, exchange = None, ""
    old_listing = _d(OLD_NYSE_LISTING)
    for day, name, *rest in sorted(sightings[ticker], reverse=True):      # walk back in time
        if day >= s["lo"]:
            continue
        if floor is not None and day < floor:
            break                                  # another ticker of this issuer, or before the CIK existed
        kind = rest[0] if rest else DIRECTORY_FLAG
        if kind == NYSE_FLAG and day < old_listing and best is None:
            continue                               # an old listing date alone may belong to a predecessor
        if _same_company(name, _names_at(s["issuer"], day, mine, dated_names)):
            best = (day, kind)
            exchange = exchange or (rest[1] if len(rest) > 1 else "")      # the one nearest to the known period
        elif kind in SNAPSHOT_FLAGS and not _possibly_same(name, mine) and not _misprinted(name, mine):
            break                                  # a list shows another company on the symbol then
    if best:
        s["inferred_days"] += s["lo"] - best[0]
        s["lo"] = s["lo_min"] = best[0]
        s["directory_start"] = best[1]
        s["directory_exchange"] = exchange


def start_from_ipo(ticker: str, segs: list[dict], ipos: dict, names: dict,
                   floor: int | None = None, dated_names: dict | None = None) -> None:
    """The first known period can start at an IPO-list date proxy when the list gives
    the same ticker and a matching company name. Observations start years after many
    listings (EDGAR starts in 1993), so the first observed day is not the first trading day.
    The days between the IPO and the first observation are inferred, not observed.
    An IPO pricing/registration date is not necessarily a first trading date;
    explicit issuer/ticker start constraints are applied after this fallback.
    """
    if not segs or ticker not in ipos:
        return
    s = segs[0]
    if _documented_start(s):
        return                                     # a documented start is not moved
    mine = names.get(s["issuer"]) or []
    year_start = bool(s["sources"]) and set(s["sources"]) <= YEAR_SOURCES and _iso(s["lo"]).endswith("-01-01")
    for day, name in sorted(ipos[ticker], reverse=True):
        earlier = day <= s["lo"]
        inside = year_start and _iso(day)[:4] == _iso(s["lo"])[:4] and day <= s["hi"]
        if not (earlier or inside):
            continue
        if floor is not None and day < floor:
            return
        if _same_company(name, _names_at(s["issuer"], day, mine, dated_names)):
            if day < s["lo"]:
                s["inferred_days"] += s["lo"] - day
            s["lo"] = s["lo_min"] = day
            s["ipo_start"] = True
            return
        if earlier and not inside:
            return                                 # the nearest earlier IPO is another company: older ones too


def still_listed(last_snapshot: int) -> dict[str, list[str]]:
    """ticker -> names in today's name-only directories (Nasdaq daily, rreichel3)."""
    out: dict[str, list[str]] = defaultdict(list)
    for src in ALIVE_SOURCES:
        r = load_runs(src)
        if r.empty:
            continue
        r = r[r["last_seen"].map(_d) >= last_snapshot - 8]          # rr is weekly
        for t, n in zip(r["ticker"], r["name"]):
            out[t].append(n)
    return out


def _extend_censored(ticker: str, segs: list[dict], censored: dict, alive: dict, names: dict,
                     last_snapshot: int) -> None:
    """A last segment that ends only because a backfill source ends (Massive history stops
    at its last quarterly date) stays open when today's directory still lists the ticker
    under a matching name."""
    if not segs or ticker not in alive:
        return
    s = segs[-1]
    if s["hi"] >= last_snapshot - ACTIVE_TOLERANCE_DAYS:
        return
    if last_snapshot - s["hi"] > MAX_BRIDGE_DAYS:
        return                              # one old snapshot cannot prove decades of continuity
    if not any(src in censored and s["hi"] >= censored[src] - ACTIVE_TOLERANCE_DAYS for src in s["sources"]):
        return
    mine = names.get(s["issuer"]) or []
    if any(matching.name_score(a, b) >= matching.MATCH_THRESHOLD for a in alive[ticker] for b in mine):
        s["inferred_days"] += last_snapshot - s["hi"]
        s["hi"] = s["hi_max"] = last_snapshot


def _finalize_identity(identity: pd.DataFrame, last_snapshot: int,
                       last_seen: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Derive summary metrics only after all identity/evidence enrichment.

    Filling a formerly missing CIK can collapse two provisional issuer ids.  Name
    directories can also add sources.  Summaries computed before those steps
    disagree with the released identity table, so recompute from the final rows.
    """
    identity = identity.copy(deep=False)
    if "identity_quality_flags" not in identity:
        identity["identity_quality_flags"] = ""
    if "boundary_basis" not in identity:
        identity["boundary_basis"] = "observation_bounds"
    # Arrow strings are immutable: thousands of .loc/.at writes repeatedly copy
    # whole columns.  Work in positional Python buffers and replace each output
    # column once, including when the caller has a custom/non-unique index.
    fields = ["ticker", "segment", "issuer_id", "names_seen", "valid_from", "valid_to", "valid_to_max",
              "is_active", "sources", "conflict_days", "n_obs", "identity_quality_flags", "boundary_basis"]
    if "verified_transition_date" in identity:
        fields.append("verified_transition_date")
    all_records = identity[fields].to_dict("records")
    count = len(all_records)
    relation_values, source_counts, family_counts = [""] * count, [0] * count, [0] * count
    confidence_values = [0.0] * count
    boundary_values = [r["boundary_basis"] for r in all_records]
    ordered = sorted(range(count), key=lambda i: (all_records[i]["ticker"], all_records[i]["valid_from"],
                                                  all_records[i]["segment"]))
    summary = []
    for ticker, positions_iter in groupby(ordered, key=lambda i: all_records[i]["ticker"]):
        positions = list(positions_iter)
        relations = [""]
        records = [all_records[i] for i in positions]
        parents = {str(r["issuer_id"]): str(r["issuer_id"]) for r in records}

        def root(issuer):
            while parents[issuer] != issuer:
                parents[issuer] = parents[parents[issuer]]
                issuer = parents[issuer]
            return issuer

        for a, b in zip(records, records[1:]):
            relation = ("same_issuer" if a["issuer_id"] == b["issuer_id"] else
                        _relation(str(a["names_seen"]).split(" | "), str(b["names_seen"]).split(" | ")))
            relations.append(relation)
            if relation == "successor":
                parents[root(str(b["issuer_id"]))] = root(str(a["issuer_id"]))
        source_sets = [set(filter(None, str(r["sources"]).split(","))) for r in records]
        family_sets = [source_families(s) for s in source_sets]
        for pos, row, srcs, families, relation in zip(positions, records, source_sets, family_sets, relations):
            relation_values[pos] = relation
            source_counts[pos] = len(srcs)
            family_counts[pos] = len(families)
            seg = {"lo": _d(row["valid_from"]),
                   "hi": last_snapshot if row["is_active"] else _d(row["valid_to"]),
                   "sources": srcs, "conflict_days": row["conflict_days"]}
            confidence = _confidence(seg, int(row["n_obs"]))
            if "undated_last_ticker" in str(row["identity_quality_flags"]).split(","):
                confidence = min(confidence, UNDATED_CONFIDENCE_CAP)
            if "last_ticker_observed_dates" in str(row["identity_quality_flags"]).split(","):
                confidence = min(confidence, OBSERVED_CONFIDENCE_CAP)
            if "cik_lifetime_heuristic" in str(row["identity_quality_flags"]).split(","):
                confidence = min(confidence, LIFETIME_HEURISTIC_CONFIDENCE_CAP)
                if not row.get("verified_transition_date"):
                    boundary_values[pos] = "filing_coverage_heuristic"
            confidence_values[pos] = confidence
        n_iss = len(parents)
        n_comp = len({root(x) for x in parents})
        gaps = sum(max(0, _d(r["valid_to_max"]) - _d(r["valid_to"]))
                   for r in records[:-1] if r["valid_to"] and r["valid_to_max"])
        conflict = sum(r["conflict_days"] for r in records)
        single = sum(len(s) == 1 for s in source_sets) / len(records)
        single_family = sum(len(s) == 1 for s in family_sets) / len(records)
        summary.append({
            "ticker": ticker, "n_issuers": n_iss, "n_companies": n_comp, "n_segments": len(records),
            "first_seen": records[0]["valid_from"], "last_seen": max(last_seen.get(ticker) or "", _iso(max(_d(r["valid_to"]) if r["valid_to"] else last_snapshot for r in records))),
            "is_active": any(bool(r["is_active"]) for r in records),
            "reused": n_comp > 1, "cik_changed": n_iss > n_comp,
            "boundary_gap_days": gaps, "conflict_days": conflict,
            "single_source_share": round(single, 3),
            "single_source_family_share": round(single_family, 3),
            "collision_risk_score": collision_risk(n_iss, gaps, conflict, single_family, n_comp),
        })
    identity["relation_to_previous"] = relation_values
    identity["n_sources"] = pd.array(source_counts, dtype="int64")
    identity["n_source_families"] = pd.array(family_counts, dtype="int64")
    identity["boundary_basis"] = boundary_values
    identity["confidence"] = confidence_values
    return identity, pd.DataFrame(summary)


def _claim_quality_metadata(flagged_spans, segment: dict) -> dict[str, str]:
    """Expose synthetic filing-coverage splits instead of presenting exact dates.

    First/last EDGAR filings do not establish legal entity creation or expiry.
    The existing lifetime check is a screening heuristic; even a winning issuer
    backed by other sources must disclose when its period overlaps that screen.
    """
    heuristic = any(start <= segment["hi"] and end >= segment["lo"] for start, end in flagged_spans)
    if heuristic and not segment.get("verified_transition_date"):
        return {"identity_quality_flags": "cik_lifetime_heuristic", "boundary_basis": "filing_coverage_heuristic"}
    if segment.get("verified_transition_date"):
        return {"identity_quality_flags": "cik_lifetime_heuristic" if heuristic else "",
                "boundary_basis": "primary_verified_corporate_effective_date",
                "verified_transition_date": segment["verified_transition_date"],
                "verified_transition_url": segment["verified_transition_url"],
                "verified_transition_basis": segment["verified_transition_basis"]}
    basis = "observed_with_inferred_continuity" if segment.get("inferred_days", 0) else "observation_bounds"
    if segment.get("end_reason"):
        basis += ";event_adjusted_end"
    return {"identity_quality_flags": "", "boundary_basis": basis}


def _issuer_key(cik: str, figi: str, name: str) -> str:
    if cik:
        return cik
    return f"FIGI:{figi}" if figi else listing.name_key(f"NAME:{matching.normalize_name(name)}", name)


def _number_by_name():
    """Function (name, first day, last day) -> SEC number, '' unless one filer of these years has that name."""
    lifetimes, by_name = sec_lifetimes(), defaultdict(set)
    for cik, names in sec_names_by_cik().items():
        for name in names:
            by_name[permanent_id.clean_name(name)].add(cik)

    def find(name: str, first: str, last: str) -> str:
        key = permanent_id.clean_name(name)
        found = [c for c in by_name.get(key, ()) if len(key) > 3 and c in lifetimes and lifetimes[c][0] <= last and lifetimes[c][1] >= first]
        return found[0] if len(found) == 1 else ""
    return find


def _dated_sightings() -> dict[str, list[tuple[str, str, str, str]]]:
    """ticker -> (first day, last day, SEC number, name) in every source that carries a date."""
    frames = []
    for path in sorted(config.RUNS.glob("*.parquet")):
        if path.stem != "openfigi_last":                # last known ticker, without a date
            frames.append(pd.read_parquet(path, columns=["ticker", "first_seen", "last_seen", "cik", "name"]))
    path = config.OUT / "symbol_list_sightings.parquet"
    if path.exists():
        lists = pd.read_parquet(path, columns=["ticker", "date", "cik", "company"])
        day = lists["date"].astype(str).str[:10]
        frames.append(pd.DataFrame({"ticker": lists["ticker"], "first_seen": day, "last_seen": day, "cik": lists["cik"], "name": lists["company"]}))
    seen: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
    for frame in frames:
        for ticker, first, last, cik, name in frame.fillna("").astype(str).itertuples(index=False):
            seen[ticker].append((first, last, cik, name))
    return seen


def _sic_codes() -> dict[str, str]:
    path = config.OUT / "sec_issuers.parquet"
    if not path.exists():
        return {}
    frame = pd.read_parquet(path, columns=["cik", "sic"]).fillna("").astype(str)
    return dict(zip(frame["cik"], frame["sic"]))


def _registered_funds() -> frozenset[str]:
    path = config.ROOT / "data" / "reference" / "registered_funds.csv"
    return frozenset(pd.read_csv(path, dtype=str)["cik"]) if path.exists() else frozenset()


def _not_stocks() -> dict[tuple[str, str], str]:
    path = config.ROOT / "data" / "reference" / "not_stocks.csv"
    if not path.exists():
        return {}
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    return dict(zip(zip(d["ticker"], d["issuer_id"]), d["kind"]))


def correct_listings(identity: pd.DataFrame) -> pd.DataFrame:
    """Security type, exchange by date, ticker changes and trading dates (see listing.py)."""
    directory = load_runs("nasdaq_daily")
    latest = directory[directory["last_seen"] == directory["last_seen"].max()] if len(directory) else directory
    seen = directory.sort_values("last_seen", kind="stable").drop_duplicates("ticker", keep="last") if len(directory) else directory
    stated = {t: (security_types.directory_class(n, k), day)
              for t, n, k, day in zip(seen["ticker"], seen["name"], seen["sec_type"], seen["last_seen"])}
    path = config.OUT / "finra_traded_runs.parquet"
    traded = pd.read_parquet(path) if path.exists() else pd.DataFrame(
        columns=["venue", "ticker", "first_date", "last_date", "n_days"])
    history = listing.load_history(config.RAW / "massive_hist", config.OUT / listing.HISTORY)
    printed = listing.compile_printed_lists(config.OUT / "symbol_list_sightings.parquet")
    later = listing.venue_spans(history, [load_runs(s) for s in listing.DATED_SOURCES])
    path = config.ROOT / "data" / "reference" / "exchanges_by_hand.csv"
    by_hand = pd.read_csv(path, dtype=str, keep_default_na=False)[["ticker", "group", "first", "last"]] if path.exists() else printed.iloc[:0]
    history = pd.concat([history, printed, by_hand], ignore_index=True)
    lists = load_runs("massive_hist")
    on_list: dict[str, list[tuple]] = defaultdict(list)
    named: dict[str, list[tuple]] = defaultdict(list)       # the same, with the printed lists of 1990 to 2004
    for ticker, first, last, name in lists[["ticker", "first_seen", "last_seen", "name"]].itertuples(index=False):
        on_list[ticker].append((first, last, "", name or ""))
        named[ticker].append((first, last, "", name or ""))
    path = config.OUT / "symbol_list_sightings.parquet"
    if path.exists():
        for ticker, day, name in pd.read_parquet(path, columns=["ticker", "date", "company"]).astype(str).itertuples(index=False):
            named[ticker].append((day[:10], day[:10], "", name))
    identity = listing.name_keys(identity)
    path = config.ROOT / "data" / "reference" / "sec_number_fixes.csv"
    if path.exists():
        fixes = pd.read_csv(path, dtype=str, keep_default_na=False)
        identity = cross_checks.join_periods(cross_checks.correct_numbers(identity, fixes, _issuer_key), set(fixes["ticker"]))
    identity = listing.extend_by_lists(listing.one_spelling(listing.join_dotted(identity)), lists)
    if path.exists():                                # a corrected number can make two pieces of one listing meet after the extension
        identity = cross_checks.join_periods(identity, set(fixes["ticker"]))
    identity = cross_checks.add_listed(identity, lists, _number_by_name(), _issuer_key)
    identity = cross_checks.drop_stale_symbols(identity, directory)
    identity = listing.last_market(identity, printed, later)
    settled = listing.settle_open(identity, traded, dict(zip(latest["ticker"], latest["name"])),
                                  listing.directory_names(directory, set(latest["ticker"])))
    typed = scope.annotate(cross_checks.drop_unplaced(listing.fill_exchange(settled, traded, listing.venue_spans(history, []), named)), stated, _sic_codes(),
                           _registered_funds(), _not_stocks())
    path = config.ROOT / "data" / "reference" / "checked_dates.csv"
    checks = pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else None
    dated = listing.refine(typed, history, [load_runs(s) for s in listing.DATED_SOURCES], traded,
                           dict(zip(latest["ticker"], latest["name"])), checks, _dated_sightings(),
                           {directory["first_seen"].min()} if len(directory) else set(), on_list,
                           listing.nasdaq_threshold_days(load_runs("regsho")))
    path = config.ROOT / "data" / "reference" / "next_symbols.csv"
    if path.exists():
        dated = listing.next_symbols(dated, pd.read_csv(path, dtype=str, keep_default_na=False))
    return cross_checks.number_periods(dated)


def build() -> dict[str, pd.DataFrame]:
    _progress("loading and checking issuer claims")
    claims = load_claims()
    starts = start_constraints.load()
    verified = verified_issuer_transitions()
    security_reference = (security.load_reference() if any(path.exists() for path in (
        config.DATA / "reference" / security.REFERENCE_NAME, config.OUT / security.REFERENCE_NAME)) else None)
    _progress(f"loaded {len(claims):,} issuer claims")
    vendor_check = (claims[claims["cik_check"] != ""]
                    .groupby(["vendor_cik", "name", "cik_check"]).size().rename("n_runs").reset_index())
    state = load_state()
    daily_last = [state[s]["dates"][-1] for s in DAILY_SOURCES if state.get(s, {}).get("dates")]
    last_snapshot = _d(max(daily_last)) if daily_last else claims["end"].max()
    ev = _event_index(events.load_all())
    _progress("indexing issuer names and claim metadata")
    full_names = _issuer_names(claims, None)
    sightings = directory_sightings()
    before = len(claims)
    claims = drop_sandwiched_weak_claims(claims, sightings, full_names)
    _progress(f"dropped {before - len(claims):,} text-derived owners contradicted by printed lists")
    extra = fiche_claims(claims, full_names)
    if len(extra):
        claims = pd.concat([claims, extra], ignore_index=True)
    names = _issuer_names(claims)
    obs = claims.groupby(["ticker", "issuer"])["n_obs"].sum()
    meta = _last_known(claims)

    # a hand-read primary document names the issuer and the type better than a vendor label
    # ("GOOGLE INC CLASS C" for Google's Class A years)
    curated = claims[claims["source"].eq("curated_primary")]
    if len(curated):
        best = curated.sort_values("end", kind="stable").groupby(["ticker", "issuer"]).last()
        for column in ("name", "exchange", "sec_type"):
            meta.loc[best.index, column] = best[column]

    # sec_daily says only "NYSE" for NYSE American stocks: a venue-level source (Nasdaq
    # directory, Massive MIC) naming NYSE American near the period's end wins (audit 2026-11-15)
    amex = claims[claims["exchange"].fillna("").str.upper().isin(["XASE", "AMEX", "NYSE AMERICAN"])]
    if len(amex):
        amex_end = amex.groupby(["ticker", "issuer"])["end"].max().reindex(meta.index)
        last_end = claims.groupby(["ticker", "issuer"])["end"].max().reindex(meta.index)
        coarse = meta["exchange"].isin(["NYSE", "XNYS"]) & (amex_end >= last_end - 30).fillna(False)
        meta.loc[coarse, "exchange"] = "NYSE American"
    spans = cik_ticker_spans(claims)
    lifetimes = sec_lifetimes()
    dated_names = sec_dated_names()
    alive = still_listed(last_snapshot)
    ipos = ipo_dates()
    censored = {src: int(claims.loc[claims["source"] == src, "end"].max())
                for src in BACKFILL_SOURCES if (claims["source"] == src).any()}
    heuristic_spans = defaultdict(list)
    flag_mask = claims["cik_lifetime_heuristic"].fillna(False).astype(bool)
    flagged = claims.loc[flag_mask, ["ticker", "start", "end"]]
    for ticker, start, end in flagged.itertuples(index=False, name=None):
        heuristic_spans[ticker].append((start, end))
    rows, last_seen_by_ticker = [], {}
    for ticker_number, (ticker, tc) in enumerate(claims.groupby("ticker", sort=True), start=1):
        segs = _merge(_vote(tc))
        own = {iss: list(g["name"].unique()) for iss, g in tc.groupby("issuer")}   # trusts: fund names
        _extend_censored(ticker, segs, censored, alive, own, last_snapshot)
        _pin_boundaries(ticker, segs, ev, last_snapshot, spans)
        pin_verified_issuer_transition(ticker, segs, verified, last_snapshot)
        known = {iss: own.get(iss, []) + (full_names.get(iss) or names.get(iss) or []) for iss in own}
        for k, seg_k in enumerate(segs):               # every holder, bounded by the previous one
            floor = start_floor(ticker, seg_k, spans, lifetimes)
            if k:
                floor = max(floor or 0, segs[k - 1]["hi"] + 1)
            start_from_ipo(ticker, [seg_k], ipos, known, floor, dated_names)
            if not seg_k.get("ipo_start"):            # retain one selected fallback before explicit start evidence
                start_from_directory(ticker, [seg_k], sightings, known, floor, dated_names)
            if k and seg_k["lo"] <= segs[k - 1]["hi"]:
                raise AssertionError(f"start extension overlapped the previous holder of {ticker}")
        segs[:] = rejoin_same_issuer(segs)
        start_constraints.apply(ticker, segs, tc, starts)
        for k, s in enumerate(segs):
            m = meta.loc[(ticker, s["issuer"])]
            n = int(obs.loc[(ticker, s["issuer"])])
            quality_meta = _claim_quality_metadata(heuristic_spans.get(ticker, ()), s)
            if s["sources"] and set(s["sources"]) <= UNDATED_SOURCES:
                quality_meta = {"identity_quality_flags": "undated_last_ticker",
                                "boundary_basis": "sec_filing_window_of_undated_ticker"}
            elif s["sources"] and set(s["sources"]) <= YEAR_SOURCES:
                quality_meta = {"identity_quality_flags": "report_year_dates",
                                "boundary_basis": "tenk_report_year"}
            elif s["sources"] and set(s["sources"]) <= {FICHE_SOURCE}:
                quality_meta = {"identity_quality_flags": "fiche_report_dates",
                                "boundary_basis": "sec_fiche_report_period"}
            elif s["sources"] and set(s["sources"]) <= {NASD_SOURCE}:
                quality_meta = {"identity_quality_flags": "nasd_notice_dates",
                                "boundary_basis": "nasd_notice_rows"}
            elif s["sources"] and set(s["sources"]) <= PRE_EDGAR_SOURCES:
                quality_meta = {"identity_quality_flags": "symbol_list_dates",
                                "boundary_basis": "symbol_list_snapshots"}
            elif s["sources"] and set(s["sources"]) <= {OBSERVED_SOURCE}:
                quality_meta = {"identity_quality_flags": "last_ticker_observed_dates",
                                "boundary_basis": "trading_days_finra_regsho"}
            if s.get("ipo_start") or s.get("directory_start"):
                flags = [quality_meta["identity_quality_flags"],
                         "start_from_ipo_date" if s.get("ipo_start") else s["directory_start"]]
                quality_meta = {**quality_meta, "identity_quality_flags": ",".join(filter(None, flags))}
            rows.append({
                **quality_meta,
                **start_constraints.metadata(s),
                "ticker": ticker, "segment": k + 1, "issuer_id": s["issuer"], "cik": m["cik"],
                "figi": m["figi"], "issuer_name": m["name"] or (names.get(s["issuer"]) or [""])[0],
                "names_seen": " | ".join(names.get(s["issuer"]) or []),
                "exchange": m["exchange"] or s.get("directory_exchange", ""), "sec_type": m["sec_type"],
                "vendor_cik_rejected": m["vendor_cik_rejected"],
                "valid_from": _iso(s["lo"]), "valid_to": None if s["is_active"] else _iso(s["hi"]),
                "valid_from_min": _iso(s["lo_min"]), "valid_to_max": None if s["is_active"] else _iso(s["hi_max"]),
                "is_active": s["is_active"], "end_reason": s["end_reason"], "next_ticker": s["next_ticker"],
                "relation_to_previous": "",          # computed once, after CIK/name enrichment
                "sources": ",".join(sorted(s["sources"])), "n_sources": len(s["sources"]),
                "n_obs": n, "conflict_days": s["conflict_days"], "inferred_days": s["inferred_days"],
                "confidence": _confidence(s, n),
            })
        last_seen_by_ticker[ticker] = _iso(segs[-1]["hi"])
        if ticker_number % 5000 == 0:
            _progress(f"reconstructed {ticker_number:,} tickers / {len(rows):,} periods")
    identity = pd.DataFrame(rows)
    for column in ("verified_transition_date", "verified_transition_url", "verified_transition_basis"):
        if column in identity:
            identity[column] = identity[column].fillna("")
    _progress(f"attaching name-directory evidence to {len(identity):,} periods")
    identity = matching.attach_name_sources(identity, [load_runs(s) for s in NAME_SOURCES])
    _progress("filling missing issuer CIKs by name")
    identity = fill_missing_ciks(identity, _iso(last_snapshot))
    if security_reference is not None:
        _progress("excluding primary-documented issuer-scoped symbol gaps")
        identity = identity_gaps.apply_symbol_gaps(identity, security_reference, as_of=_iso(last_snapshot))
    _progress("finalizing publisher counts, confidence, and ticker summaries")
    identity, _ = _finalize_identity(identity, last_snapshot, last_seen_by_ticker)
    _progress("checking security types, exchanges and dates against dated lists and trading days")
    identity, tickers = _finalize_identity(correct_listings(identity), last_snapshot, last_seen_by_ticker)
    _progress("building supplemental historical evidence")
    evidence = historical.build_evidence()
    _progress(f"finished: {len(identity):,} identity periods / {len(evidence):,} evidence rows")
    tables = {"identity": identity, "tickers": tickers, "events": events.load_all(),
            "historical_evidence": evidence,
            "quarantined_source_claims": quarantined_source_claims(),
            "vendor_cik_check": vendor_check}
    if security_reference is not None:
        tables["security_events"], tables["security_episodes"] = security.tables(security_reference)
        tables["symbol_gap_exclusions"] = identity_gaps.gap_table(security_reference, as_of=_iso(last_snapshot))
    return tables


def write(tables: dict[str, pd.DataFrame]) -> None:
    for name, frame in tables.items():
        config.write_parquet_atomic(frame, config.OUT / f"{name}.parquet")
    tables["identity"].to_csv(config.OUT / "identity.csv.gz", index=False, compression="gzip")
    core = tables["identity"]
    if "scope" in core:                      # the project scope as its own file
        core = listing.core_table(core)
        config.write_parquet_atomic(core, config.OUT / "nyse_nasdaq_stocks.parquet")
        core.to_csv(config.OUT / "nyse_nasdaq_stocks.csv.gz", index=False, compression="gzip")
