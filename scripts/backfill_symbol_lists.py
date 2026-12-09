"""Old public symbol lists, 1990-2000 -> dated (ticker, company, exchange) sightings.

Two kinds of source, both read once (they never change):

1. Symbol lists that hobbyists and small vendors circulated on shareware CD-ROMs, kept by
   the Internet Archive and served file by file by discmaster.textfiles.com:
   July 1990 (Lotus sheet), about the end of 1990 (SYMDEX, released in December 1992), June 1993 and January
   1994 (COMPANY.LST, compiled by hand from newspapers and CompuServe), 1996 (NetMCI).
2. The NYSE's own listed-company directory as archived in November 2000: symbol, company
   and the ORIGINAL LISTING DATE of each issue.

Output (same columns as sec_fiche_symbols.parquet, so the build reads both the same way):
- data/release/symbol_list_sightings.parquet: the symbol was in use for that company on
  the list's date;
- data/release/nyse_listing_dates.parquet: symbol in November 2000 and listing date.

Only facts are kept (symbol, name, exchange, date). Raw files stay in data/raw.

    python scripts/backfill_symbol_lists.py              # lists, then the NYSE directory
    python scripts/backfill_symbol_lists.py --offline    # parse what is already on disk
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, symbols  # noqa: E402

DISC = "https://discmaster.textfiles.com/file/"
ARSENAL = "241/Personal Financial Advisor (Arsenal Computer).ISO/stocks/"
LISTS = {   # list id -> (day the list describes, path on the CD index, parser name)
    "symb_all_1990": ("1990-07-29", ARSENAL + "smb_all.zip/SYMB_ALL.WK1", "lotus"),
    # SYMDEX is dated 15 December 1992 but holds 71 % of the 1990 IPO tickers and 11 % of the
    # 1991 ones: its data stops around the end of 1990, so it is dated there.
    "symdex_1990": ("1990-12-31", ARSENAL + "symdex.zip/SYMDEX.DAT", "symdex"),
    "company_lst_1993": ("1993-06-12", ARSENAL + "stocksym.zip/COMPANY.LST", "fixed"),
    "company_lst_1994": ("1994-01-01", ARSENAL + "sym0194.zip/COMPANY.LST", "fixed"),
    "netmci_1996": ("1996-05-01", "46948/1996-057/96-64/NMBPWA.zip/NETMCI.3/MSGMCI/MAIN/COMPANY.LST", "netmci"),
}
MONTH_ONLY = {"netmci_1996"}                    # the day inside the month is not known
ESTIMATED = {"symdex_1990"}                     # date inferred from the list's content
FOLDER = config.RAW / "symbol_lists"
# More lists of 1987-2001 (software data files, BBS and Usenet postings, NYSE index pages),
# already normalized to item, company, date, date_basis, ticker, exchange by the collection
# notebooks (docs/METHOD.md lists each one). Raw files stay local; only facts are kept.
EXTRA_FOLDER = config.RAW / "symbol_lists_extra"
OUT = config.OUT / "symbol_list_sightings.parquet"
COLS = ["item", "layout", "company", "form", "date", "date_basis", "ticker", "exchange", "cik", "sentence"]
TICKER = re.compile(r"^[A-Z]{1,5}(?:\.[A-Z])?$")
NAME_TAIL = re.compile(r"\s*(?:/[A-Z .]{1,9}|\s-\s?CL [A-Z])$")      # "/COM", "/ADR", " -CL B"
EXCHANGES = {
    "lotus": {"N": "NYSE", "X": "NYSE American", "O": "NASDAQ"},
    # SYMDEX's N and A codes disagree with every other list (General Electric is "A"): only
    # its O code is used; N and A rows are kept without an exchange.
    "symdex": {"N": "", "A": "", "O": "NASDAQ"},
    "fixed": {"N": "NYSE", "A": "NYSE American", "K": "NASDAQ", "O": "NASDAQ"},   # K = National Market, O = small cap
    "netmci": {"N": "NYSE", "A": "NYSE American", "O": "NASDAQ", "OB": "OTC"},
}
FUND = re.compile(r"^[A-Z]{4}X$")               # five-letter NASDAQ symbols ending in X are mutual funds

WAYBACK = "http://web.archive.org/web/{stamp}id_/http://www.nyse.com{path}"
NYSE_STAMP = "20001109202000"
NYSE_DAY = "2000-11-09"
NYSE_FOLDER = config.RAW / "nyse_2000"
NYSE_OUT = config.OUT / "nyse_listing_dates.parquet"
COMMON_TICKER = re.compile(r"^[A-Z]{1,3}[AB]?$")    # preferred, warrant and debt issues have longer symbols
NYSE_LETTERS = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + ["Other"]
INDEX_LINK = re.compile(r'<A HREF="(/listed/[a-z0-9._-]+\.html)">([^<]+?)\s*\(([A-Z.]+)\)</A>', re.I)
SLASH_DATE = re.compile(r"\b(\d\d)/(\d\d)/(\d\d)\b")
AGENT = {"User-Agent": "ticker-afterlife research script"}
WORKERS = 1                     # the Wayback Machine refuses connections above about one request per 3 s
PAUSE = 3.0
TRIES = 6


def fetch(url: str) -> bytes:
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as reply:
                return reply.read()
        except Exception:                                    # noqa: BLE001 - retried, then raised
            if attempt == TRIES - 1:
                raise
            time.sleep(45 * (attempt + 1))
    raise RuntimeError("unreachable")


def clean_name(name: str) -> str:
    return NAME_TAIL.sub("", " ".join(str(name).split())).strip(" .,")


def parse_lotus(raw: bytes) -> list[tuple[str, str, str]]:
    """(ticker, name, code) from the 1990 Lotus sheet: label cells come in threes."""
    cells = [c.decode("cp437") for c in re.findall(rb"'([\x20-\x7e]{1,40})\x00", raw)]
    rows = []
    for at in range(len(cells) - 2):
        name, ticker, code = cells[at:at + 3]
        if len(code) == 1 and code.isalpha() and TICKER.match(ticker) and len(name) >= 4 and name != ticker:
            rows.append((ticker, name, code))
    return rows


def parse_symdex(raw: bytes) -> list[tuple[str, str, str]]:
    """(ticker, name, code) from SYMDEX.DAT: [name length][ticker length][industry] ticker name code."""
    rows, at = [], raw.find(b"\x03AIRA A R CORP") - 2
    while 0 <= at and at + 4 < len(raw):
        name_len, ticker_len = raw[at], raw[at + 1]
        ticker = raw[at + 3:at + 3 + ticker_len]
        name = raw[at + 3 + ticker_len:at + 3 + ticker_len + name_len]
        code = raw[at + 3 + ticker_len + name_len:at + 4 + ticker_len + name_len]
        if 1 <= ticker_len <= 6 and 2 <= name_len <= 40 and ticker.isalnum() and name.isascii() and code.isalpha():
            rows.append((ticker.decode(), name.decode(), code.decode().upper()))
            at += 4 + ticker_len + name_len
        else:
            at += 1                                          # index blocks sit between record blocks
    return rows


def parse_fixed(raw: bytes) -> list[tuple[str, str, str]]:
    """(ticker, name, code) from COMPANY.LST: 'DEC      DIGITAL EQUIP CORP/COM   (N)'."""
    rows = []
    for line in raw.decode("cp437", "replace").splitlines():
        code = re.search(r"\((\w)\)\s*$", line)
        ticker, name = line[:9].strip().replace(" ", "."), line[9:code.start() if code else None].strip()
        if name and name != "NO RECORD":
            rows.append((ticker, name, code.group(1) if code else ""))
    return rows


def parse_netmci(raw: bytes) -> list[tuple[str, str, str]]:
    """(ticker, name, code) from the NetMCI list: 'AA.N,"ALUMINUM CO OF AMERICA"'. Preferred
    issues (AA_p.A) and mutual funds are left out."""
    rows = []
    for line in raw.decode("cp437", "replace").splitlines():
        found = re.match(r'^([A-Za-z_]+)\.([A-Z]+),"(.+)"\s*$', line)
        if found and "_" not in found.group(1) and not (found.group(2) == "O" and FUND.match(found.group(1))):
            rows.append((found.group(1).upper(), found.group(3), found.group(2)))
    return rows


PARSERS = {"lotus": parse_lotus, "symdex": parse_symdex, "fixed": parse_fixed, "netmci": parse_netmci}


def fits_market(ticker: str, exchange: str) -> bool:
    """Until 1997 NASDAQ symbols had four or five letters and exchange symbols at most
    three. A row that breaks the rule is a damaged cell ("OFF STORES INC  FOF" under F)
    or a class share written without its dot ("ACVA" for ACV.A)."""
    letters = len(ticker.split(".")[0])
    if exchange == "NASDAQ":
        return letters >= 4
    if exchange in ("NYSE", "NYSE American"):
        return letters <= 3
    return True


def list_rows(item: str, raw: bytes) -> list[dict]:
    day, _, kind = LISTS[item]
    rows = []
    for ticker, name, code in PARSERS[kind](raw):
        if code not in EXCHANGES[kind]:
            continue                                         # indexes, funds, foreign markets, no market given
        ticker, exchange = symbols.canonical(ticker), EXCHANGES[kind][code]
        if TICKER.match(ticker) and clean_name(name) and fits_market(ticker, exchange):
            rows.append({"item": item, "layout": "symbol_list", "company": clean_name(name), "form": "",
                         "date": day, "date_basis": "list_month" if item in MONTH_ONLY else "list_estimated" if item in ESTIMATED else "list_day",
                         "ticker": ticker, "exchange": exchange, "cik": "", "sentence": ""})
    return rows


def listing_day(month: str, day: str, year: str) -> str:
    """'06', '11', '51' -> '1951-06-11'. The page prints two-digit years: '00' is 2000 (the
    capture year), every other year is read as 19xx, so a listing before 1901 is misdated."""
    full = 2000 if year == "00" else 1900 + int(year)
    try:
        return pd.Timestamp(year=full, month=int(month), day=int(day)).date().isoformat()
    except ValueError:
        return ""


def company_page(html: str) -> tuple[str, str]:
    """(listing day, issue type) from one company page of the NYSE directory: the three
    values under the headers LISTING DATE / INDUSTRY / ISSUE TYPE."""
    at = html.find("ISSUE TYPE:")
    if at < 0:
        return "", ""
    values = [v.strip() for v in re.sub(r"<[^>]+>", "|", html[at + 11:at + 3000]).split("|") if v.strip()]
    found = SLASH_DATE.search(values[0]) if values else None
    if not found:
        return "", ""
    return listing_day(*found.groups()), values[2] if len(values) > 2 else ""


def cached(path: Path, url: str, offline: bool) -> bytes | None:
    if path.exists():
        return path.read_bytes()
    if offline:
        return None
    raw = fetch(url)
    time.sleep(PAUSE)
    partial = path.with_suffix(path.suffix + ".part")
    partial.write_bytes(raw)
    partial.replace(path)
    return raw


def nyse_directory(offline: bool) -> pd.DataFrame:
    NYSE_FOLDER.mkdir(parents=True, exist_ok=True)
    entries = {}
    for letter in NYSE_LETTERS:
        raw = cached(NYSE_FOLDER / f"index_{letter}.html", WAYBACK.format(stamp=NYSE_STAMP, path=f"/listed/{letter}index.html"), offline)
        for path, name, ticker in INDEX_LINK.findall((raw or b"").decode("latin-1")):
            if COMMON_TICKER.match(ticker.upper()):          # preferred and debt issues have longer symbols
                entries[path.lower()] = (ticker.upper(), " ".join(name.replace("&amp;", "&").split()))
    print(f"nyse directory: {len(entries)} issues listed", flush=True)

    def one(path: str) -> tuple[str, bytes | None]:
        try:
            return path, cached(NYSE_FOLDER / path.rsplit("/", 1)[-1], WAYBACK.format(stamp=NYSE_STAMP, path=path), offline)
        except Exception as error:                           # noqa: BLE001 - one page must not stop the run
            print(f"FAILED {path}: {error}", flush=True)
            return path, None

    rows = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for done, (path, raw) in enumerate(pool.map(one, sorted(entries)), 1):
            if done % 300 == 0:
                print(f"  {done} pages", flush=True)
            if raw is None:
                continue
            day, issue = company_page(raw.decode("latin-1"))
            ticker, name = entries[path]
            rows.append({"ticker": symbols.canonical(ticker), "company": name, "listing_date": day,
                         "issue_type": issue, "seen": NYSE_DAY})
    return pd.DataFrame(rows, columns=["ticker", "company", "listing_date", "issue_type", "seen"])


def events_to_sightings(frame: pd.DataFrame) -> pd.DataFrame:
    """Dated event lists (NYSE Fact Book listings/removals, Nasdaq daily lists) become
    sightings: a listing or the new symbol of a change on its day; a removal, deletion or
    the old symbol of a change on the day before. Plain lists pass through unchanged."""
    if "event" not in frame:
        return frame
    rows = []
    for r in frame.to_dict("records"):
        day = r.get("date", "")
        if not day:
            continue
        before = (pd.Timestamp(day) - pd.Timedelta(days=1)).date().isoformat()
        base = {"item": r.get("item", ""), "company": r.get("company", ""), "date_basis": r.get("date_basis", "") or "event_day",
                "exchange": r.get("exchange", "")}
        event = r.get("event", "")
        if event == "symbol_change":
            if r.get("new_ticker"):
                rows.append({**base, "date": day, "ticker": r["new_ticker"]})
            if r.get("old_ticker"):
                rows.append({**base, "date": before, "ticker": r["old_ticker"]})
        elif event in ("removal", "deletion", "delisting"):
            if r.get("ticker"):
                rows.append({**base, "date": before, "ticker": r["ticker"]})
        elif r.get("ticker"):
            rows.append({**base, "date": day, "ticker": r["ticker"]})
    return pd.DataFrame(rows, columns=["item", "company", "date", "date_basis", "ticker", "exchange"])


def extra_rows(folder: Path = EXTRA_FOLDER) -> list[dict]:
    rows = []
    for path in sorted(folder.glob("*.csv")) if folder.exists() else []:
        if path.stem.endswith("_inactive"):
            continue                                  # retired issues of an unknown date: not a snapshot
        frame = events_to_sightings(pd.read_csv(path, dtype=str, keep_default_na=False))
        for r in frame.itertuples(index=False):
            ticker, exchange = symbols.canonical(r.ticker.strip().upper()), r.exchange.strip()
            name = clean_name(r.company)
            if not (TICKER.match(ticker) and name and r.date and fits_market(ticker, exchange)) or FUND.match(ticker):
                continue
            rows.append({"item": r.item, "layout": "symbol_list", "company": name, "form": "", "date": r.date,
                         "date_basis": r.date_basis or "list_day", "ticker": ticker, "exchange": exchange,
                         "cik": "", "sentence": ""})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--skip-nyse", action="store_true")
    args = parser.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    rows = []
    for item, (_, path, _) in LISTS.items():
        raw = cached(FOLDER / f"{item}.bin", DISC + urllib.parse.quote(path), args.offline)
        found = list_rows(item, raw) if raw else []
        print(f"{item}: {len(found)} rows", flush=True)
        rows += found
    extra = extra_rows()
    print(f"extra lists: {len(extra)} rows from {len({r['item'] for r in extra})} lists", flush=True)
    rows += extra
    frame = pd.DataFrame(rows, columns=COLS).drop_duplicates(["item", "ticker", "company"])
    config.write_parquet_atomic(frame.sort_values(["ticker", "date"]).reset_index(drop=True), OUT)
    print(f"symbol lists: {len(frame)} sightings, {frame['ticker'].nunique()} tickers", flush=True)
    if not args.skip_nyse:
        nyse = nyse_directory(args.offline)
        config.write_parquet_atomic(nyse.sort_values("ticker").reset_index(drop=True), NYSE_OUT)
        print(f"nyse directory: {len(nyse)} pages read, {nyse['listing_date'].ne('').sum()} with a listing date", flush=True)


if __name__ == "__main__":
    main()
