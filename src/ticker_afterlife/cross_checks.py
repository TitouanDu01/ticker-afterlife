"""Rows of the identity table checked against sources that see the whole market on a given day.

The quarterly lists (from October 2003), the FINRA daily files (from August 2009) and the exchange
directory (from May 2026) name every listed ticker. A period they contradict is wrong, whatever a
single filing says:

- `correct_numbers`: SEC numbers of another company, corrected from data/reference/sec_number_fixes.csv;
- `join_periods`: the pieces of one company that these corrections put side by side;
- `add_listed`: stocks of the quarterly lists that no period covers (`drop_unplaced`: unless their exchange stays unknown);
- `drop_stale_symbols`: old symbols still in the SEC file while the directory gives them to a fund;
- `drop_never_traded`: test symbols, when-issued lines and offerings that were withdrawn;
- `end_at_last_evidence`: a company bought in 2001 is not listed until 2016 because of a late notice;
- `follow_trades`: a period does not stop while its ticker goes on trading for the same company;
- `first_trades`: a period starts with the exchange run it belongs to;
- `after_the_counter`: a stock first traded over the counter starts on its first exchange trade;
- `absent_from_lists`: a stock missing from several quarterly lists was not on an exchange yet, or not any more;
- `new_run_new_holder`: trades that restart after weeks of rest belong to the next holder;
- `side_by_side`: two share lines listed together are not a ticker change;
- `last_listed_day`: day of the last exchange trade when the stock went on over the counter;
- `exchange_of_period`: a closed period keeps the exchange of its own last lists.

Every function returns a new table and leaves its input unchanged.
"""
from __future__ import annotations

import re

import pandas as pd
from rapidfuzz import fuzz

from . import listing, scope, security_types

SAME_SPELLING = 88                                  # "VARIAM SEMICONDUCTOR EQUIP" and "VARIAN SEMICONDUCTOR EQUIPMENT"
PAUSE_DAYS = 300                                    # from the last printed list to the first quarterly one
ABSENT_DAYS = 100                                   # more than one quarterly list
DAILY_FILES_START = "2009-08-03"
LISTS_START = "2003-10-02"                          # first quarterly list with every listed ticker
ABSENT_SINCE = "2004-01-31"                         # after two of these lists, absence means not listed
EVIDENCE_GAP_DAYS = 400                             # one annual report late
OTC_BEFORE_DAYS = 5
OTC_DAYS = 20                                       # a halted stock has no over-the-counter trades
LEFT_EXCHANGE_DAYS = 30
REST_DAYS = 20
LONG_REST_DAYS = 90                                 # after that the SEC file can still print the old name, but the stock has left
STOCK_TYPES = ("CS", "ADRC")
ADDED = "quarterly_lists"                            # boundary_basis of the periods made by add_listed
CORE_CODES = {"XNYS": "NYSE", "XNAS": "NASDAQ"}
NOT_A_SHARE = re.compile(r"\.(?:U|W|R|P)")            # units, warrants, rights, preferred shares
TEXT_SOURCES = {"tenk_item5", "prospectus_424b"}   # symbol read in a filing, which can name a foreign exchange
DAY = pd.Timedelta(days=1)


def correct_numbers(identity: pd.DataFrame, fixes: pd.DataFrame, new_id) -> pd.DataFrame:
    """Rows of `fixes`: ticker, issuer_id (wrong), first_day of the row ('' = all), cik (right, '' = unknown),
    and when needed the right name, first or last day. A row that would end before it starts is dropped.
    `new_id(cik, figi, name)` gives the issuer key."""
    d, drop = identity.copy(), []
    for fix in fixes.fillna("").to_dict("records"):
        mine = d["ticker"].eq(fix["ticker"]) & d["issuer_id"].astype(str).eq(fix["issuer_id"])
        if fix["first_day"]:
            mine &= d["valid_from"].eq(fix["first_day"])
        for ix in d.index[mine]:
            name = fix["name"] or d.at[ix, "issuer_name"]
            d.at[ix, "cik"], d.at[ix, "issuer_name"] = fix["cik"], name
            d.at[ix, "issuer_id"] = new_id(fix["cik"], "" if fix["cik"] else d.at[ix, "figi"], name)
            if fix["name"]:
                d.at[ix, "names_seen"] = name
            if fix["new_first"]:
                d.loc[ix, ["valid_from", "valid_from_min"]] = fix["new_first"]
            if fix["new_last"] and fix["new_last"] < d.at[ix, "valid_from"]:
                drop.append(ix)
            elif fix["new_last"]:
                d.loc[ix, ["valid_to", "valid_to_max"]] = fix["new_last"]
                d.at[ix, "is_active"] = False
    return d.drop(index=drop).reset_index(drop=True)


def _held_between(periods: list[tuple[str, str]], end: str, start: str) -> bool:
    """Somebody else had the ticker between the end of one row and the start of the next."""
    return end < start and any(a < start and b > end for a, b in periods)


def join_periods(identity: pd.DataFrame, tickers: set[str], pause: int = listing.QUARTER_DAYS) -> pd.DataFrame:
    """Periods of one company on one ticker that touch, overlap or miss one quarterly list become one."""
    d = identity.copy()
    drop = []
    mine = d[d["ticker"].isin(tickers)].sort_values("valid_from")
    for (ticker, issuer), group in mine.groupby(["ticker", "issuer_id"], sort=False):
        other = mine[mine["ticker"].eq(ticker) & mine["issuer_id"].ne(issuer)]
        others = list(zip(other["valid_from"], other["valid_to"].fillna("").replace("", "9999")))
        kept = None
        for ix in group.index:
            if kept is None or (pd.Timestamp(d.at[ix, "valid_from"]) - listing._day(d.at[kept, "valid_to"])).days > pause \
                    or _held_between(others, d.at[kept, "valid_to"] or "9999", d.at[ix, "valid_from"]):
                kept = ix
                continue
            drop.append(ix)
            if listing._day(d.at[ix, "valid_to"]) >= listing._day(d.at[kept, "valid_to"]):
                for column in ("valid_to", "valid_to_max", "is_active", "end_reason", "next_ticker", "issuer_name", "exchange", "sec_type"):
                    d.at[kept, column] = d.at[ix, column] or d.at[kept, column] if column in ("exchange", "sec_type") else d.at[ix, column]
            for column, sep in (("sources", ","), ("names_seen", " | ")):
                words = f"{d.at[kept, column] or ''}{sep}{d.at[ix, column] or ''}".split(sep)
                d.at[kept, column] = sep.join(sorted({w for w in words if w}) if sep == "," else dict.fromkeys(w for w in words if w))
            d.at[kept, "n_obs"] = int(d.at[kept, "n_obs"]) + int(d.at[ix, "n_obs"])
            if d.at[kept, "boundary_basis"] == ADDED:              # the older row was in the table without the lists
                d.at[kept, "boundary_basis"] = d.at[ix, "boundary_basis"]
    return d.drop(index=drop).reset_index(drop=True)


def _is_stock(row: dict) -> bool:
    """A line of the quarterly lists that is a stock. They give no type before 2017: the name decides."""
    name = str(row["name"] or "")
    if not name or security_types.by_name(name, 1e9) or security_types.NOT_COMMON.search(name) or NOT_A_SHARE.search(row["ticker"]):
        return False
    if row["sec_type"]:
        return row["sec_type"] in STOCK_TYPES
    if len(row["ticker"]) == 5 and security_types.NASDAQ_PREFERRED.fullmatch(row["ticker"]):
        return False
    return security_types._can_infer(row["ticker"], name)


def _letters(name: str) -> str:
    """Name without spaces, punctuation, share class and legal form: "S E E C INC" gives SEEC."""
    words = re.sub(r"\(.*?\)|\b(?:COM|COMMON|ORD|CL|CLASS|SER|SERIES|SHS)\b.*$", " ", str(name).upper())
    words = re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"[.']", "", words))
    return re.sub(r"\s+", "", re.sub(r"\b(?:INC|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|THE|NEW|GROUP|HLDGS?|HOLDINGS?)\b", " ", words))


def _neighbour(rows: list[dict], first: str, last: str, name: str) -> dict | None:
    """The period of the same company just before or after a run of the lists, under another spelling."""
    mine = _letters(name)
    for r in rows:
        before = (pd.Timestamp(first) - listing._day(r["valid_to"])).days
        after = (pd.Timestamp(r["valid_from"]) - pd.Timestamp(last)).days
        theirs = _letters(r["issuer_name"])
        if (0 <= before <= PAUSE_DAYS or 0 <= after <= PAUSE_DAYS) and mine and theirs and \
                (mine == theirs or min(len(mine), len(theirs)) >= 6 and fuzz.ratio(mine, theirs) >= SAME_SPELLING):
            return r
    return None


def add_listed(identity: pd.DataFrame, lists: pd.DataFrame, cik_by_name, new_id) -> pd.DataFrame:
    """One new period for each stock of the quarterly lists that no period of the table covers.

    The exchange is missing in most lists before 2014: it comes from another list of the same company, or stays
    empty for listing.fill_exchange."""
    held: dict[str, list[tuple[str, str]]] = {}
    holders: dict[str, list[dict]] = {}
    for h in identity[["ticker", "issuer_id", "cik", "issuer_name", "valid_from", "valid_to"]].fillna("").to_dict("records"):
        holders.setdefault(h["ticker"], []).append(h)
    joined: set[str] = set()
    for ticker, a, b in zip(identity["ticker"], identity["valid_from"], identity["valid_to"].fillna("")):
        held.setdefault(ticker, []).append((a, b or "9999"))
    rows: list[dict] = []
    for r in lists.fillna({"name": "", "exchange": "", "sec_type": ""}).sort_values(["ticker", "first_seen"]).to_dict("records"):
        if any(a <= r["last_seen"] and b >= r["first_seen"] for a, b in held.get(r["ticker"], [])) or not _is_stock(r):
            continue
        name, exchange = r["name"], CORE_CODES.get(r["exchange"], r["exchange"])
        last = rows[-1] if rows else None
        if last and last["ticker"] == r["ticker"] and listing._alike(last["issuer_name"], name) and \
                (pd.Timestamp(r["first_seen"]) - pd.Timestamp(last["valid_to"])).days <= listing.QUARTER_DAYS and \
                not _held_between(held.get(r["ticker"], []), last["valid_to"], r["first_seen"]):
            last.update(valid_to=r["last_seen"], valid_to_max=r["last_seen"], n_obs=last["n_obs"] + int(r["n_obs"]),
                        exchange=exchange or last["exchange"], sec_type=r["sec_type"] or last["sec_type"], venues=last["venues"] | {exchange})
            cik = "" if last["cik"] else cik_by_name(name, r["first_seen"], r["last_seen"])
            if cik:                                     # the lists wrote the name in another way before
                last.update(cik=cik, issuer_id=new_id(cik, "", name), issuer_name=name)
            continue
        near = _neighbour(holders.get(r["ticker"], []), r["first_seen"], r["last_seen"], name)
        cik = near["cik"] if near else cik_by_name(name, r["first_seen"], r["last_seen"])
        if near:
            joined.add(r["ticker"])
        rows.append({"ticker": r["ticker"], "issuer_id": near["issuer_id"] if near else new_id(cik, "", name), "cik": cik,
                     "issuer_name": near["issuer_name"] if near else name, "names_seen": name,
                     "exchange": exchange, "sec_type": r["sec_type"], "valid_from": r["first_seen"],
                     "valid_from_min": r["first_seen"], "valid_to": r["last_seen"], "valid_to_max": r["last_seen"], "is_active": False,
                     "sources": r["source"], "n_obs": int(r["n_obs"]), "boundary_basis": ADDED, "venues": {exchange}})
    rows = [{k: v for k, v in r.items() if k != "venues"} for r in rows if r["venues"] & {*CORE_CODES.values()} or r["venues"] == {""}]
    if not rows:
        return identity
    blank = {c: 0 if pd.api.types.is_numeric_dtype(identity[c]) else "" for c in identity.columns}
    d = pd.concat([identity, pd.DataFrame([{**blank, **r} for r in rows])[list(identity.columns)]], ignore_index=True)
    return join_periods(d, joined, PAUSE_DAYS)


def drop_unplaced(identity: pd.DataFrame) -> pd.DataFrame:
    """Added periods whose exchange is still unknown: they can come from any market."""
    return identity[~(identity["boundary_basis"].eq(ADDED) & identity["exchange"].fillna("").eq(""))].reset_index(drop=True)


def drop_stale_symbols(identity: pd.DataFrame, directory: pd.DataFrame) -> pd.DataFrame:
    """The SEC file keeps the old symbol of a company for months; the directory says who has it that day."""
    if directory.empty:
        return identity
    opened = directory["first_seen"].min()
    held: dict[str, list[dict]] = {}
    for r in directory.sort_values("first_seen").to_dict("records"):
        held.setdefault(r["ticker"], []).append(r)
    d = identity.copy()
    late = d[(d["valid_to"].fillna("").eq("") | d["valid_to"].fillna("").ge(opened)) & d["exchange"].fillna("").map(scope.exchange_group).isin(listing.LISTED)]
    drop, ends = [], {}
    for ix, row in late[["ticker", "issuer_name", "names_seen", "sec_type", "valid_from", "valid_to", "sources"]].to_dict("index").items():
        runs = [r for r in held.get(row["ticker"], []) if r["last_seen"] >= row["valid_from"] and r["first_seen"] <= (row["valid_to"] or "9999")]
        only_sec = row["sources"] == "sec_daily"
        if not runs:
            if only_sec and row["ticker"] not in held:
                drop.append(ix)                         # filed, never listed
            continue
        others = [r for r in runs if (r["sec_type"] == "ETF" and row["sec_type"] != "ETF") and not listing._same_company(row, r["name"])
                  or security_types.directory_class(r["name"], r["sec_type"]) == "preferred" and len(runs) > 1]
        if not others:
            continue
        if only_sec:
            drop.append(ix)
        elif len(others) < len(runs):                   # without a run of its own, settle_open finds the day
            ends[ix] = max(r["last_seen"] for r in runs if r not in others)
    d.loc[list(ends), "valid_to"] = d.loc[list(ends), "valid_to_max"] = list(ends.values())
    d.loc[list(ends), "is_active"] = False
    return d.drop(index=drop).reset_index(drop=True)


def last_evidence(sightings: list[tuple[str, str, str, str]], row: dict) -> str:
    """Last day a dated source shows this company on this ticker; its first day when none does."""
    best = row["valid_from"]
    for first, last, cik, name in sightings:
        mine = (cik and cik == row["cik"]) or listing._same_company(row, name)
        if mine and first <= row["valid_to"] and last >= row["valid_from"]:
            best = max(best, min(last, row["valid_to"]))
    return best


def end_at_last_evidence(identity: pd.DataFrame, sightings: dict[str, list[tuple]], spells: dict) -> pd.DataFrame:
    """End of a stock that is in no list and no trade file of the last years of its period."""
    d = identity.copy()
    end = d["valid_to"].fillna("")
    use = d[d["exchange_group"].isin(listing.LISTED) & (d["valid_from"] < LISTS_START) & end.gt(ABSENT_SINCE)
            & d["boundary_basis"].ne("checked_by_hand")]
    ends = {}
    for ix, row in use[["ticker", "cik", "issuer_name", "names_seen", "valid_from", "valid_to"]].to_dict("index").items():
        until = max(pd.Timestamp(row["valid_to"]) - pd.Timedelta(days=listing.QUARTER_DAYS), listing.FINRA_START)       # later trades can be those of the next holder
        traded = any(a <= min(until, pd.Timestamp(row["valid_to"])) and b >= pd.Timestamp(row["valid_from"]) for a, b in spells.get(row["ticker"], []))
        if traded:
            continue
        last = last_evidence(sightings.get(row["ticker"], []), row)
        if (pd.Timestamp(row["valid_to"]) - pd.Timestamp(last)).days > EVIDENCE_GAP_DAYS:
            ends[ix] = last
    ix = list(ends)
    d.loc[ix, "valid_to"] = list(ends.values())
    d.loc[ix, ["end_reason", "next_ticker"]] = ""
    d.loc[ix, "boundary_basis"] = "last_dated_source"
    return d


def drop_never_traded(identity: pd.DataFrame, spells: dict) -> pd.DataFrame:
    """When-issued lines, test symbols and withdrawn offerings: listed since 2009 without one exchange trade."""
    last_day = max((s[-1][1] for s in spells.values()), default=listing.FINRA_START)
    start = pd.to_datetime(identity["valid_from"])
    use = identity["exchange_group"].isin(listing.LISTED) & start.gt(listing.FINRA_START) & start.lt(last_day - pd.Timedelta(days=listing.SNAP_DAYS))
    idle = [ix for ix, t, a, b in identity.loc[use, ["ticker", "valid_from", "valid_to"]].itertuples()
            if not any(s[0] <= listing._day(b) and s[1] >= pd.Timestamp(a) for s in spells.get(t, []))]
    stock = identity.loc[idle, "security_class"].isin(scope.STOCK_CLASSES)
    return identity.drop(index=stock.index[stock]).reset_index(drop=True)


def follow_trades(identity: pd.DataFrame, spells: dict, names_now: dict[str, str], sightings: dict[str, list[tuple]]) -> pd.DataFrame:
    """A period that stops with its source while the ticker goes on trading on an exchange.

    More than one quarter later, a dated source must still name the company."""
    d = identity.copy()
    last_day = max((s[-1][1] for s in spells.values()), default=listing.FINRA_START)
    rows = d.loc[d["exchange_group"].isin(listing.LISTED) & d["ticker"].isin(spells),
                 ["ticker", "issuer_id", "cik", "issuer_name", "names_seen", "valid_from", "valid_to", "end_reason", "boundary_basis"]]
    rows = rows.sort_values(["ticker", "valid_from"])
    every = {t: sorted(v) for t, v in d.groupby("ticker")["valid_from"]}
    after = dict(zip(rows.index, rows.index[1:]))
    ends, reopen = {}, []
    for ix, row in rows.to_dict("index").items():
        end = listing._day(row["valid_to"])
        run = listing.spell_on(spells[row["ticker"]], end) if row["valid_to"] and end > listing.FINRA_START else None
        if run is None or (run[1] - end).days <= listing.SNAP_DAYS or row["boundary_basis"] == "checked_by_hand":
            continue
        later = next((x for x in every[row["ticker"]] if x > row["valid_to"]), None)
        nxt = rows.loc[after[ix]] if ix in after else None
        if later and pd.Timestamp(later) <= run[1]:
            same = nxt is not None and nxt["ticker"] == row["ticker"] and nxt["valid_from"] == later and \
                (nxt["issuer_id"] == row["issuer_id"] or listing._alike(row["issuer_name"], nxt["issuer_name"]))
            if same:
                ends[ix] = pd.Timestamp(later) - DAY
        elif row["end_reason"] in ("ticker_change", "verified_issuer_transition") and (run[1] - end).days > listing.QUARTER_DAYS:
            continue                                    # the ticker went to someone else
        elif run[1] < last_day - pd.Timedelta(days=listing.STALE_DAYS):
            named = last_evidence(sightings.get(row["ticker"], []), {**row, "valid_to": listing._iso(run[1])})
            if (run[1] - max(end, pd.Timestamp(named))).days <= listing.QUARTER_DAYS:
                ends[ix] = run[1]
        elif row["ticker"] in names_now and listing._same_company(row, names_now[row["ticker"]]) and not row["end_reason"]:
            reopen.append(ix)
    d.loc[list(ends), "valid_to"] = d.loc[list(ends), "valid_to_max"] = [listing._iso(x) for x in ends.values()]
    d.loc[reopen, ["valid_to", "valid_to_max"]] = None
    d.loc[reopen, "is_active"] = True
    return d


def first_trades(identity: pd.DataFrame, spells: dict, listed: dict[str, list[tuple]] | None = None) -> pd.DataFrame:
    """A period starts with its exchange run.

    Too late: it starts in the middle of a run, and nobody else had the ticker since the run began.
    Too early: no exchange trade on its first day, the first one comes later. The company was traded
    over the counter before (PharmaCyte, 2015 to 2021), or filed the ticker months before its IPO.
    A share that seldom trades starts on the first list that names it (`listing.thin_start`).
    """
    d = identity.copy()
    ends: dict[str, list[str]] = {}
    for ticker, b in zip(d["ticker"], d["valid_to"].fillna("")):
        ends.setdefault(ticker, []).append(b or "9999")
    starts = {}
    rows = d.loc[d["exchange_group"].isin(listing.LISTED) & d["ticker"].isin(spells) & d["start_date_basis"].ne("checked_by_hand"), ["ticker", "valid_from"]]
    for ix, ticker, a in rows.itertuples():
        run = listing.spell_on(spells[ticker], pd.Timestamp(a)) if pd.Timestamp(a) > listing.FINRA_START else None
        if run and (pd.Timestamp(a) - run[0]).days > listing.SNAP_DAYS and not any(listing._iso(run[0]) <= e < a for e in ends[ticker]):
            starts[ix] = listing._iso(run[0])
        elif run is None and pd.Timestamp(a) > listing.FINRA_START:
            end = d.at[ix, "valid_to"] or "9999"
            later = min((s for s in spells[ticker] if a < listing._iso(s[0]) <= end), default=None)
            if later is None or (later[0] - pd.Timestamp(a)).days <= listing.SNAP_DAYS:
                continue
            day = listing.thin_start(d.at[ix, "issuer_name"], a, later, (listed or {}).get(ticker, ())) or listing._iso(later[0])
            if day != a:
                starts[ix] = day
    ix = list(starts)
    d.loc[ix, "valid_from"] = d.loc[ix, "valid_from_min"] = list(starts.values())
    d.loc[ix, "start_date_basis"] = "first_exchange_trade"
    return d


def after_the_counter(identity: pd.DataFrame, spells: dict, otc: dict[str, list[tuple]], spans: dict[str, list[tuple]]) -> pd.DataFrame:
    """A stock first traded over the counter starts on its first exchange trade (Zynex, 2019).

    Asked for: over-the-counter trades since the start of the FINRA files, no list that puts it on an exchange before."""
    d = identity.copy()
    starts = {}
    rows = d.loc[d["exchange_group"].isin({*listing.LISTED, "OTC"}) & d["ticker"].isin(otc) & d["start_date_basis"].ne("checked_by_hand"),
                 ["ticker", "valid_from", "valid_to", "exchange_group"]]
    for ix, ticker, a, b, group in rows.itertuples():
        start, end = pd.Timestamp(a), listing._day(b)
        run = next((s for s in spells.get(ticker, []) if s[0] <= end and s[1] >= max(start, listing.FINRA_START)), None)
        if end <= listing.FINRA_START or run is None or run[0] <= max(start, listing.FINRA_START) + pd.Timedelta(days=LEFT_EXCHANGE_DAYS):
            continue
        listed = [s for s in spans.get(ticker, []) if s[2] in listing.LISTED and s[1] >= start and s[0] <= end]
        if (group == "OTC" and not listed) or any(s[0] < run[0] - pd.Timedelta(days=LEFT_EXCHANGE_DAYS) for s in listed):
            continue
        if sum(n for x, y, n in otc[ticker] if x < run[0] and y >= start) >= OTC_BEFORE_DAYS:
            starts[ix] = listing._iso(run[0])
    ix = list(starts)
    d.loc[ix, "valid_from"] = d.loc[ix, "valid_from_min"] = list(starts.values())
    d.loc[ix, "start_date_basis"] = "first_exchange_trade"
    return d


def absent_from_lists(identity: pd.DataFrame, spells: dict, spans: dict[str, list[tuple]], listed: dict[str, list[tuple]]) -> pd.DataFrame:
    """A stock that the quarterly lists name only after a year or two was not on an exchange before (Symbion went public
    in February 2004). When an older list has it on an exchange, it left and came back (Microtune), and the period is cut.

    Tickers of five letters are left alone: the first lists miss many share classes. So are the stocks that joined the NYSE
    after the lists begin: some went public there and are named a year late (Netezza, Darwin)."""
    d = identity.copy()
    starts, cut, never = {}, [], {}
    rows = d.loc[d["exchange_group"].isin({*listing.LISTED, "OTC"}) & d["ticker"].str.fullmatch(r"[A-Z]{1,4}")
                 & d["start_date_basis"].ne("checked_by_hand") & ~d["is_active"].astype(bool), ["ticker", "valid_from", "valid_to", "issuer_name", "exchange_group"]]
    for ix, ticker, a, b, name, group in rows.itertuples():
        if group == "NYSE" and a > LISTS_START:
            continue
        since, end = max(a, LISTS_START), b or "9999"
        named = [x for x, y, _, seen in listed.get(ticker, []) if y >= since and x <= end and listing._alike(name, seen)]
        first = min(named, default="")
        if not first and (listing._day(b) - pd.Timestamp(since)).days > ABSENT_DAYS and a < DAILY_FILES_START \
                and not any(y >= pd.Timestamp(since) and x <= listing._day(b) for x, y in spells.get(ticker, [])) \
                and not any(s[2] in listing.LISTED and s[1] >= pd.Timestamp(since) and s[0] <= listing._day(b) for s in spans.get(ticker, [])):
            never[ix] = max((listing._iso(s[1]) for s in spans.get(ticker, []) if s[2] in listing.LISTED and pd.Timestamp(a) <= s[1] < pd.Timestamp(since)), default="")
        if not first or (pd.Timestamp(first) - pd.Timestamp(since)).days <= ABSENT_DAYS or \
                any(x < pd.Timestamp(first) and y >= pd.Timestamp(since) for x, y in spells.get(ticker, [])):
            continue
        on = [s for s in spans.get(ticker, []) if s[2] in listing.LISTED and s[0] < pd.Timestamp(first) and s[1] >= pd.Timestamp(a)]
        if any(s[1] >= pd.Timestamp(LISTS_START) for s in on):
            continue
        starts[ix] = first
        if on:
            cut.append({**d.loc[ix].to_dict(), **dict.fromkeys(("valid_to", "valid_to_max"), listing._iso(max(s[1] for s in on))),
                        "is_active": False, "end_reason": "", "next_ticker": ""})
    ix = list(starts)
    d.loc[ix, "valid_from"] = d.loc[ix, "valid_from_min"] = list(starts.values())
    d.loc[ix, "start_date_basis"] = "first_quarterly_list"
    for ix, day in never.items():                       # in none of the lists: it had left before, or was never on an exchange
        if day:
            d.loc[ix, ["valid_to", "valid_to_max", "end_reason", "next_ticker"]] = [day, day, "", ""]
        else:
            d.loc[ix, ["exchange_group", "scope"]] = ["OTC", scope.scope_of(d.at[ix, "security_class"], "OTC")]
    return pd.concat([d, pd.DataFrame(cut, columns=d.columns).astype(d.dtypes.to_dict())], ignore_index=True) if cut else d


def new_run_new_holder(identity: pd.DataFrame, spells: dict, sightings: dict[str, list[tuple]]) -> pd.DataFrame:
    """The ticker rests for weeks, then trades again shortly before the lists name another holder: that run is the
    new holder's, unless the rest is short and a dated source still names the old company after it (a halt)."""
    d = identity.copy()
    rows = d.loc[d["exchange_group"].isin(listing.LISTED) & d["ticker"].isin(spells), ["ticker", "issuer_id", "cik", "issuer_name", "names_seen",
                                                                                                "valid_from", "valid_to", "boundary_basis", "start_date_basis"]]
    rows = rows.sort_values(["ticker", "valid_from"])
    held = [(ix, r) for ix, r in rows.to_dict("index").items()]
    for (ix, old), (nxt, new) in zip(held, held[1:]):
        if old["ticker"] != new["ticker"] or old["issuer_id"] == new["issuer_id"] or not old["valid_to"] or \
                listing._alike(old["issuer_name"], new["issuer_name"]) or old["valid_to"] <= listing._iso(listing.FINRA_START) or \
                "checked_by_hand" in (old["boundary_basis"], new["start_date_basis"]):
            continue
        start = pd.Timestamp(new["valid_from"])
        own = [s for s in spells[old["ticker"]] if s[1] >= pd.Timestamp(old["valid_from"]) and s[0] <= start]
        if len(own) < 2 or (own[-1][0] - own[-2][1]).days < REST_DAYS or (start - own[-1][0]).days > listing.QUARTER_DAYS or \
                own[-2][1] >= pd.Timestamp(old["valid_to"]):
            continue
        rest = (own[-1][0] - own[-2][1]).days
        if rest <= LONG_REST_DAYS and last_evidence(sightings.get(old["ticker"], []), old) > listing._iso(own[-1][0]):
            continue
        d.loc[ix, ["valid_to", "valid_to_max"]] = listing._iso(own[-2][1])
        d.loc[nxt, ["valid_from", "valid_from_min"]] = listing._iso(own[-1][0])
        d.loc[nxt, "start_date_basis"] = "first_exchange_trade"
    return d


def side_by_side(identity: pd.DataFrame, spells: dict) -> pd.DataFrame:
    """No ticker change between two symbols of one company that were listed together (A and B shares, tracking stocks)."""
    d = identity.copy()
    held: dict[tuple[str, str], list[tuple]] = {}
    for ticker, issuer, a, b in zip(d["ticker"], d["issuer_id"], d["valid_from"], d["valid_to"]):
        held.setdefault((ticker, issuer), []).append((pd.Timestamp(a), listing._day(b)))
    wrong = []
    rows = d.loc[d["next_ticker"].fillna("").ne("") & d["valid_to"].fillna("").ne(""), ["issuer_id", "next_ticker", "valid_to"]]
    for ix, issuer, nxt, b in rows.itertuples():
        before = pd.Timestamp(b) - pd.Timedelta(days=listing.RENAME_OVERLAP_DAYS)
        if any(x <= before <= y for x, y in held.get((nxt, issuer), [])) and listing.spell_on(spells.get(nxt, []), before):
            wrong.append(ix)
    d.loc[wrong, ["end_reason", "next_ticker"]] = ""
    return d


def last_listed_day(row: dict, spells: dict, otc: dict[str, list[tuple]], last_day: pd.Timestamp) -> str:
    """Last exchange trade when the stock then traded over the counter for weeks, else ''. A halt is not an exit."""
    start, end = pd.Timestamp(row["valid_from"]), min(listing._day(row["valid_to"]), last_day)
    if end <= listing.FINRA_START:
        return ""
    own = [s for s in spells.get(row["ticker"], []) if s[0] <= end and s[1] >= start]
    own = [s for s in own if (s[1] - s[0]).days > listing.LEFT_DAYS] or own             # a single day is a reporting error
    left = min(own[-1][1], end) if own else None
    if left is None or (end - left).days <= LEFT_EXCHANGE_DAYS:
        return ""
    after = sum(n for a, b, n in otc.get(row["ticker"], []) if a > left and a <= end)
    return listing._iso(left) if after >= OTC_DAYS else ""


def number_periods(identity: pd.DataFrame) -> pd.DataFrame:
    """`segment`: 1 for the first period of a ticker, 2 for the next one, once rows were added and dropped."""
    d = identity.sort_values(["ticker", "valid_from"], kind="stable").reset_index(drop=True)
    return d.assign(segment=d.groupby("ticker").cumcount() + 1)


def exchange_of_period(identity: pd.DataFrame, spans: dict[str, list[tuple]]) -> pd.DataFrame:
    """A closed period keeps the exchange of its own last lists, not the one its ticker or company has today.

    Before 2007 the NASDAQ gave no ticker of one to three letters. When only the text of a filing puts such a
    ticker there, it is the symbol of the stock in Toronto, London or Vancouver, and its exchange stays unknown."""
    d = identity.copy()
    sources = d["sources"].fillna("").str.split(",").map(set)
    fix = {}
    rows = d.loc[d["valid_to"].fillna("").ne("") & d["exchange_group"].isin(listing.LISTED), ["ticker", "valid_from", "valid_to", "exchange_group"]]
    for ix, ticker, a, b, group in rows.itertuples():
        first, last = pd.Timestamp(a), pd.Timestamp(b)
        during = [s for s in spans.get(ticker, []) if s[0] <= last and s[1] >= first]
        seen = max(during, key=lambda s: (min(s[1], last), s[0]), default=None)
        if seen and seen[2] in listing.CORE and seen[2] != group and (last - min(seen[1], last)).days <= listing.QUARTER_DAYS:
            fix[ix] = seen[2]
        elif not during and group == "NASDAQ" and len(ticker) <= 3 and ticker.isalpha() and b < listing.SHORT_TICKERS_NYSE_UNTIL:
            fix[ix] = "" if sources[ix] <= TEXT_SOURCES else "NYSE"
    for column in ("exchange", "exchange_group"):
        d.loc[list(fix), column] = list(fix.values())
    d.loc[list(fix), "scope"] = [scope.scope_of(c, g) for c, g in zip(d.loc[list(fix), "security_class"], fix.values())]
    return d
