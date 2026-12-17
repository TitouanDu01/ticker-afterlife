"""SEC EDGAR: ticker -> CIK files, issuer profiles, name history, Form 25 / 15 events.

Public domain (US government work). Every sec.gov call carries the User-Agent
from config.sec_user_agent().
"""
from __future__ import annotations

import io
import json
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

from .. import config, http

TICKERS_EXCHANGE = "https://www.sec.gov/files/company_tickers_exchange.json"
TICKERS = "https://www.sec.gov/files/company_tickers.json"
TICKER_TXT = "https://www.sec.gov/include/ticker.txt"
DAILY_INDEX = "https://www.sec.gov/Archives/edgar/daily-index/{y}/QTR{q}/form.{ymd}.idx"

# Forms that end or signal the end of an exchange listing / registration.
EVENT_FORMS = {
    "25-NSE": "delisting_exchange",      # exchange removes the security (12d2-2)
    "25": "delisting_voluntary",         # issuer withdraws the listing
    "15-12B": "deregistration",
    "15-12G": "deregistration",
    "15-15D": "deregistration",
}
# Filers worth keeping in the profile table (operating issuers, funds with tickers).
ISSUER_FORMS = {"10-K", "10-Q", "20-F", "40-F", "8-K", "6-K", "S-1", "F-1", "10-12B", "N-CSR"}


def _headers() -> dict:
    return {"User-Agent": config.sec_user_agent(), "Accept-Encoding": "gzip, deflate"}


# ---------- parsers (shared by live, Wayback and TimeMachine copies) ----------

def parse_company_tickers(payload: bytes | str) -> pd.DataFrame:
    """company_tickers.json ({"0": {cik_str, ticker, title}}) or the _exchange variant."""
    data = json.loads(payload)
    if isinstance(data, dict) and "fields" in data:                  # _exchange.json
        frame = pd.DataFrame(data["data"], columns=data["fields"])
        frame = frame.rename(columns={"name": "name"})
    else:
        frame = pd.DataFrame(list(data.values()))
        frame = frame.rename(columns={"cik_str": "cik", "title": "name"})
        frame["exchange"] = ""
    return pd.DataFrame({
        "ticker": frame["ticker"].astype(str).str.upper().str.strip(),
        "cik": frame["cik"].astype(str).str.lstrip("0"),
        "name": frame["name"].fillna("").astype(str),
        "exchange": frame.get("exchange", "").fillna("").astype(str) if "exchange" in frame else "",
        "sec_type": "",
        "figi": "",
    }).drop_duplicates(["ticker", "cik"])


def parse_ticker_txt(payload: bytes | str) -> pd.DataFrame:
    text = payload.decode("utf-8", "replace") if isinstance(payload, bytes) else payload
    rows = [line.split("\t")[:2] for line in text.splitlines() if "\t" in line]
    frame = pd.DataFrame(rows, columns=["ticker", "cik"])
    return pd.DataFrame({
        "ticker": frame["ticker"].str.upper().str.strip(),
        "cik": frame["cik"].str.strip().str.lstrip("0"),
        "name": "", "exchange": "", "sec_type": "", "figi": "",
    }).drop_duplicates(["ticker", "cik"])


# ---------- live daily files ----------

def fetch_tickers_exchange() -> pd.DataFrame:
    return parse_company_tickers(http.get(TICKERS_EXCHANGE, headers=_headers()).content)


def _daily_index_files(folder_url: str) -> set[str]:
    """File names in one quarter folder of the EDGAR daily index."""
    listing = http.get(folder_url + "/index.json", headers=_headers(), ok_status=(200,), tries=3).json()
    return {item["name"] for item in listing["directory"]["item"]}


def fetch_daily_form_index(day: date) -> pd.DataFrame:
    """Form 25 / 15 filings of one day from the EDGAR daily form index (empty on holidays)."""
    url = DAILY_INDEX.format(y=day.year, q=(day.month - 1) // 3 + 1, ymd=day.strftime("%Y%m%d"))
    try:
        text = http.get(url, headers=_headers(), ok_status=(200,), tries=3).text
    except http.NotFound:                       # holidays / weekends: no index file
        return pd.DataFrame(columns=["date", "cik", "form", "event_type", "name"])
    except http.FetchError:
        # sec.gov answers 403, not 404, for a daily index that does not exist (federal
        # holidays). The quarter's directory listing tells a holiday from a real refusal.
        if url.rsplit("/", 1)[1] in _daily_index_files(url.rsplit("/", 1)[0]):
            raise
        return pd.DataFrame(columns=["date", "cik", "form", "event_type", "name"])
    rows = []
    for line in text.splitlines():
        form = line[:12].strip()
        if form in EVENT_FORMS:
            parts = line.split()
            # layout: form, company name..., cik, date, file name
            cik, fdate = parts[-3], parts[-2]
            name = line[12:74].strip()
            rows.append({"date": pd.Timestamp(fdate).date().isoformat(), "cik": cik.lstrip("0"),
                         "form": form, "event_type": EVENT_FORMS[form], "name": name})
    return pd.DataFrame(rows, columns=["date", "cik", "form", "event_type", "name"])


# ---------- bulk submissions.zip (local backfill) ----------

def _filings_block(block: dict) -> list[tuple[str, str]]:
    return list(zip(block.get("form", []), block.get("filingDate", [])))


def parse_submissions_zip(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Returns (profiles, name_history, events) from the SEC bulk submissions.zip.

    Older filings sit in side files CIK##########-submissions-###.json in the same zip.
    """
    profiles, names, events = [], [], []
    with zipfile.ZipFile(path) as zf:
        members = zf.namelist()
        side: dict[str, list[str]] = {}
        for m in members:
            if "-submissions-" in m:
                side.setdefault(m.split("-")[0], []).append(m)
        for m in members:
            if "-submissions-" in m or not m.endswith(".json"):
                continue
            doc = json.loads(zf.read(m))
            filings = _filings_block(doc.get("filings", {}).get("recent", {}))
            for extra in side.get(m[:-5], []):
                filings += _filings_block(json.loads(zf.read(extra)))
            forms = {f for f, _ in filings}
            if not (forms & ISSUER_FORMS or forms & set(EVENT_FORMS) or doc.get("tickers")):
                continue
            cik = str(doc.get("cik", m[3:13])).lstrip("0")
            dates = sorted(d for _, d in filings if d)
            profiles.append({
                "cik": cik, "name": doc.get("name", ""),
                "tickers": "|".join(doc.get("tickers") or []),
                "exchanges": "|".join(x or "" for x in (doc.get("exchanges") or [])),
                "sic": doc.get("sic", ""), "entity_type": doc.get("entityType", ""),
                "state": doc.get("stateOfIncorporation", ""),
                "first_filing": dates[0] if dates else None,
                "last_filing": dates[-1] if dates else None,
            })
            for fn in doc.get("formerNames") or []:
                names.append({"cik": cik, "name": fn.get("name", ""),
                              "from": (fn.get("from") or "")[:10], "to": (fn.get("to") or "")[:10]})
            for form, fdate in filings:
                if form in EVENT_FORMS:
                    events.append({"date": fdate, "cik": cik, "form": form,
                                   "event_type": EVENT_FORMS[form], "name": doc.get("name", "")})
    return pd.DataFrame(profiles), pd.DataFrame(names), pd.DataFrame(events)


def bytes_to_frame(kind: str, payload: bytes) -> pd.DataFrame:
    if kind == "ticker_txt":
        return parse_ticker_txt(payload)
    return parse_company_tickers(io.BytesIO(payload).read())
