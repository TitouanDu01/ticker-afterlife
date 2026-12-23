"""Released tickers -> one row per release, with time to reuse by another company.

A release is the end of a listed holder's period (NYSE, NASDAQ, NYSE American, NYSE Arca,
Cboe) on a plain symbol (1-5 letters). It counts only if the same issuer does not come back
and the next holder is not its successor (a holding-company reorganization keeps the symbol).
The event is the first later period of the ticker held by a different company on a listed
venue, dated by the first day the ticker traded again in the FINRA files (from August 2009).
Exchange lists name some products that the identity table lacks (notes and funds without a CIK);
`all_holders` adds them, so that a ticker they used is not counted as free.
Releases are kept from 2004 to the cut-off: before 2004 period ends are dated by
snapshots. Censoring: the last day of the data. The identity table keeps growing every day, so
it is first put back in the state it had on LAST_DAY.

    python research/ticker_reuse/make_dataset.py [identity.parquet]
"""
from __future__ import annotations

import re
import sys
from itertools import groupby
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from wordfreq import zipf_frequency

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.runs import load_runs  # noqa: E402
from ticker_afterlife.scope import exchange_group  # noqa: E402

LISTED = {"NYSE", "NASDAQ", "NYSE American", "NYSE Arca", "Cboe", "TXSE"}
PLAIN = re.compile(r"^[A-Z]{1,5}$")
SIDE_SECURITY = r"^([A-Z]{1,5}?)[.\-/ ]?(U|WS|W|R|RT)$"       # units, warrants and rights of a ticker
FIRST_RELEASE, LAST_DAY = "2004-01-01", "2026-11-14"
VOWELS = set("AEIOUY")
FUNDS = {"ETF", "ETN", "ETS", "ETV", "FUND", "INDEX"}
SAME_NAME = 85          # a later holder with nearly the same name is the same business re-filed
                        # (fund series moving between trust CIKs, re-registrations), not a reuse


HANDOVER_DAYS = 30      # a symbol taken over within a month is a re-attribution, not a new company
CONTINUITY_DAYS = 180   # a quick hand-over to the same first word or to another fund is the same line
TRADE_BEFORE, TRADE_AFTER = 100, 200     # first trade searched around the start date given by the lists
MIN_TRADED_DAYS = 5     # shorter spells are test symbols or typing errors in the FINRA files
MOVED_START_DAYS = 730  # the lists can show a holder up to two years before the date given by its source
SPELL_GAP_DAYS = 45     # a thinly traded product can go weeks without a trade
LIST_GAP_DAYS = 100     # the exchange lists are quarterly
FINRA_FROM = pd.Timestamp("2009-08-20")
# The products of NYSE American moved to NYSE Arca in the winter of 2008. The source loses them after the first of these
# lists and shows them again in the second one, with 270 other products of NYSE Arca:
LAST_AMEX_LIST, FIRST_ARCA_LIST = "2008-10-02", "2009-07-02"
# Checked by hand. The name rule sees one company twice, but these are two companies:
REAL_REUSE = {"KRON": "Kronos Inc, then Kronos Bio", "CMRC": "Commerce One, then Commerce.com",
              "BTIM": "BioTime, then Boatim"}
# ... and these hand-overs are one line of business under a new legal name:
NOT_REUSE = {"CNH": "CNH Industrial is the successor of CNH Global", "BNKD": "Bank of Montreal notes issued again",
             "BNKU": "Bank of Montreal notes issued again"}
# The same for one day only, because the ticker also had other holders:
NOT_REUSE_ON = {("FFS", "2004-01-02"): "Fletcher Challenge Forests became Tenon", ("BBD", "2004-01-02"): "Banco Bradesco, new name in the lists",
                ("ALLB", "2007-01-02"): "Greater Delaware Valley Savings became Alliance Bancorp", ("PBCT", "2007-04-02"): "People's Bank became People's United",
                ("BKOR", "2007-04-02"): "Bank of Oak Ridge became Oak Ridge Financial", ("MT", "2007-07-02"): "Mittal Steel became ArcelorMittal",
                ("MT", "2007-10-02"): "ArcelorMittal, new share line", ("TCN", "2007-07-02"): "Tele Norte Celular, new name in the lists",
                ("AGII", "2007-08-07"): "Argonaut became Argo", ("KB", "2008-07-02"): "Kookmin Bank became KB Financial",
                ("WEN", "2008-07-02"): "Wendy's became Wendy's/Arby's", ("PMFG", "2008-08-15"): "Peerless became PMFG",
                ("RCG", "2009-04-02"): "Renaissance Capital Growth Fund became RENN Fund", ("PDA", "2009-07-02"): "Perdigao became BRF"}
GENERIC = {"THE", "INC", "CORP", "CO", "LTD", "TRUST", "FUND", "GROUP", "HOLDINGS", "ETF", "SHARES"}
LIST_WORDS = {"COM", "STK", "ADS", "NEW", "CAPITAL", "COMMON", "STOCK", "CLASS", "SER", "FDS"}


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
    both_funds = all(holder_kind(p["sec_type"], p["security_class"], p["issuer_name"]) == "fund" for p in (seg, nxt))
    return both_funds or first_word(seg["issuer_name"]) == first_word(nxt["issuer_name"]) != ""


def same_name(a: str, b: str) -> bool:
    clean = lambda x: re.sub(r"[^A-Z0-9 ]", " ", (x or "").upper())
    return fuzz.token_set_ratio(clean(a), clean(b)) >= SAME_NAME


def same_product(a: dict, b: dict) -> bool:
    """For holders known only from the exchange lists, whose names are cut and vary from one list to the next:
    one shared first word, two shared words, or two consecutive quarterly lists are read as one line."""
    if not (a["issuer_id"].startswith("LIST:") or b["issuer_id"].startswith("LIST:")):
        return False
    words = lambda name: {w for w in re.findall(r"[A-Z]{3,}|\d{3,}", name.upper()) if w not in GENERIC | LIST_WORDS}
    gap = (pd.Timestamp(b["valid_from"]) - pd.Timestamp(a["valid_to"])).days if a["valid_to"] else 0
    return (gap <= LIST_GAP_DAYS or first_word(a["issuer_name"]) == first_word(b["issuer_name"]) != ""
            or len(words(a["issuer_name"]) & words(b["issuer_name"])) >= 2)


def start_unknown(period: dict) -> bool:
    """A product first seen in the first full NYSE Arca list was often listed long before: nobody knows when it took the ticker."""
    first_venue = str(period.get("exchanges") or period["exchange_group"]).split(">")[0].strip()       # it may have moved to Nasdaq since
    return first_venue == "NYSE Arca" and period["valid_from"] == FIRST_ARCA_LIST


def end_unknown(period: dict) -> bool:
    """The other side of the same hole: what was last seen there on 2 October 2008 was probably still listed the day after."""
    return period["valid_to"] == LAST_AMEX_LIST and period["exchange_group"] in {"NYSE American", "NYSE Arca"}


def same_notes(a: str, b: str) -> bool:
    """In 2018 Barclays replaced its iPath notes by a "Series B" and gave them the old tickers back."""
    return "IPATH" in (a or "").upper() and "IPATH SERIES B" in (b or "").upper()


def holder_kind(sec_type: str, security_class: str, name: str) -> str:
    t = (sec_type or "").upper()
    if t in FUNDS or security_class == "fund":
        return "fund"
    if re.search(r"\b(ACQUISITION|SPAC|CAPITAL CORP [IVX]+|MERGER CORP)\b", (name or "").upper()):
        return "spac"
    if t in {"WARRANT", "UNIT", "RIGHT", "PFD", "SP"} or security_class in {"warrant", "preferred", "unit", "right", "debt", "when_issued"}:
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
    reuses of this ticker that happened before the release (only fully known gaps).
    Up to a month is a hand-over, not a reuse."""
    gaps = []
    for a, b in zip(held, held[1:]):
        if a["issuer_id"] != b["issuer_id"] and a["valid_to"] and days_between(a, b) > HANDOVER_DAYS:
            gaps.append(days_between(a, b) / 365.25)
    return gaps


def days_between(a: dict, b: dict) -> int:
    return (pd.Timestamp(b["valid_from"]) - pd.Timestamp(a["valid_to"])).days


def first_period(held: list[dict]) -> int:
    """Place of the period in which the last holder really took the ticker. One holder can have several periods
    in a row: a new one starts when its name, its number or its exchange changes."""
    i = len(held) - 1
    while i and held[i - 1]["valid_to"] and days_between(held[i - 1], held[i]) <= HANDOVER_DAYS and (
            held[i - 1]["issuer_id"] == held[i]["issuer_id"] or same_name(held[i - 1]["issuer_name"], held[i]["issuer_name"])):
        i -= 1
    return i


def goes_on_from(d: pd.DataFrame, known: pd.DataFrame) -> np.ndarray:
    """True where the same ticker was already on an exchange a month or less before the period starts: the line goes on
    under another name or number, and nobody chose a new ticker."""
    k = known[known["exchange_group"].isin(LISTED)]
    k = pd.DataFrame({"ticker": k["ticker"], "a": pd.to_datetime(k["valid_from"]), "b": pd.to_datetime(k["valid_to"].fillna("").replace("", "2099-01-01"))})
    x = pd.DataFrame({"ticker": d["ticker"].to_numpy(), "day": pd.to_datetime(d["valid_from"]).to_numpy(), "row": np.arange(len(d))}).merge(k, on="ticker")
    out = np.zeros(len(d), dtype=bool)
    out[x.loc[(x["a"] < x["day"]) & (x["b"] >= x["day"] - pd.Timedelta(days=HANDOVER_DAYS)), "row"]] = True
    return out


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


def as_known(identity: pd.DataFrame, day: str) -> pd.DataFrame:
    """The table as it stood on `day`: later periods removed, periods that ended later reopened."""
    d = identity[identity["valid_from"] <= day].copy()
    d["valid_to"] = d["valid_to"].fillna("")
    later = d["valid_to"] > day
    d.loc[later, ["valid_to", "end_reason"]] = ""
    if "core_exchange" in d:                     # listed first, sold over the counter afterwards
        d["exchange_group"] = d["core_exchange"].where(d["core_exchange"].isin(LISTED), d["exchange_group"])
    return d


def traded_runs(day: str) -> dict[str, list[tuple[pd.Timestamp, pd.Timestamp]]]:
    """ticker -> spells of exchange trading up to `day` (runs less than SPELL_GAP_DAYS apart are one spell)."""
    end = pd.Timestamp(day)
    runs = pd.read_parquet(ROOT / "data" / "release" / "finra_traded_runs.parquet")
    runs = runs[(runs["venue"] == "listed") & (pd.to_datetime(runs["first_date"]) <= end)].sort_values(["ticker", "first_date"])
    first, last = pd.to_datetime(runs["first_date"]), pd.to_datetime(runs["last_date"]).clip(upper=end)
    new = (runs["ticker"] != runs["ticker"].shift()) | ((first - last.shift()).dt.days > SPELL_GAP_DAYS)
    spells = pd.DataFrame({"ticker": runs["ticker"], "first": first, "last": last, "n": runs["n_days"]}).groupby(new.cumsum()).agg(
        ticker=("ticker", "first"), first=("first", "min"), last=("last", "max"), n=("n", "sum"))
    out: dict[str, list] = {}
    for t, a, b in spells.loc[spells["n"] >= MIN_TRADED_DAYS, ["ticker", "first", "last"]].itertuples(index=False):
        out.setdefault(t, []).append((a, b))
    return out


def traded_days(day: str) -> dict[str, list[tuple[pd.Timestamp, pd.Timestamp, int]]]:
    """ticker -> (first, last, number of days) of every run of exchange trading up to `day`, short ones included."""
    runs = pd.read_parquet(ROOT / "data" / "release" / "finra_traded_runs.parquet")
    runs = runs[(runs["venue"] == "listed") & (pd.to_datetime(runs["first_date"]) <= pd.Timestamp(day))]
    out: dict[str, list] = {}
    for t, a, b, n in zip(runs["ticker"], pd.to_datetime(runs["first_date"]), pd.to_datetime(runs["last_date"]), runs["n_days"]):
        out.setdefault(t, []).append((a, b, n))
    return out


def exchange_lists() -> pd.DataFrame:
    """ticker, name, exchange_group, sec_type, first_seen, last_seen in the quarterly and daily exchange lists."""
    lists = pd.concat([load_runs(source) for source in ("massive_hist", "nasdaq_daily")], ignore_index=True)
    lists[["name", "sec_type"]] = lists[["name", "sec_type"]].fillna("")
    lists["exchange_group"] = lists["exchange"].fillna("").map(exchange_group)
    lists = lists[lists["exchange_group"].isin(LISTED) & lists["ticker"].str.match(PLAIN) & (lists["first_seen"] <= LAST_DAY)]
    return lists[~lists["name"].str.contains(r"\bTEST\b", case=False)].sort_values(["ticker", "first_seen"])


def goes_on(x: dict, end: str, spells: list) -> bool:
    """True when the entry x of the lists shows the ticker long after `end` (from 2009 it must have traded too: some lists keep dead tickers)."""
    after, last = pd.Timestamp(end) + pd.Timedelta(days=LIST_GAP_DAYS), pd.Timestamp(x["last_seen"])
    trusted = last < FINRA_FROM or x.get("source") == "nasdaq_daily"      # Nasdaq's own daily list also has the halted stocks
    return last > after and (trusted or any(b > max(after, FINRA_FROM) and a <= last for a, b in spells))


def last_day(x: dict, held: list[dict], spells: list) -> str:
    """The lists are quarterly: the ticker is in use until its last trade when that comes soon after the last list
    (empty when it still trades on LAST_DAY)."""
    seen = pd.Timestamp(x["last_seen"])
    end = next((b for a, b in spells if a <= seen <= b <= seen + pd.Timedelta(days=LIST_GAP_DAYS)), seen)
    taken = any(x["last_seen"] < p["valid_from"] <= str(end.date()) for p in held)
    if taken:
        return x["last_seen"]
    return "" if end >= pd.Timestamp(LAST_DAY) else str(end.date())


def move_start(held: list[dict], x: dict, spells: list) -> None:
    """Some sources know a holder months after its first day: it starts with the lists, if nobody else was there."""
    a, b = pd.Timestamp(x["first_seen"]), pd.Timestamp(x["last_seen"])
    if a >= FINRA_FROM and not any(u <= b and v >= a for u, v in spells):
        return
    later = [p for p in held if p["valid_from"] > x["first_seen"]]
    p = min(later, key=lambda q: q["valid_from"], default=None)
    if p is None or p["issuer_id"].startswith("LIST:") or not same_name(p["issuer_name"], x["name"]):
        return
    early = (pd.Timestamp(p["valid_from"]) - a).days
    if LIST_GAP_DAYS < early and (pd.Timestamp(p["valid_from"]) - b).days <= MOVED_START_DAYS and all(
            q is p or q["valid_from"] > p["valid_from"] or (q["valid_to"] and q["valid_to"] < x["first_seen"]) for q in held):
        p["valid_from"] = x["first_seen"]


def extend_holder(held: list[dict], x: dict, still_listed: bool, spells: list) -> None:
    """Some sources stop before the company does: the holder keeps the ticker as long as the lists show it, if nobody else comes."""
    for p in held:
        if p["issuer_id"].startswith("LIST:") or not p["valid_to"] or not goes_on(x, p["valid_to"], spells):
            continue
        same_entry = p["valid_from"] <= x["last_seen"] and x["first_seen"] <= p["valid_to"]
        same_holder = p["valid_to"] < x["first_seen"] and x["ticker"] not in REAL_REUSE and same_name(p["issuer_name"], x["name"])
        others = any(o is not p and o["valid_from"] <= x["last_seen"] and (o["valid_to"] or LAST_DAY) > p["valid_to"] for o in held)
        if (same_entry or same_holder) and not others:
            p["valid_to"] = "" if still_listed else last_day(x, held, spells)


def all_holders(identity: pd.DataFrame, lists: pd.DataFrame, spells_of: dict, days_of: dict | None = None) -> pd.DataFrame:
    """The identity table, with the dates that the exchange lists correct and the listed products it does not know.

    An entry of the lists is missing when no period of the ticker touches its dates, no holder of the
    ticker has nearly the same name, and the ticker traded on an exchange in the meantime. Tickers absent
    from the identity table are added too: keeping only those that a later company made known would tell
    the model which ones were reused.
    """
    known = {t: list(g) for t, g in groupby(identity.sort_values("ticker").to_dict("records"), key=lambda row: row["ticker"])}
    gap = pd.Timedelta(days=LIST_GAP_DAYS)
    last_list = lists["last_seen"].max()
    for x in lists.to_dict("records"):
        held = known.setdefault(x["ticker"], [])
        a, b = pd.Timestamp(x["first_seen"]), pd.Timestamp(x["last_seen"])
        ended = (pd.Timestamp(last_list) - b) > gap
        spells = spells_of.get(x["ticker"], [])
        extend_holder(held, x, not ended, spells)
        move_start(held, x, spells)
        touching = [p for p in held if pd.Timestamp(p["valid_from"]) <= b and pd.Timestamp(p["valid_to"] or LAST_DAY) >= a]
        if touching:
            line = touching[0]                              # its last trades reach the next list: one line
            if len(touching) == 1 and line["issuer_id"].startswith("LIST:") and line["valid_to"] and line["valid_to"] < x["last_seen"]:
                line["valid_to"] = last_day(x, held, spells) if ended else ""
            continue
        if any(same_name(p["issuer_name"], x["name"]) for p in held if not p["issuer_id"].startswith("LIST:")):
            continue
        n_days = sum(n for u, v, n in (days_of or {}).get(x["ticker"], []) if u <= b + gap and v >= a - gap)      # a thin note trades now and then
        traded = n_days >= MIN_TRADED_DAYS or any(u <= b + gap and v >= a - gap for u, v in spells)
        if a >= FINRA_FROM and not traded:
            same_line = next((p for p in held if p["issuer_id"].startswith("LIST:") and p["valid_to"] and p["exchange_group"] == x["exchange_group"]
                              and pd.Timedelta(0) <= a - pd.Timestamp(p["valid_to"]) <= gap), None)
            if same_line is not None:                       # the next list writes the name in another way
                same_line["valid_to"] = x["last_seen"] if ended else ""
            continue
        row = {**dict.fromkeys(identity.columns, ""), "ticker": x["ticker"], "issuer_id": "LIST:" + x["name"][:40], "issuer_name": x["name"],
               "exchange_group": x["exchange_group"], "sec_type": x["sec_type"], "valid_from": x["first_seen"],
               "valid_to": last_day(x, held, spells) if ended else ""}
        same = next((p for p in held if p["issuer_id"].startswith("LIST:") and same_name(p["issuer_name"], x["name"])), None)
        if same is not None:
            same["valid_to"] = row["valid_to"]
        else:
            held.append(row)
    return pd.DataFrame([row for held in known.values() for row in held], columns=identity.columns)


def is_listed(period: dict, spells: list) -> bool:
    """On an exchange according to the lists, or to five days of exchange trading in the period.

    A holder that the lists announce in the last months before LAST_DAY must have traded: the SEC shows a
    ticker weeks before the first trade (Anthropic and ANT).
    """
    recent = pd.Timestamp(period["valid_from"]) > pd.Timestamp(LAST_DAY) - pd.Timedelta(days=TRADE_AFTER)
    if recent and not any(y >= pd.Timestamp(period["valid_from"]) - pd.Timedelta(days=TRADE_BEFORE) for _, y in spells):
        return False
    if period["exchange_group"] in LISTED:
        return True
    if period["exchange_group"]:
        return False
    a, b = pd.Timestamp(period["valid_from"]), pd.Timestamp(period["valid_to"] or LAST_DAY)
    return any(x <= b and y >= a for x, y in spells)


def start_of_trading(period: dict, released: pd.Timestamp, spells: list) -> pd.Timestamp:
    """First exchange trade of the next holder; the date of the lists when FINRA does not say."""
    start = pd.Timestamp(period["valid_from"])
    if start < FINRA_FROM:
        return start
    running = next((a for a, b in spells if released < a <= start <= b), None)
    if running is not None:
        return running
    lo = max(released + pd.Timedelta(days=HANDOVER_DAYS), start - pd.Timedelta(days=TRADE_BEFORE))
    firsts = [a for a, _ in spells if lo <= a <= start + pd.Timedelta(days=TRADE_AFTER)]
    return min(firsts) if firsts else start


def periods(identity: pd.DataFrame) -> pd.DataFrame:
    """Every holder of a plain ticker known on LAST_DAY: the identity table and the listed products it lacks."""
    d = as_known(identity, LAST_DAY)
    d = d[d["ticker"].str.match(PLAIN) & d["security_class"].ne("broker_code")]
    return all_holders(d, exchange_lists(), traded_runs(LAST_DAY), traded_days(LAST_DAY)).sort_values(["ticker", "valid_from"], ignore_index=True)


def units_trade(tickers: pd.Series, days: pd.Series, identity: pd.DataFrame) -> np.ndarray:
    """True where a unit, warrant or right named after the ticker trades that day (HCIIU for HCII, AII.U for AII).
    A SPAC lists its units first and its shares some weeks later: the ticker of the shares is reserved, not free."""
    d = identity[identity["security_class"].isin(["unit", "warrant", "right"])]
    parts = d["ticker"].str.extract(SIDE_SECURITY)
    d = pd.DataFrame({"ticker": parts[0], "a": pd.to_datetime(d["valid_from"]), "b": pd.to_datetime(d["valid_to"].fillna("").replace("", "2099-01-01"))})
    k = pd.DataFrame({"ticker": np.asarray(tickers), "day": pd.to_datetime(np.asarray(days)), "row": np.arange(len(tickers))})
    m = k.merge(d.dropna(subset=["ticker"]), on="ticker")
    out = np.zeros(len(k), dtype=bool)
    out[m.loc[(m["a"] <= m["day"]) & (m["b"] > m["day"]), "row"]] = True
    return out


def releases(d: pd.DataFrame) -> pd.DataFrame:
    """One row per release in the table made by `periods`."""
    spells_of, rows = traded_runs(LAST_DAY), []
    entries = {t: g.to_dict("records") for t, g in exchange_lists().groupby("ticker")}
    for ticker, g in groupby(d.to_dict("records"), key=lambda row: row["ticker"]):
        g = list(g)
        spells = spells_of.get(ticker, [])
        for i, seg in enumerate(g):
            end = seg["valid_to"]
            if not end or seg["exchange_group"] not in LISTED or not (FIRST_RELEASE <= end <= LAST_DAY):
                continue
            if end_unknown(seg) or any(x["first_seen"] <= end and goes_on(x, end, spells) for x in entries.get(ticker, [])):
                continue                                    # the ticker stayed in use: nothing was given up that day
            stays = str((pd.Timestamp(end) + pd.Timedelta(days=LIST_GAP_DAYS)).date())
            if any(x is not seg and x["exchange_group"] in LISTED and x["valid_from"] <= end and (x["valid_to"] or LAST_DAY) > stays for x in g):
                continue                                    # another holder has it that day
            later = [x for x in g[i + 1:] if x["valid_from"] > end]
            if any(x["issuer_id"] == seg["issuer_id"] or
                   (ticker not in REAL_REUSE and same_name(x["issuer_name"], seg["issuer_name"])) or
                   same_product(seg, x) for x in later):
                continue                                    # the same company comes back: no release
            nxt = next((x for x in later if is_listed(x, spells)), None)
            if nxt is not None and nxt["relation_to_previous"] == "successor" and nxt is later[0]:
                continue                                    # reorganization keeps the symbol
            if nxt is not None and (continuity(seg, nxt) or ticker in NOT_REUSE or (ticker, end) in NOT_REUSE_ON or start_unknown(nxt)
                                    or same_notes(seg["issuer_name"], nxt["issuer_name"])):
                continue
            j = first_period(g[:i + 1])
            prior = [x for x in g[:j] if x["issuer_id"] != seg["issuer_id"]]
            end_day = pd.Timestamp(end)
            if nxt is not None and any(a < end_day and b > pd.Timestamp(nxt["valid_from"]) for a, b in spells):
                continue                                    # traded without a break: a merger or a spin-off kept the symbol
            gaps = prior_reuse_gaps(g[:j + 1])
            stop = start_of_trading(nxt, end_day, spells) if nxt is not None else pd.Timestamp(LAST_DAY)
            rows.append({
                "ticker": ticker, "release_day": end, "release_year": end_day.year,
                "holder_name": seg["issuer_name"], "holder_cik": str(seg["cik"] or ""), "holder_exchange": seg["exchange_group"],
                "holder_kind": holder_kind(seg["sec_type"], seg["security_class"], seg["issuer_name"]),
                "holder_years": (end_day - pd.Timestamp(g[j]["valid_from"])).days / 365.25,
                "end_reason": seg["end_reason"] or "unknown",
                "n_prior_holders": len({x["issuer_id"] for x in prior}),
                "mean_prior_gap_years": float(np.mean(gaps)) if gaps else np.nan,
                "days": max((stop - end_day).days, 1), "reused": nxt is not None,
                "next_name": nxt["issuer_name"] if nxt is not None else "",
                "next_exchange": nxt["exchange_group"] if nxt is not None else "",
                "next_kind": holder_kind(nxt["sec_type"], nxt["security_class"], nxt["issuer_name"]) if nxt is not None else "",
                **symbol_features(ticker)})
    out = pd.DataFrame(rows)
    stop = pd.to_datetime(out["release_day"]) + pd.to_timedelta(out["days"], unit="D")
    out = out[~pd.DataFrame({"ticker": out["ticker"], "stop": stop}).duplicated(keep="last")].reset_index(drop=True)
    free = free_same_length(d)
    out["free_same_length"] = [free.get((y - 1, n), 0) for y, n in zip(out["release_year"], out["length"])]
    return out


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "release" / "identity.parquet"
    out = releases(periods(pd.read_parquet(path)))
    out.to_parquet(HERE / "releases.parquet", index=False)
    print(f"{len(out)} releases, {out['reused'].mean():.1%} reused, years {out['release_year'].min()}-{out['release_year'].max()}")


if __name__ == "__main__":
    main()
