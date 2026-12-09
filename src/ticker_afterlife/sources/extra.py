"""Additional free sources found on 2026-11-12.

- FINRA OTC Daily List archives: yearly zips 2010-2014 (BB*.txt) and daily DL_*.txt
  files 2014-12 .. 2018-12 (the API covers 2019 on). OTC symbol / name changes,
  additions, deletions.
- Tiingo supported_tickers.zip (public, no key): one row per ticker lifetime with
  startDate / endDate back to the 1960s, delisted tickers included. No name, no CIK.
- Alpaca corporate actions (user's free keys): symbol changes with CUSIP, from 2018.
- Wikidata SPARQL: listings on NYSE / Nasdaq / NYSE American with ticker, dates and
  CIK when known (crowd-sourced, coarse dates: used as events and for evaluation).
- rreichel3/US-Stock-Symbols (GitHub): daily NASDAQ / NYSE / AMEX lists with names
  since 2021-01 (git history, sampled weekly).
"""
from __future__ import annotations

import io
import os
import zipfile
from datetime import date

import pandas as pd

from .. import config, http, symbols

UA = {"User-Agent": config.BROWSER_UA}
EV_COLS = ["date", "event_type", "old_ticker", "new_ticker", "cik", "old_name", "new_name", "reason"]

# ---------------- FINRA archives ----------------
FINRA_ARCHIVE = "https://otce.finra.org/otce/assets/archives/otcDailyList/{name}"
_FINRA_TYPES = {"SC": "symbol_change", "NC": "name_change", "SNC": "symbol_change", "A": "listing",
                "D": "deletion", "NSC": "symbol_change", "NSNC": "symbol_change"}


def _finra_text_type(t: str) -> str:
    t = t.lower()
    if "symbol" in t:
        return "symbol_change"
    if "name" in t:
        return "name_change"
    if "deletion" in t or "ineligible" in t or "deleted" in t:
        return "deletion"
    if "addition" in t or "reinstatement" in t:
        return "listing"
    return "other"


def parse_finra_archive(text: str) -> pd.DataFrame:
    """Both layouts: 2010-14 'DailyListDate|Type|NewSymbol|OldSymbol|NewName|OldName|EffDate'
    and 2014-18 'Daily List Date|Type|New Symbol|Old Symbol|New Company Name|...|Effective Date'."""
    lines = [ln for ln in text.splitlines() if ln.count("|") >= 6]
    if not lines:
        return pd.DataFrame(columns=EV_COLS)
    frame = pd.read_csv(io.StringIO("\n".join(lines)), sep="|", dtype=str, keep_default_na=False,
                        on_bad_lines="skip")
    cols = {c.replace(" ", "").lower(): c for c in frame.columns}
    need = ["type", "newsymbol", "oldsymbol"]
    if not all(k in cols for k in need):
        return pd.DataFrame(columns=EV_COLS)
    get = lambda *keys: next((frame[cols[k]] for k in keys if k in cols), pd.Series("", index=frame.index))  # noqa: E731
    raw_type = get("type").str.strip()
    typ = raw_type.str.upper()
    effraw = get("effdate", "effectivedate").str.strip()
    eff = pd.to_datetime(effraw, errors="coerce", format="%d-%b-%y")          # 2014-18: 02-JUN-16
    eff = eff.fillna(pd.to_datetime(effraw, errors="coerce", format="%m/%d/%Y"))  # 2010-14
    new_sym, old_sym = get("newsymbol").str.strip().str.upper(), get("oldsymbol").str.strip().str.upper()
    # additions list the symbol in OldSymbol in the 2010 layout; keep the non-empty one
    sym = new_sym.where(new_sym != "", old_sym)
    out = pd.DataFrame({
        "date": eff.dt.date.astype(str),
        "event_type": typ.map(_FINRA_TYPES).fillna(raw_type.map(_finra_text_type)),
        "old_ticker": old_sym.where(typ != "A", ""),
        "new_ticker": new_sym.where(typ != "D", ""),
        "cik": "", "old_name": get("oldname", "oldcompanyname"), "new_name": get("newname", "newcompanyname"),
        "reason": get("comments").str.slice(0, 120),
    })
    is_add = out["event_type"].eq("listing")
    is_del = out["event_type"].eq("deletion")
    out.loc[is_add, "new_ticker"] = sym[is_add]
    out.loc[is_add, "old_ticker"] = ""
    out.loc[is_del, "old_ticker"] = sym[is_del]
    out.loc[is_del, "new_ticker"] = ""
    changed = (old_sym != "") & (new_sym != "") & (old_sym != new_sym)
    out.loc[changed, "event_type"] = "symbol_change"
    out = out[out["event_type"] != "other"]
    return out[out["date"] != "NaT"]


def finra_archive_year_zip(year: int) -> list[str]:
    content = http.get(FINRA_ARCHIVE.format(name=f"Daily_List_{year}.zip"), headers=UA, timeout=120).content
    if content[:2] != b"PK":
        return []
    z = zipfile.ZipFile(io.BytesIO(content))
    return [z.read(n).decode("latin-1") for n in z.namelist() if "/BB" in n or n.startswith("BB")]


def finra_archive_day(day: date) -> str | None:
    resp = http.get(FINRA_ARCHIVE.format(name=f"DL_{day:%m%d%Y}.txt"), headers=UA, tries=2)
    return resp.text if "text/plain" in resp.headers.get("content-type", "") else None


# ---------------- Tiingo ----------------
TIINGO = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"
TIINGO_US = {"NYSE", "NASDAQ", "AMEX", "NYSE ARCA", "NYSE MKT", "BATS", "NYSE NAT", "OTCBB", "PINK",
             "OTCMKTS", "OTCGREY", "OTCQB", "OTCQX", "IEX"}


def tiingo_tickers() -> pd.DataFrame:
    z = zipfile.ZipFile(io.BytesIO(http.get(TIINGO, headers=UA, timeout=120).content))
    frame = pd.read_csv(z.open(z.namelist()[0]), dtype=str, keep_default_na=False)
    frame = frame[frame["exchange"].isin(TIINGO_US) & frame["assetType"].isin(["Stock", "ETF"])]
    frame = frame.copy()
    frame["ticker"] = frame["ticker"].map(symbols.canonical)
    return frame[frame["startDate"] != ""]


def tiingo_events(frame: pd.DataFrame, today: date) -> pd.DataFrame:
    """Vendor price coverage facts, never exchange listing/delisting events."""
    starts = pd.DataFrame({"date": frame["startDate"], "event_type": "price_coverage_start", "new_ticker": frame["ticker"],
                           "reason": frame["exchange"] + "; first available price, not listing date"})
    ended = frame[(frame["endDate"] != "") &
                  (pd.to_datetime(frame["endDate"], errors="coerce") < pd.Timestamp(today) - pd.Timedelta(days=7))]
    ends = pd.DataFrame({"date": ended["endDate"], "event_type": "price_coverage_end", "old_ticker": ended["ticker"],
                         "reason": ended["exchange"] + "; last available price, not confirmed delisting"})
    return pd.concat([starts, ends], ignore_index=True)


# ---------------- Alpaca ----------------
ALPACA = "https://data.alpaca.markets/v1/corporate-actions"


def alpaca_keys() -> dict | None:
    k, s = os.environ.get("APCA_API_KEY_ID"), os.environ.get("APCA_API_SECRET_KEY")
    return {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s} if k and s else None


def alpaca_symbol_changes(start: str, end: str) -> pd.DataFrame:
    headers = alpaca_keys()
    if headers is None:
        raise RuntimeError("Alpaca keys not set")
    rows, token = [], None
    while True:
        params = {"types": "name_change", "start": start, "end": end, "limit": 1000}
        if token:
            params["page_token"] = token
        data = http.get(ALPACA, params=params, headers=headers).json()
        rows += data.get("corporate_actions", {}).get("name_changes", [])
        token = data.get("next_page_token")
        if not token:
            break
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(columns=EV_COLS)
    return pd.DataFrame({"date": frame["process_date"], "event_type": "symbol_change",
                         "old_ticker": frame["old_symbol"].str.upper(), "new_ticker": frame["new_symbol"].str.upper(),
                         "reason": "cusip " + frame["old_cusip"].fillna("") + "->" + frame["new_cusip"].fillna("")})


# ---------------- Wikidata ----------------
WIKIDATA = "https://query.wikidata.org/sparql"
EXCHANGES = {"Q13677": "NYSE", "Q82059": "NASDAQ", "Q846626": "NYSE American"}
_SPARQL = """SELECT ?c ?cLabel ?ticker ?ex ?start ?end ?cik WHERE {
 ?c p:P414 ?st . ?st ps:P414 ?ex ; pq:P249 ?ticker .
 VALUES ?ex { wd:Q13677 wd:Q82059 wd:Q846626 }
 OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end } OPTIONAL { ?c wdt:P5531 ?cik }
 SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }"""


def wikidata_listings() -> pd.DataFrame:
    resp = http.get(WIKIDATA, params={"query": _SPARQL, "format": "json"},
                    headers={"User-Agent": "TickerAfterlife-research/0.1 (academic project)"}, timeout=180)
    rows = []
    for b in resp.json()["results"]["bindings"]:
        v = lambda k: b.get(k, {}).get("value", "")  # noqa: E731
        def qualifier_date(k: str) -> str:
            item = b.get(k, {})
            value = item.get("value", "")
            # A URI or malformed qualifier must not become 'http://www'.
            if item.get("type") != "literal" or not value[:10].count("-") == 2:
                return ""
            try:
                return date.fromisoformat(value[:10]).isoformat()
            except ValueError:
                return ""
        rows.append({"wikidata": v("c").rsplit("/", 1)[-1], "name": v("cLabel"), "ticker": v("ticker").upper(),
                     "exchange": EXCHANGES.get(v("ex").rsplit("/", 1)[-1], ""), "start": qualifier_date("start"),
                     "end": qualifier_date("end"), "cik": v("cik").lstrip("0")})
    return pd.DataFrame(rows, columns=["wikidata", "name", "ticker", "exchange", "start", "end", "cik"]).drop_duplicates()


def wikidata_events(frame: pd.DataFrame) -> pd.DataFrame:
    s = frame[frame["start"] != ""]
    e = frame[frame["end"] != ""]
    return pd.concat([
        pd.DataFrame({"date": s["start"], "event_type": "listing_coarse", "new_ticker": s["ticker"], "cik": s["cik"],
                      "new_name": s["name"], "reason": s["exchange"]}),
        pd.DataFrame({"date": e["end"], "event_type": "ticker_end_coarse", "old_ticker": e["ticker"], "cik": e["cik"],
                      "old_name": e["name"], "reason": e["exchange"]}),
    ], ignore_index=True)


# ---------------- rreichel3/US-Stock-Symbols ----------------
RR_COMMITS = "https://api.github.com/repos/rreichel3/US-Stock-Symbols/commits"
RR_RAW = "https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/{sha}/{ex}/{ex}_full_tickers.json"
RR_EXCHANGES = {"nasdaq": "NASDAQ", "nyse": "NYSE", "amex": "NYSE American"}


def rr_commits() -> list[tuple[str, str]]:
    """[(iso_date, sha)] newest first, every commit (about 15 API pages)."""
    out, page = [], 1
    while True:
        data = http.get(RR_COMMITS, params={"per_page": 100, "page": page}, headers=UA).json()
        if not data:
            break
        out += [(c["commit"]["committer"]["date"][:10], c["sha"]) for c in data]
        page += 1
    return out


def rr_snapshot(sha: str) -> pd.DataFrame:
    parts = []
    for ex, label in RR_EXCHANGES.items():
        try:
            data = http.get(RR_RAW.format(sha=sha, ex=ex), headers=UA, tries=3).json()
        except (http.FetchError, ValueError) as exc:
            raise http.FetchError(f"Incomplete RR snapshot: failed {ex}") from exc
        frame = pd.DataFrame(data)
        if frame.empty or not {"symbol", "name"} <= set(frame.columns):
            raise ValueError(f"Incomplete RR snapshot: invalid {ex} schema")
        parts.append(pd.DataFrame({"ticker": frame["symbol"].str.upper().str.strip().str.replace("^", ".P", regex=False)
                                   .str.replace("/", ".", regex=False),
                                   "cik": "", "name": frame["name"].fillna("").str.strip(), "exchange": label,
                                   "sec_type": "", "figi": ""}))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


# ---------------- Jay Ritter IPO database (Field-Ritter dataset) ----------------
RITTER = "https://site.warrington.ufl.edu/ritter/files/IPO-age.xlsx"


def ritter_ipos() -> pd.DataFrame:
    """16k US IPOs 1975+: offer date, name, ticker, CUSIP, CRSP PERMNO. Credit: Field-Ritter dataset."""
    frame = pd.read_excel(io.BytesIO(http.get(RITTER, headers=UA, timeout=120).content), dtype=str)
    frame.columns = [c.strip().lower() for c in frame.columns]
    out = pd.DataFrame({
        "date": pd.to_datetime(frame["offer date"], format="%Y%m%d", errors="coerce").dt.date.astype(str),
        "ticker": frame["ticker"].fillna("").str.upper().str.strip().str.replace(r"[^A-Z0-9.]", "", regex=True),
        "name": frame["ipo name"].fillna("").str.strip(),
        "cusip": frame["cusip"].fillna("").str.strip(),
        "permno": frame["crsp perm"].fillna("").str.strip().replace(".", ""),
    })
    return out[(out["date"] != "NaT")]


def ritter_events(frame: pd.DataFrame) -> pd.DataFrame:
    f = frame[frame["ticker"] != ""]
    return pd.DataFrame({"date": f["date"], "event_type": "listing", "new_ticker": f["ticker"],
                         "new_name": f["name"], "reason": "IPO cusip " + f["cusip"] + " permno " + f["permno"]})


# ---------------- Nasdaq FTP closing-cross eligibility lists (2004-12 .. 2006-11) ----------------
def nasdaq_cross_files() -> list[str]:
    import ftplib
    ftp = ftplib.FTP("ftp.nasdaqtrader.com", timeout=60)
    ftp.login()
    names = [n if "/" in n else f"Closingcross/{n}" for n in ftp.nlst("Closingcross") if n.lower().endswith(".txt")]
    ftp.quit()
    return names


_FTP = None


def nasdaq_cross_fetch(path: str) -> tuple[str, pd.DataFrame]:
    """(iso date, observations) for one Closingcrosseligibility<MMDDYYYY>.txt file."""
    import ftplib
    global _FTP
    if _FTP is None:
        _FTP = ftplib.FTP("ftp.nasdaqtrader.com", timeout=60)
        _FTP.login()
    buf = io.BytesIO()
    try:
        _FTP.retrbinary(f"RETR {path}", buf.write)
    except (ftplib.error_temp, EOFError, OSError):
        _FTP = None                                  # reconnect on the next call
        raise
    stamp = path[-12:-4]
    day = f"{stamp[4:]}-{stamp[:2]}-{stamp[2:4]}"
    frame = pd.read_csv(io.BytesIO(buf.getvalue()), sep="|", dtype=str, keep_default_na=False, encoding="latin-1")
    return day, pd.DataFrame({"ticker": frame["Issue_Symbol"].str.upper().str.strip(), "cik": "",
                              "name": frame["Issue_Name"].str.strip(), "exchange": "NASDAQ",
                              "sec_type": (frame["ETF_Flag"].map({"Y": "ETF"}).fillna("") if "ETF_Flag" in frame
                                           else ""), "figi": ""})


# ---------------- SEC EDGAR full-text search: who used ticker T in year Y (2001+) ----------------
EFTS = "https://efts.sec.gov/LATEST/search-index"
EXCHANGE_WORDS = ("NYSE", "NASDAQ", "AMEX")


def edgar_ticker_owner(ticker: str, year: int) -> dict | None:
    """Most frequent filer of 8-Ks containing "(EXCHANGE: TICKER)" in `year`.

    Press releases name their own ticker, so the issuer usually dominates. Returns
    {cik, name, hits, share} or None. Reliable only for tickers of 3+ characters.
    """
    from collections import Counter
    from .sec import _headers
    counts: Counter = Counter()
    names: dict[str, str] = {}
    query = " OR ".join(f'"{ex}: {ticker}"' for ex in EXCHANGE_WORDS)     # one call per (ticker, year)
    params = {"q": query, "forms": "8-K", "dateRange": "custom",
              "startdt": f"{year}-01-01", "enddt": f"{year}-12-31"}
    payload = http.get(EFTS, params=params, headers=_headers()).json()
    if "hits" not in payload:                        # error / throttle reply: report, do not guess
        raise http.FetchError(f"EFTS reply without hits for {ticker} {year}")
    hits = payload["hits"]["hits"]
    if True:
        for h in hits:
            src = h["_source"]
            cik = (src.get("ciks") or [""])[0].lstrip("0")
            if cik:
                counts[cik] += 1
                names[cik] = (src.get("display_names") or [""])[0].split("  (")[0]
    if not counts:
        return None
    cik, n = counts.most_common(1)[0]
    return {"cik": cik, "name": names[cik], "hits": n, "share": n / sum(counts.values())}


# ---------------- reference sets used only for evaluation ----------------
def quantlodge_changes() -> pd.DataFrame:
    data = http.get("https://raw.githubusercontent.com/Quant-Lodge/ticker-reference-data/main/data/ticker_changes.json",
                    headers=UA).json()
    rows = [{"new_ticker": k, "old_ticker": v["old_ticker"], "cik": (v.get("cik") or "").lstrip("0")}
            for k, v in data.items() if v and v.get("old_ticker")]
    return pd.DataFrame(rows)


def royelee_observations() -> pd.DataFrame:
    url = "https://raw.githubusercontent.com/royelee/delist-detection/main/output/observation_map.csv"
    frame = pd.read_csv(io.BytesIO(http.get(url, headers=UA).content), dtype=str)
    frame = frame[frame["status"] == "mapped"]
    return pd.DataFrame({"ticker": frame["ticker"], "date": frame["as_of"], "name": frame["name"],
                         "cik": frame["issuer_cik"].fillna("").str.replace(r"\.0$", "", regex=True)})


# ---------------- WRDS classroom page: S&P 500 members since 1925 with CRSP PERMNO ----------------
WRDS_SP500 = "https://wrds-www.wharton.upenn.edu/classroom/sp500-introduction/over-time/"


FJA_SP500 = "https://raw.githubusercontent.com/fja05680/sp500/master/sp500_ticker_start_end.csv"


def fja_sp500() -> pd.DataFrame:
    """S&P 500 membership spans by ticker since 1996 (github.com/fja05680/sp500, MIT)."""
    frame = pd.read_csv(io.StringIO(http.get(FJA_SP500, headers=UA).text), dtype=str).fillna("")
    if not {"ticker", "start_date", "end_date"} <= set(frame.columns):
        raise ValueError("fja05680 sp500 file changed format")
    return frame


def wrds_sp500() -> pd.DataFrame:
    """One row per PERMNO: all tickers and names it used, S&P 500 start / end (no per-ticker dates)."""
    html = http.get(WRDS_SP500, headers=UA, timeout=120).text
    tables = [t for t in pd.read_html(io.StringIO(html)) if "PERMNO" in t.columns]
    frame = pd.concat(tables, ignore_index=True).astype(str)
    frame = frame.rename(columns={"PERMNO": "permno", "Company": "names", "Ticker": "tickers",
                                  "SP500 Start": "sp500_start", "SP500 End": "sp500_end"})
    return frame[["permno", "names", "tickers", "sp500_start", "sp500_end"]].drop_duplicates()


# ---------------- CMU (Andy Pavlo) symbol lists, January 2008 ----------------
CMU = "http://db.cs.cmu.edu/files/data/stocks/stocks_{m}.csv"
CMU_MARKETS = {"nyse": "NYSE", "nasdaq": "NASDAQ", "amex": "AMEX", "otcbb": "OTCBB", "pinksheets": "PINK"}


def cmu_2008() -> pd.DataFrame:
    parts = []
    for m, label in CMU_MARKETS.items():
        text = http.get(CMU.format(m=m), headers=UA, timeout=120).text
        lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
        frame = pd.read_csv(io.StringIO("\n".join(lines)), header=None, names=["name", "ticker"], dtype=str,
                            keep_default_na=False, on_bad_lines="skip")
        parts.append(pd.DataFrame({"ticker": frame["ticker"].str.upper().str.strip(), "cik": "",
                                   "name": frame["name"].str.strip(), "exchange": label, "sec_type": "", "figi": ""}))
    return pd.concat(parts, ignore_index=True)
