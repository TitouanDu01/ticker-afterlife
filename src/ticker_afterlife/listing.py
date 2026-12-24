"""Corrections applied to the identity table once every ticker period is rebuilt.

The sources disagree on when a ticker moved, and most of them only keep the latest state of
a company. This module uses dated evidence to repair that:

- exchanges by date: the quarterly lists say where a ticker was listed on each date, so a
  stock that later went to the OTC market or to the Texas exchange keeps its NYSE or NASDAQ
  years (`core_exchange`, `core_to`, `exchanges`, and `exchanges_since`, the first day seen on each);
- the SEC file says "NYSE" for the NYSE American too: the dated lists decide (`coarse_nyse`);
- ticker changes: the old symbol stays a few weeks in some lists after the new one starts,
  so the old period is cut on the day before the new one;
- dates that come from a quarterly list are replaced by the first or last day the ticker was
  traded on an exchange in the FINRA files (from August 2009);
- a holder that only an outdated list still shows as listed is closed (`settle_open`);
- a ticker that still trades and is still in the latest NASDAQ directory is not closed;
- the dates of the best-known stocks are checked by hand, with the page they come from.

Every function returns a new table and leaves its input unchanged.
"""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from . import scope

CORE = ("NYSE", "NASDAQ")
COMPANY = ["issuer_id", "cik", "issuer_name"]
END = ["valid_to", "valid_to_max", "is_active", "end_reason", "next_ticker"]
LISTED = {"NYSE", "NASDAQ", "NYSE American", "NYSE Arca", "Cboe", "TXSE"}
DATED_SOURCES = ("nasdaq_daily", "nasdaq_cross")   # runs whose exchange is the one of that day
HISTORY = "venue_history.parquet"
FINRA_START = pd.Timestamp("2009-08-20")           # the files start on 3 August; a run open on day one says nothing
QUARTER_DAYS = 100                                 # longest wait between two quarterly lists
RENAME_OVERLAP_DAYS = 45
RENAME_GAP_DAYS = 5                                 # a weekend or a holiday between the two symbols
BAD_FILE_DAYS = {"2009-10-01", "2011-08-10", "2013-12-09"}      # the exchange file of these days also has OTC tickers, up to 2,000
RUN_GAP_DAYS = 12                                  # thin stocks do not trade every day
STALE_DAYS = 10
NEW_HOLDER_DAYS = 30                               # trades this long after the last holder belong to the next one
CROSS_LAST_DAY = pd.Timestamp("2006-11-30")        # last date of the 2004-2006 NASDAQ list
UNKNOWN_EXIT_DAYS = 400
MIN_LISTED_DAYS = 60
FOUR_LETTERS_NASDAQ_UNTIL = "2019-01-01"           # before that, a four-letter ticker without an exchange in any source was on NASDAQ (checked by hand)
QUARTERLY_LISTS_START = "2003-10-02"                # before, a period without an exchange often has no good end date either
SHORT_TICKERS_NYSE_UNTIL = "2007-01-01"             # before 2007 the NASDAQ gave no ticker of one to three letters
NEW_HOLDER_GAP_DAYS = 90                           # no exchange trade for that long, then another name
LEFT_DAYS = 4                                      # absent from the directory and not traded since
SAME_COMPANY = 75
SAME_DAYS = 60                                      # HUBA and HUB.A side by side; VIA.B became VIAB in a day
DOTTED_GAP_DAYS = 400                               # the two spellings are up to four quarterly lists apart
SNAP_DAYS = 7                                       # an announced date and the trade it stands for
THIN_RUN_DAYS = 30                                  # a share that trades a few days, then rests: separate shares of a SPAC
FIRST_TRADE_DAYS = 60                               # the SEC file can give a ticker weeks before the first trade
ARTICLES = {"THE", "D", "B", "A"}
MOVED = {"OTC": "moved_to_otc"}
OPEN = pd.Timestamp.max.normalize()

Span = tuple[pd.Timestamp, pd.Timestamp]


def _day(value) -> pd.Timestamp:
    return pd.Timestamp(value) if isinstance(value, str) and value else OPEN


def _iso(day: pd.Timestamp) -> str:
    return day.date().isoformat()


# ---------- exchanges by date ----------

def _join_dot(tickers: pd.Series, groups: pd.Series) -> pd.Series:
    """LBRD.A is LBRDA on NASDAQ, where a fifth letter names the share class and no ticker has a dot."""
    dotted = groups.eq("NASDAQ") & tickers.str.fullmatch(r"[A-Z]{4}\.[A-Z]").fillna(False).astype(bool)
    return tickers.where(~dotted, tickers.str.replace(".", "", regex=False))


def compile_history(folder: Path) -> pd.DataFrame:
    """Quarterly lists (one file per date) -> ticker, exchange group, first and last date seen."""
    parts = []
    for path in sorted(folder.glob("*.parquet")):
        frame = pd.read_parquet(path, columns=["ticker", "primary_exchange"])
        parts.append(pd.DataFrame({"ticker": frame["ticker"], "day": path.stem,
                                   "group": frame["primary_exchange"].fillna("").map(scope.exchange_group)}))
    return _runs_of_lists(pd.concat(parts, ignore_index=True))


def compile_printed_lists(path: Path) -> pd.DataFrame:
    """The same table from the printed and archived symbol lists of 1990-2004, over-the-counter market included."""
    if not path.exists():
        return pd.DataFrame(columns=["ticker", "group", "first", "last"])
    frame = pd.read_parquet(path, columns=["ticker", "exchange", "date", "company"])
    runs = _runs_of_lists(pd.DataFrame({"ticker": frame["ticker"], "day": frame["date"].astype(str).str[:10], "name": frame["company"],
                                        "group": frame["exchange"].fillna("").map(scope.exchange_group)}), gaps=False)
    return runs[runs["group"].eq("OTC") | runs["first"].ne(runs["last"])]      # one listed sighting alone proves little


def _runs_of_lists(lists: pd.DataFrame, gaps: bool = True) -> pd.DataFrame:
    lists = lists.assign(ticker=_join_dot(lists["ticker"], lists["group"]))
    seen = lists[lists["group"] != ""].drop_duplicates(["ticker", "day"]) if not gaps else lists.drop_duplicates(["ticker", "day"])
    seen = seen.sort_values(["ticker", "day"])
    dates = {d: i for i, d in enumerate(sorted(seen["day"].unique()))}
    step = seen["day"].map(dates)
    new = (seen["ticker"] != seen["ticker"].shift()) | (seen["group"] != seen["group"].shift())
    if gaps:                                            # absent from one list: a new run
        new |= step.diff() != 1
    if "name" in seen:                                  # another company on the ticker: a new run
        new |= pd.Series([not _alike(a, b) for a, b in zip(seen["name"], seen["name"].shift())], index=seen.index, dtype=bool)
    out = seen.assign(run=new.cumsum()).groupby("run").agg(
        ticker=("ticker", "first"), group=("group", "first"), first=("day", "first"), last=("day", "last"))
    return out[out["group"] != ""].reset_index(drop=True)


def venue_spans(history: pd.DataFrame, runs: list[pd.DataFrame]) -> dict[str, list[tuple]]:
    """ticker -> [(first day, last day, exchange group)], oldest first."""
    frames = [history[["ticker", "group", "first", "last"]]]
    for run in runs:
        frames.append(pd.DataFrame({"ticker": run["ticker"], "group": run["exchange"].map(scope.exchange_group),
                                    "first": run["first_seen"], "last": run["last_seen"]}))
    table = pd.concat(frames, ignore_index=True)
    table = table[table["group"].isin(LISTED)].sort_values(["first", "last"])
    spans: dict[str, list[tuple]] = {}
    for ticker, group, first, last in table.itertuples(index=False):
        spans.setdefault(ticker, []).append((pd.Timestamp(first), pd.Timestamp(last), group))
    return spans


def merge_runs(runs: pd.DataFrame) -> dict[str, list[Span]]:
    """Exchange-traded spells per ticker, short holes closed."""
    listed = runs[runs["venue"].eq("listed") & ~(runs["first_date"].eq(runs["last_date"]) & runs["first_date"].astype(str).str[:10].isin(BAD_FILE_DAYS))]
    out: dict[str, list[Span]] = {}
    frame = listed.assign(a=pd.to_datetime(listed["first_date"]), b=pd.to_datetime(listed["last_date"]))
    for ticker, a, b in frame.sort_values(["ticker", "a"])[["ticker", "a", "b"]].itertuples(index=False):
        spells = out.setdefault(ticker, [])
        if spells and (a - spells[-1][1]).days <= RUN_GAP_DAYS:
            spells[-1] = (spells[-1][0], max(b, spells[-1][1]))
        else:
            spells.append((a, b))
    return out


def spell_on(spells: list[Span], day: pd.Timestamp) -> Span | None:
    return next((s for s in spells if s[0] <= day <= s[1]), None)


def fill_exchange(identity: pd.DataFrame, traded: pd.DataFrame, spans: dict[str, list[tuple]] | None = None,
                  printed: dict[str, list[tuple]] | None = None) -> pd.DataFrame:
    """No source of the period names the exchange: a list of that time gives it with the same company, or the
    four-letter ticker traded on one before 2019, which means NASDAQ (JAVA, Sun)."""
    d = identity.copy()
    for ix, ticker, a, b, name in d.loc[d["exchange"].fillna("").eq("") & d["valid_from"].ge(QUARTERLY_LISTS_START), ["ticker", "valid_from", "valid_to", "issuer_name"]].itertuples():
        during = [s for s in (spans or {}).get(ticker, []) if s[0] <= _day(b) and s[1] >= _day(a) and s[2] in CORE]
        named = any(first <= (b or "9999") and last >= a and seen and _alike(name, seen) for first, last, _, seen in (printed or {}).get(ticker, []))
        if during and named and not re.fullmatch(r"[A-Z]{4}[QE]", ticker):      # Q, E: in bankruptcy, late with its reports
            d.at[ix, "exchange"] = max(during, key=lambda s: s[1])[2]
    listed = traded[(traded["venue"] == "listed") & (traded["n_days"] >= MIN_LISTED_DAYS)]
    days: dict[str, list[tuple[str, str]]] = {}
    for ticker, a, b in zip(listed["ticker"], listed["first_date"].astype(str), listed["last_date"].astype(str)):
        days.setdefault(ticker, []).append((a[:10], b[:10]))
    blank = d["exchange"].fillna("").eq("") & d["ticker"].str.fullmatch(r"[A-Z]{4}[ABK]?") & (d["valid_from"] < FOUR_LETTERS_NASDAQ_UNTIL)
    fits = [any(a <= (end or "9999") and b >= start for a, b in days.get(t, []))
            for t, start, end in zip(d.loc[blank, "ticker"], d.loc[blank, "valid_from"], d.loc[blank, "valid_to"])]
    ix = d.index[blank][pd.Series(fits, dtype=bool).to_numpy()]
    d.loc[ix, "exchange"] = "NASDAQ"
    return d


def coarse_nyse(identity: pd.DataFrame, spans: dict[str, list[tuple]]) -> pd.DataFrame:
    """The SEC file calls the NYSE American and the NYSE Arca "NYSE": take the market of the last dated list."""
    d = identity.copy()
    latest = max((s[1] for held in spans.values() for s in held), default=OPEN)
    rows = d.loc[d["exchange_group"].eq("NYSE") & d["ticker"].isin(spans), ["ticker", "valid_from", "valid_to"]]
    fix = {}
    for ix, ticker, a, b in rows.itertuples():
        first, last = _day(a), min(_day(b), latest)
        during = [s for s in spans[ticker] if s[0] <= last and s[1] >= first]
        if during:
            end = max(during, key=lambda s: (s[1], s[0]))
            if end[2] in ("NYSE American", "NYSE Arca") and (last - end[1]).days <= QUARTER_DAYS:
                fix[ix] = end[2]
    for column in ("exchange", "exchange_group"):
        d.loc[list(fix), column] = list(fix.values())
    d.loc[list(fix), "scope"] = [scope.scope_of(c, g) for c, g in zip(d.loc[list(fix), "security_class"], fix.values())]
    return d


def exchange_path(row: dict, spans: list[tuple], listed: list[tuple] = ()) -> dict:
    """Exchanges of one period in order, and its NYSE / NASDAQ part when it later left them."""
    first, last = _day(row["valid_from"]), _day(row["valid_to"])
    during = [s for s in spans if s[0] <= last and s[1] >= first]
    during = [s for s in during if not any(o[2] != s[2] and o[0] <= s[0] and s[1] <= o[1] for o in during)]     # two lists disagree for a few weeks
    path, since = [], []
    for a, _, group in during:
        if not path or path[-1] != group:
            path.append(group)
            since.append(_iso(a) if since else row["valid_from"])
    now = row["exchange_group"]
    if now and (not path or path[-1] != now):
        path.append(now)
        since.append("" if since else row["valid_from"])        # '': no list gives the day of the move
    named = [_day(b) for a, b, _, name in listed if _day(a) <= last and _alike(row.get("issuer_name"), name)]
    return {**_core_part(now, last, path, [s for s in during if s[2] in CORE], named), "exchanges_since": ">".join(since)}


def _core_part(now: str, last: pd.Timestamp, path: list[str], core: list[tuple], named: list[pd.Timestamp] = ()) -> dict:
    if now in CORE or not now or not core:
        return {"exchanges": ">".join(path), "core_exchange": now if now in CORE else "", "core_to": ""}
    if now == "TXSE":                                   # still a listed stock, on a third exchange
        return {"exchanges": ">".join(path), "core_exchange": "TXSE", "core_to": ""}
    end = max(s[1] for s in core)
    if end == CROSS_LAST_DAY and (last - end).days <= UNKNOWN_EXIT_DAYS:
        end = last                                      # that list simply stops there
    elif end == CROSS_LAST_DAY and now == "OTC":
        end = max([end, *named])                        # the quarterly lists, which have no OTC stock, go on
    end = min(end, last)
    return {"exchanges": ">".join(path), "core_exchange": core[-1][2], "core_to": _iso(end)}


def nasdaq_threshold_days(runs: pd.DataFrame) -> dict[tuple[str, str], list[tuple]]:
    """(ticker, CIK) -> [(first day, last day, "NASDAQ")] on the Reg SHO threshold lists, oldest first."""
    days: dict[tuple[str, str], list[tuple]] = {}
    for ticker, cik, a, b in runs.loc[runs["exchange"].eq("NASDAQ"), ["ticker", "cik", "first_seen", "last_seen"]].sort_values(["first_seen", "last_seen"]).itertuples(index=False):
        days.setdefault((ticker, cik), []).append((pd.Timestamp(a), pd.Timestamp(b), "NASDAQ"))
    return days


def add_exchanges(identity: pd.DataFrame, spans: dict, spells: dict, left_days: dict[str, str] | None = None,
                  listed: dict[str, list[tuple]] | None = None, threshold: dict[tuple[str, str], list[tuple]] | None = None) -> pd.DataFrame:
    """Columns exchanges, exchanges_since, core_exchange, core_to, core_end_reason; scope follows the NYSE/NASDAQ part.

    `threshold` (see nasdaq_threshold_days) only counts when no other list shows the company on an exchange (Atrinsic).
    These lists give a few days here and there: used everywhere, they moved good dates."""
    rows, left_days = [], left_days or {}
    for row in identity[["ticker", "cik", "issuer_name", "valid_from", "valid_to", "exchange_group", "security_class", "scope"]].to_dict("records"):
        named = (listed or {}).get(row["ticker"], [])
        info = exchange_path(row, spans.get(row["ticker"], []), named)
        if not info["core_exchange"] and (row["ticker"], row["cik"]) in (threshold or {}):
            info = exchange_path(row, threshold[row["ticker"], row["cik"]], named)
        reason, sc = "", row["scope"]
        left_on = left_days.get(row["ticker"] + row["valid_from"], "") if row["exchange_group"] in CORE else ""
        if info["core_to"]:
            left, until = pd.Timestamp(info["core_to"]), _day(row["valid_to"])
            if row["exchange_group"] == "OTC":          # last exchange-traded day of the company
                days = [b for a, b in spells.get(row["ticker"], []) if a <= until and b >= left and (b - a).days >= STALE_DAYS]
                left = max([left] + [min(b, until) for b in days])
            stayed = (until - left).days <= STALE_DAYS      # the late "OTC" label belongs to its last days
            info["core_to"] = "" if stayed else _iso(left)
        if info["core_to"]:
            reason = MOVED.get(row["exchange_group"], "moved_to_other_exchange")
        if left_on and not info["core_to"]:
            info["core_to"], reason = left_on, MOVED["OTC"]
        if info["core_exchange"] and row["security_class"] in scope.STOCK_CLASSES:
            sc = scope.CORE_SCOPE
        rows.append({**info, "core_end_reason": reason, "scope": sc})
    extra = pd.DataFrame(rows, index=identity.index)
    return _renamed_in_texas(identity.drop(columns="scope").assign(**{c: extra[c] for c in extra}))


def _renamed_in_texas(identity: pd.DataFrame) -> pd.DataFrame:
    """A stock that took a new ticker after its move to the Texas exchange stays the same listed stock."""
    before = identity[identity["core_exchange"].eq("TXSE") & identity["next_ticker"].fillna("").ne("")]
    known = set(zip(before["cik"], before["next_ticker"]))
    mine = [k in known for k in zip(identity["cik"], identity["ticker"])]
    mine = pd.Series(mine, index=identity.index) & identity["exchange_group"].eq("TXSE") & identity["core_exchange"].eq("")
    return identity.assign(core_exchange=identity["core_exchange"].mask(mine, "TXSE"), scope=identity["scope"].mask(mine, scope.CORE_SCOPE))


def core_table(identity: pd.DataFrame) -> pd.DataFrame:
    """NYSE and NASDAQ stocks: a period stops on the day the stock left these exchanges."""
    core = identity[identity["scope"] == scope.CORE_SCOPE].copy()
    if "core_to" not in core:
        return core
    left = core["core_to"].fillna("").ne("")
    core["exchange_group"] = core["core_exchange"].where(core["core_exchange"].ne(""), core["exchange_group"])
    core["valid_to"] = core["core_to"].where(left, core["valid_to"])
    core["end_reason"] = core["core_end_reason"].where(left, core["end_reason"])
    core["next_ticker"] = core["next_ticker"].where(~left, "")
    core["is_active"] = core["is_active"] & ~left
    if "exchanges_since" in core:
        paths = [path_until(p, s, b or "") for p, s, b in zip(core["exchanges"], core["exchanges_since"], core["valid_to"])]
        core["exchanges"], core["exchanges_since"] = [p[0] for p in paths], [p[1] for p in paths]
    return core


def path_until(path: str, since: str, end: str) -> tuple[str, str]:
    """The exchanges of a period, without the market the stock went to after its last day here."""
    steps = list(zip(path.split(">"), since.split(">")))
    kept = [(g, d) for k, (g, d) in enumerate(steps)
            if k == 0 or (d and (not end or d <= end)) or (not d and (not end or g in (*CORE, "TXSE")))]
    return ">".join(g for g, _ in kept), ">".join(d for _, d in kept)


# ---------- dates ----------

def _alike(a, b) -> bool:
    """Two printed names of one company: same first word, or close spelling. A missing name decides nothing."""
    if not isinstance(a, str) or not isinstance(b, str) or not a.strip() or not b.strip():
        return True
    x, y = (re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"[.']", "", n.upper())).split() for n in (a, b))
    x, y = ([w for w in words if w not in ARTICLES] or words for words in (x, y))
    return not x or not y or x[0] == y[0] or fuzz.token_set_ratio(" ".join(x), " ".join(y)) >= SAME_COMPANY


def _same_company(row: dict, listed_name: str) -> bool:
    """The first word of the name in the directory is one of the words known for this holder."""
    words = [w for w in re.sub(r"[^A-Z0-9 ]", " ", listed_name.split(" - ")[0].upper()).split() if w not in ARTICLES]
    known = f"{row['issuer_name'] or ''} {row['names_seen'] or ''}".upper()
    return not words or words[0] in re.sub(r"[^A-Z0-9 ]", " ", known).split() or \
        fuzz.token_set_ratio(listed_name.upper(), str(row["issuer_name"]).upper()) >= SAME_COMPANY


def directory_names(runs: pd.DataFrame, tickers) -> dict[str, list[tuple[str, str]]]:
    """ticker -> [(first day, name)] in the daily directory, oldest first. A new spelling also starts a new line."""
    names: dict[str, list[tuple[str, str]]] = {}
    rows = runs[runs["ticker"].isin(tickers)].sort_values(["first_seen", "last_seen"], kind="stable")
    for ticker, first, name in rows[["ticker", "first_seen", "name"]].itertuples(index=False):
        names.setdefault(ticker, []).append((first, name))
    return names


def _next_holder_day(row: dict, names: list[tuple[str, str]]) -> str:
    """First day in the directory of the holders that came after this one, '' while it is still there."""
    day = ""
    for first, name in reversed(names):
        if _same_company(row, name):
            break
        day = first
    return day


def settle_open(identity: pd.DataFrame, traded: pd.DataFrame, directory: dict[str, str],
                names: dict[str, list[tuple[str, str]]] | None = None) -> pd.DataFrame:
    """Close, or move to the OTC market, the holders that only an outdated list still shows as listed.

    Two cases: the ticker stopped trading for months and the directory now gives it to someone else
    (ANSS, Ansys then an ETF); or it left the directory and no longer trades on an exchange.
    `names` (see directory_names): a period that an outdated list ends on or after the first day of the next
    holder also stops, when the trades start again with that one: the SEC file showed Ansys four days too long.
    """
    if not directory or traded.empty:
        return identity
    spells = merge_runs(traded)
    otc = traded[traded["venue"] == "otc"].groupby("ticker")["last_date"].max().map(pd.Timestamp)
    last_day = max(s[-1][1] for s in spells.values())
    d = identity.copy()
    group = d["exchange"].fillna("").map(scope.exchange_group)      # the column of that name is only added later, by scope.annotate
    names = {t: n for t, n in (names or {}).items() if t in directory}
    late = d["valid_to"].fillna("") >= d["ticker"].map({t: n[0][0] for t, n in names.items()}).fillna("9999")
    rows = d[(d["is_active"].astype(bool) | late) & group.isin(LISTED) & d["ticker"].isin(spells)]
    ends: dict[int, str] = {}
    moved: list[int] = []
    for ix, row in rows[["ticker", "issuer_name", "names_seen", "valid_from", "valid_to", "is_active"]].to_dict("index").items():
        own = [s for s in spells[row["ticker"]] if s[1] >= _day(row["valid_from"])]
        came = "" if row["is_active"] else _next_holder_day(row, names[row["ticker"]])
        if not own or not (row["is_active"] or "" < came <= row["valid_to"]):
            continue
        if row["ticker"] in directory:
            # an old halt of a renamed company is not the arrival of someone else
            back = own[0][0] if row["is_active"] else _day(came) - pd.Timedelta(days=RENAME_GAP_DAYS)
            stops = [a[1] for a, b in zip(own, own[1:]) if (b[0] - a[1]).days >= NEW_HOLDER_GAP_DAYS and b[0] >= back]
            if stops and not _same_company(row, directory[row["ticker"]]):
                ends[ix] = _iso(stops[-1])
        elif (last_day - own[-1][1]).days >= LEFT_DAYS:
            if row["ticker"] in otc.index and otc[row["ticker"]] >= last_day - pd.Timedelta(days=QUARTER_DAYS):
                moved.append(ix)
            else:
                ends[ix] = _iso(own[-1][1])
    ix = list(ends)
    d.loc[ix, "valid_to"] = d.loc[ix, "valid_to_max"] = list(ends.values())
    d.loc[ix, "is_active"] = False
    for column in {"exchange", "exchange_group"} & set(d.columns):
        d.loc[moved, column] = "OTC"
    return d


def name_key(issuer_id: str, name: str) -> str:
    """Company key made of a name. When the usual cleaning leaves three letters or less ("D T" for both A D T Ltd
    and D A T A, nothing at all for Limited Inc), the whole name is the key, with its initials joined."""
    if not issuer_id.startswith("NAME:") or len(issuer_id[5:].replace(" ", "")) > 3:
        return issuer_id
    words = re.sub(r"[^A-Z0-9 ]", " ", str(name or "").upper().replace(".", " ")).split()
    text = " ".join(words)
    joined = re.sub(r"\b(\w) (?=\w\b)", r"\1", text)
    return f"NAME:{joined}" if joined else issuer_id


def name_keys(identity: pd.DataFrame) -> pd.DataFrame:
    return identity.assign(issuer_id=[name_key(str(i), n) for i, n in zip(identity["issuer_id"], identity["issuer_name"])])


def join_dotted(identity: pd.DataFrame) -> pd.DataFrame:
    """Five-letter NASDAQ tickers that a quarterly list printed with a dot: renamed, or merged with the same stock."""
    d = identity.copy()
    fixed = _join_dot(d["ticker"], d["exchange"].fillna("").map(scope.exchange_group))
    drop: list[int] = []
    for ix in d.index[fixed != d["ticker"]]:
        row = d.loc[ix]
        start, end = _day(row["valid_from"]), _day(row["valid_to"])
        others = d[(d["ticker"] == fixed[ix]) & ~d.index.isin(drop)]
        wait = [max((_day(a) - end).days, (start - _day(b)).days) for a, b in zip(others["valid_from"], others["valid_to"])]
        alike = [r["issuer_id"] == row["issuer_id"] or _same_company(r, str(row["issuer_name"])) for r in others.to_dict("records")]
        same = others[[a and w <= DOTTED_GAP_DAYS for a, w in zip(alike, wait)]]
        if same.empty and not any(w <= 0 for w in wait):
            d.loc[ix, "ticker"] = fixed[ix]
            continue
        drop.append(ix)
        if same.empty:
            continue
        first, last = same["valid_from"].idxmin(), same["valid_from"].idxmax()
        if start < _day(d.loc[first, "valid_from"]):
            d.loc[first, ["valid_from", "valid_from_min"]] = row["valid_from"]
        if not d.loc[last, "is_active"] and end > _day(d.loc[last, "valid_to"]):
            d.loc[last, ["valid_to", "valid_to_max"]] = _iso(end)
    return _number(d.drop(index=drop))


def add_evidence(d: pd.DataFrame, kept: int, gone: int) -> None:
    """The row that stays also has the sources, the names and the observations of the one that goes."""
    for column, sep in (("sources", ","), ("names_seen", " | ")):
        words = [w for w in f"{d.at[kept, column] or ''}{sep}{d.at[gone, column] or ''}".split(sep) if w]
        d.at[kept, column] = sep.join(sorted(set(words)) if sep == "," else dict.fromkeys(words))
    d.at[kept, "n_obs"] = int(d.at[kept, "n_obs"]) + int(d.at[gone, "n_obs"])


def _take_days(d: pd.DataFrame, kept: int, gone: int) -> None:
    """The kept period also covers the days of the other spelling, up to the next period of its own symbol. A start on
    1 January is only a year."""
    own = [(_day(a), _day(b)) for ix, a, b in d.loc[d["ticker"].eq(d.at[kept, "ticker"]), ["valid_from", "valid_to"]].itertuples() if ix != kept]
    first, last = _day(d.at[kept, "valid_from"]), _day(d.at[kept, "valid_to"])
    start, end = _day(d.at[gone, "valid_from"]), _day(d.at[gone, "valid_to"])
    if start < first and not d.at[gone, "valid_from"].endswith("-01-01") and not any(a < first and b >= start for a, b in own):
        d.loc[kept, ["valid_from", "valid_from_min"]] = d.at[gone, "valid_from"]
    if end > last and not any(first < a <= end for a, _ in own):
        d.loc[kept, END] = d.loc[gone, END]


def one_spelling(identity: pd.DataFrame) -> pd.DataFrame:
    """A share class of the NYSE has a dot (HUB.A), but some companies and old lists write HUBA: the same stock, kept
    under the symbol with the dot and under the SEC number. On NASDAQ it is the other way round (MECA)."""
    d = identity.copy()
    group = d["exchange"].fillna("").map(scope.exchange_group)
    drop: list[int] = []
    for ix in d.index[group.isin(CORE) & d["ticker"].str.fullmatch(r"[A-Z]{1,4}\.[A-CKL]").fillna(False).astype(bool)]:
        row = d.loc[ix]
        others = d[d["ticker"].eq(row["ticker"].replace(".", "")) & ~d.index.isin(drop)]
        for jx, other in zip(others.index, others.to_dict("records")):
            both = min(_day(row["valid_to"]), _day(other["valid_to"])) - max(_day(row["valid_from"]), _day(other["valid_from"]))
            if both.days < SAME_DAYS:
                continue
            if other["issuer_id"] != row["issuer_id"] and not _same_company(other, str(row["issuer_name"])):
                continue
            kept, gone = (jx, ix) if group[ix] == "NASDAQ" else (ix, jx)
            _take_days(d, kept, gone)
            add_evidence(d, kept, gone)
            if not d.loc[kept, "cik"] and d.loc[gone, "cik"]:
                d.loc[kept, COMPANY] = d.loc[gone, COMPANY]
            drop.append(gone)
    return _number(d.drop(index=drop))


def _number(identity: pd.DataFrame) -> pd.DataFrame:
    """`segment` counts the holders of a ticker in order of their first day."""
    d = identity.sort_values(["ticker", "valid_from"], kind="stable").reset_index(drop=True)
    return d.assign(segment=d.groupby("ticker").cumcount() + 1)


def last_market(identity: pd.DataFrame, printed: pd.DataFrame, listed_later: dict[str, list[tuple]]) -> pd.DataFrame:
    """A stock that the last printed lists show over the counter had left the exchange, whatever the first list said."""
    runs: dict[str, list[tuple]] = {}
    for ticker, group, first, last in printed[["ticker", "group", "first", "last"]].itertuples(index=False):
        runs.setdefault(ticker, []).append((pd.Timestamp(first), pd.Timestamp(last), group))
    d = identity.copy()
    group = d["exchange"].fillna("").map(scope.exchange_group)
    moved = []
    for ix, ticker, a, b in d.loc[group.isin(CORE) & d["ticker"].isin(runs), ["ticker", "valid_from", "valid_to"]].itertuples():
        start, end = _day(a), _day(b)
        own = [r for r in runs[ticker] if r[0] <= end and r[1] >= start]
        if own and own[-1][2] == "OTC" and own[-1][1] > own[-1][0] and (end - own[-1][1]).days <= STALE_DAYS and \
                not any(s[1] >= own[-1][0] and s[0] <= end for s in listed_later.get(ticker, [])):
            moved.append(ix)
    d.loc[moved, "exchange"] = "OTC"
    return d


def extend_by_lists(identity: pd.DataFrame, lists: pd.DataFrame) -> pd.DataFrame:
    """Periods that stop with their source (the 2004 symbol lists) while the quarterly lists go on with the same company."""
    lists = lists.assign(ticker=_join_dot(lists["ticker"], lists["exchange"].fillna("").map(scope.exchange_group)))
    seen: dict[str, list[tuple]] = {}
    for ticker, name, first, last in lists[["ticker", "name", "first_seen", "last_seen"]].itertuples(index=False):
        seen.setdefault(ticker, []).append((pd.Timestamp(first), pd.Timestamp(last), str(name or "")))
    d = identity.copy()
    use = d.loc[d["ticker"].isin(seen), ["ticker", "issuer_name", "names_seen", "valid_from", "valid_to", "end_reason"]]
    later_start, ends = {}, {}
    for ix, row in use.sort_values(["ticker", "valid_from"], ascending=[True, False]).to_dict("index").items():
        nxt = later_start.get(row["ticker"], OPEN)
        later_start[row["ticker"]] = _day(row["valid_from"])
        if not row["valid_to"] or row["end_reason"]:
            continue
        end = _day(row["valid_to"])
        for first, last, name in sorted(seen[row["ticker"]]):
            if last > end and (first - end).days <= QUARTER_DAYS and last < nxt and _same_company(row, name):
                end = last
        if end > _day(row["valid_to"]):
            ends[ix] = _iso(end)
    d.loc[list(ends), "valid_to"] = d.loc[list(ends), "valid_to_max"] = list(ends.values())
    return d


def thin_start(name: str, start: str, run: Span, sightings: list[tuple] = ()) -> str:
    """First day of a share that is listed and seldom traded: the quarterly lists name it before its first trades.

    '' when the run is long (a stock trades every day after its IPO) or no list has the company before it."""
    if (run[1] - run[0]).days > THIN_RUN_DAYS:
        return ""
    listed = [max(first, start) for first, last, _, printed in sightings if first < _iso(run[0]) and last >= start and printed and _alike(name, printed)]
    return min(listed, default="")


def snap_to_trades(identity: pd.DataFrame, spells: dict[str, list[Span]], listed: dict[str, list[tuple]] | None = None) -> pd.DataFrame:
    """Announced dates (pricing day, day of the closing) moved to the first and last exchange-traded day, a week at most."""
    d = identity.assign(start_date_basis=identity.get("start_date_basis", ""))
    rows = d.loc[d["exchange_group"].isin(LISTED) & d["ticker"].isin(spells) & d["boundary_basis"].ne("checked_by_hand"),
                 ["ticker", "valid_from", "valid_to", "start_date_basis"]].sort_values(["ticker", "valid_from"])
    starts, ends, before = {}, {}, {}
    for ix, ticker, a, b, basis in rows.itertuples():
        runs, start, end = spells[ticker], _day(a), _day(b)
        first = next((s[0] for s in runs if abs((s[0] - start).days) <= SNAP_DAYS and s[0] > FINRA_START), None)
        if first is None and start > FINRA_START and not spell_on(runs, start):
            run = next((s for s in runs if 0 < (s[0] - start).days <= FIRST_TRADE_DAYS), None)
            thin = run and thin_start(d.at[ix, "issuer_name"], a, run, (listed or {}).get(ticker, ()))
            first = _day(thin) if thin else run and run[0]
        if basis != "checked_by_hand" and first is not None and first != start and first <= end and first > before.get(ticker, pd.Timestamp.min):
            starts[ix] = _iso(first)
        before[ticker] = end
        if b and end > FINRA_START:
            last = next((s[1] for s in runs if 0 < (end - s[1]).days <= SNAP_DAYS and s[1] > start), None)
            if last is not None:
                ends[ix] = _iso(last)
    order = list(rows.itertuples())
    for old, new in zip(order, order[1:]):              # the stock traded without a break between two lists
        if old.ticker == new.ticker and old.valid_to and SNAP_DAYS < (_day(new.valid_from) - _day(old.valid_to)).days <= QUARTER_DAYS \
                and any(s[0] <= _day(old.valid_to) and s[1] >= _day(new.valid_from) for s in spells[old.ticker]):
            ends[old.Index] = _iso(_day(new.valid_from) - pd.Timedelta(days=1))
    for column, fix in (("valid_from", starts), ("valid_to", ends)):
        d.loc[list(fix), column] = list(fix.values())
        d.loc[list(fix), f"{column}_{'min' if column == 'valid_from' else 'max'}"] = list(fix.values())
    d.loc[list(starts), "start_date_basis"] = "first_exchange_trade"
    return d


def cut_renames(identity: pd.DataFrame) -> pd.DataFrame:
    """Old symbol of a ticker change: ends the day before the new symbol starts."""
    columns = ["ticker", "cik", "valid_from", "valid_to", "security_class", "n_obs"]
    usable = identity.loc[identity["cik"].fillna("").ne("") & identity["security_class"].isin(scope.STOCK_CLASSES), columns]
    by_cik: dict[str, list[dict]] = {}
    for ix, row in usable.sort_values(["cik", "valid_from"]).to_dict("index").items():
        by_cik.setdefault(row["cik"], []).append({**row, "ix": ix, "start": _day(row["valid_from"]), "end": _day(row["valid_to"])})
    cuts: dict[int, tuple[str, str]] = {}
    for rows in by_cik.values():
        for new in rows if len(rows) > 1 else ():
            fits = [(old["n_obs"], old["ix"]) for old in rows
                    if old["ix"] not in cuts and old["valid_to"] and old["ticker"] != new["ticker"]
                    and old["security_class"] == new["security_class"] and old["start"] < new["start"]
                    and -RENAME_GAP_DAYS <= (old["end"] - new["start"]).days <= RENAME_OVERLAP_DAYS]
            if fits:
                ix = max(fits)[1]
                end = min(next(r["end"] for r in rows if r["ix"] == ix), new["start"] - pd.Timedelta(days=1))
                cuts[ix] = (_iso(end), new["ticker"])
    d = identity.copy()
    if cuts:
        ix = list(cuts)
        d.loc[ix, "valid_to"] = d.loc[ix, "valid_to_max"] = [cuts[i][0] for i in ix]
        d.loc[ix, "next_ticker"] = [cuts[i][1] for i in ix]
        d.loc[ix, "end_reason"] = "ticker_change"
    return d


def quarterly_dates(history: pd.DataFrame) -> set[str]:
    return set(history["first"]) | set(history["last"])


def trading_dates(identity: pd.DataFrame, spells: dict, listed_now: set[str], quarter_days: set[str]) -> pd.DataFrame:
    """Replace list dates by the first and last exchange-traded day of the same spell."""
    d = identity.copy()
    last_day = max((s[-1][1] for s in spells.values()), default=pd.Timestamp("1900-01-01"))
    changes: dict[int, dict] = {}
    listed = set(d.loc[d["exchange_group"].isin(LISTED), "ticker"]) & set(spells)
    use = d.loc[d["ticker"].isin(listed), ["ticker", "valid_from", "valid_to", "end_reason", "is_active"]]
    periods: dict[str, list[dict]] = {}
    for ix, row in use.sort_values(["ticker", "valid_from"]).to_dict("index").items():
        periods.setdefault(row["ticker"], []).append({"ix": ix, **row})
    for ticker, rows in periods.items():
        runs = spells[ticker]
        for i, row in enumerate(rows):
            nxt = _day(rows[i + 1]["valid_from"]) if i + 1 < len(rows) else None
            prev_end = _day(rows[i - 1]["valid_to"]) if i else None
            edit: dict = {}
            start = _day(row["valid_from"])
            if row["valid_from"] in quarter_days and start > FINRA_START:
                floor = max(FINRA_START, start - pd.Timedelta(days=QUARTER_DAYS))
                spell = spell_on(runs, start)
                firsts = [a for a, _ in runs if floor < a < start
                          and (prev_end is None or a > prev_end + pd.Timedelta(days=NEW_HOLDER_DAYS) or (spell and a == spell[0] and a > prev_end))]
                if firsts:
                    edit.update(valid_from=_iso(min(firsts)), valid_from_min=_iso(min(firsts)), start_date_basis="first_exchange_trade")
            if row["valid_to"] and row["end_reason"] in ("", None) and _day(row["valid_to"]) > FINRA_START:
                end = _day(row["valid_to"])
                spell = spell_on(runs, end)
                if spell and spell[1] >= last_day - pd.Timedelta(days=STALE_DAYS):
                    if nxt is None and ticker in listed_now:
                        edit.update(valid_to=None, valid_to_max=None, is_active=True)
                elif spell and spell[1] > end and (spell[1] - end).days <= QUARTER_DAYS and (nxt is None or spell[1] < nxt):
                    edit.update(valid_to=_iso(spell[1]), valid_to_max=_iso(spell[1]))
            if edit:
                rows[i].update({k: v for k, v in edit.items() if k in ("valid_from", "valid_to", "is_active")})
                changes[row["ix"]] = edit
    for column in ("valid_from", "valid_from_min", "valid_to", "valid_to_max", "is_active", "start_date_basis"):
        fix = {ix: e[column] for ix, e in changes.items() if column in e}
        if fix:
            values = d[column].copy()
            values.loc[list(fix)] = pd.Series(fix, dtype=object if column != "is_active" else bool)
            d[column] = values
    return d


def load_history(folder: Path, cache: Path) -> pd.DataFrame:
    """Exchange history: recompiled when the quarterly lists are on this machine, else the stored copy."""
    if folder.is_dir() and any(folder.glob("*.parquet")):
        history = compile_history(folder)
        history.to_parquet(cache, index=False)
        return history
    if cache.exists():
        return pd.read_parquet(cache)
    warnings.warn(f"no exchange history: {folder} and {cache} are both missing, listing dates stay uncorrected", stacklevel=2)
    return pd.DataFrame(columns=["ticker", "group", "first", "last"])


def _member(row: dict, check: dict, ciks: set[str] = frozenset()) -> bool:
    if row["cik"] and row["cik"] in ciks:
        return True
    names = f"{row['issuer_name'] or ''} {row['names_seen'] or ''}".lower()
    return row["exchange_group"] in LISTED | {"", "OTC"} and check["name"] in names


def checked_dates(identity: pd.DataFrame, checks: pd.DataFrame) -> pd.DataFrame:
    """Dates of well-known stocks checked by hand against a cited page (data/reference/checked_dates.csv).

    One line of `checks` is one stock on one ticker. Its periods are clipped to the checked days, the
    first and last are stretched to them, and one period that covers two stocks (Delta before and
    after its bankruptcy) is split. A stretch that would run over another holder is refused.
    """
    d = identity.copy()
    for ticker, group in checks.fillna("").groupby("ticker", sort=False):
        rows = d[d["ticker"] == ticker].sort_values("valid_from").to_dict("index")
        kept, used = [], set()
        for check in group.sort_values(["first_day", "last_day"]).to_dict("records"):
            lo, hi = check["first_day"] or "0000", check["last_day"] or "9999"
            named = {r["cik"] for r in rows.values() if _member(r, check) and r["cik"]}
            mine = [(ix, r) for ix, r in rows.items() if _member(r, check, named)]
            inside = [(ix, r) for ix, r in mine if r["valid_from"] <= hi and (r["valid_to"] or "9999") >= lo]
            if not inside:
                continue
            others = [r for ix, r in rows.items() if ix not in {i for i, _ in mine}]
            first, last = check["first_day"] or inside[0][1]["valid_from"], check["last_day"] or inside[-1][1]["valid_to"]
            if any(r["valid_from"] <= (last or "9999") and (r["valid_to"] or "9999") >= first for r in others):
                warnings.warn(f"checked date refused: {ticker} {check['name']} meets another holder", stacklevel=2)
                continue
            for n, (ix, r) in enumerate(inside):
                edit = {"relation_to_previous": "same_issuer"} if ix in used else {}
                if check["first_day"] and n == 0:
                    edit.update(valid_from=first, valid_from_min=first, start_date_basis="checked_by_hand",
                                start_source_url=check["first_source"])
                if check["last_day"] and n == len(inside) - 1:
                    early = abs((_day(r["valid_to"]) - pd.Timestamp(last)).days) > RENAME_OVERLAP_DAYS
                    edit.update(valid_to=last, valid_to_max=last, is_active=False, boundary_basis="checked_by_hand")
                    if early or not r["end_reason"]:                           # the known reason belongs to the later stock
                        edit.update(end_reason="delisted", next_ticker="")
                kept.append({**r, **edit})
                used.add(ix)
        if used:
            d = pd.concat([d.drop(index=list(used)), pd.DataFrame(kept)[list(d.columns)]], ignore_index=True)
            same = d.index[d["ticker"] == ticker]
            d.loc[same, "segment"] = d.loc[same, "valid_from"].rank(method="first").astype(int)
    return d.sort_values(["ticker", "valid_from"], kind="stable").reset_index(drop=True)


def next_symbols(identity: pd.DataFrame, changes: pd.DataFrame) -> pd.DataFrame:
    """Symbol changes read in a filing (data/reference/next_symbols.csv), each one written once, on the period that ends just before."""
    d = identity.copy()
    for change in changes.to_dict("records"):
        company = d[d["cik"].eq(change["cik"])]
        for start in sorted(company.loc[company["ticker"].eq(change["next_ticker"]), "valid_from"]):
            old = company[company["ticker"].eq(change["ticker"]) & ~company["is_active"] & company["valid_to"].lt(start)]
            if len(old):
                d.loc[old["valid_to"].idxmax(), ["end_reason", "next_ticker"]] = ["ticker_change", change["next_ticker"]]
                break
    return d


def refine(identity: pd.DataFrame, history: pd.DataFrame, runs: list[pd.DataFrame], traded: pd.DataFrame,
           listed_now: dict[str, str] | set[str], checks: pd.DataFrame | None = None, sightings: dict | None = None,
           list_days: set[str] = frozenset(), listed: dict | None = None, threshold: dict | None = None) -> pd.DataFrame:
    from . import cross_checks

    spells = merge_runs(traded)
    names_now = listed_now if isinstance(listed_now, dict) else {}
    d = identity
    if spells and sightings:
        d = cross_checks.drop_never_traded(cross_checks.end_at_last_evidence(d, sightings, spells), spells)
    d = trading_dates(cut_renames(d), spells, set(listed_now), quarterly_dates(history) | set(list_days))
    d = cut_renames(d)                                  # again: the start of the new symbol may have moved
    if checks is not None and len(checks):
        d = checked_dates(d, checks)
    spans = venue_spans(history, runs)
    d = snap_to_trades(d, spells, listed)
    if spells and names_now:
        d = cross_checks.follow_trades(d, spells, names_now, sightings or {})
        d = cross_checks.new_run_new_holder(d, spells, sightings or {})
        d = cross_checks.side_by_side(cross_checks.first_trades(d, spells, listed), spells)
    d = coarse_nyse(cross_checks.exchange_of_period(d, spans), spans)
    left = {}
    if spells:
        otc: dict[str, list[tuple]] = {}
        for t, a, b, n in traded.loc[traded["venue"].eq("otc"), ["ticker", "first_date", "last_date", "n_days"]].itertuples(index=False):
            otc.setdefault(t, []).append((pd.Timestamp(a), pd.Timestamp(b), int(n)))
        d = cross_checks.after_the_counter(d, spells, otc, spans)
        d = cross_checks.absent_from_lists(d, spells, spans, listed or {})
        last_day = max(s[-1][1] for s in spells.values())
        core = d.loc[d["exchange_group"].isin(CORE), ["ticker", "valid_from", "valid_to"]]
        left = {r["ticker"] + r["valid_from"]: cross_checks.last_listed_day(r, spells, otc, last_day) for r in core.to_dict("records")}
    return add_exchanges(d, spans, spells, left, listed, threshold)
