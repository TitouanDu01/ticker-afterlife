"""Historical evidence layer: what free sources say about a ticker, mostly before 2001.

The identity table (build.py) needs a company id (CIK / FIGI) and exists from ~2001.
Before that, free data gives weaker facts: prices were available from A to B (Tiingo), a
company IPO'd under it (Ritter, with CRSP PERMNO), an S&P 500 member used it (WRDS,
with PERMNO), a crowd-sourced listing (Wikidata, sometimes with CIK). They are kept
side by side here, one row per (source, ticker, fact), never merged by guesswork.
"""
from __future__ import annotations

import json
import pandas as pd

from . import config, symbols

COLS = ["ticker", "source", "name", "first_date", "last_date", "permno", "cik", "cusip", "note"]
PROVENANCE_COLS = ["evidence_kind", "date_basis", "source_url", "retrieved_at", "date_quality",
                   "raw_first_date", "raw_last_date"]
SOURCE_SEMANTICS = {
    "tiingo": ("price_coverage", "first_last_available_prices", "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"),
    "ritter_ipo": ("ipo", "offer_date", "https://site.warrington.ufl.edu/ritter/ipo-data/"),
    "wrds_sp500": ("issuer_index_membership", "permno_membership_span_not_ticker_dates",
                    "https://wrds-www.wharton.upenn.edu/classroom/sp500-introduction/over-time/"),
    "fja_sp500": ("ticker_index_membership", "index_membership_span", "https://github.com/fja05680/sp500"),
    "wikidata": ("listing_claim", "statement_qualifiers_precision_unknown", "https://www.wikidata.org/"),
}


def _read(name: str) -> pd.DataFrame | None:
    path = config.OUT / name
    return pd.read_parquet(path) if path.exists() else None


def build_evidence() -> pd.DataFrame:
    parts = []
    tiingo_path = config.RAW / "tiingo_supported_tickers.parquet"
    if not tiingo_path.exists():
        tiingo_path = config.OUT / "tiingo_coverage.parquet"
    if tiingo_path.exists():
        t = pd.read_parquet(tiingo_path)
        parts.append(pd.DataFrame({"ticker": t["ticker"], "source": "tiingo", "name": "",
                                   "first_date": t["startDate"], "last_date": t["endDate"],
                                   "note": t["exchange"] + " " + t["assetType"]}))
    r = _read("ritter_ipos.parquet")
    if r is not None:
        r = r[r["ticker"] != ""]
        parts.append(pd.DataFrame({"ticker": r["ticker"], "source": "ritter_ipo", "name": r["name"],
                                   "first_date": r["date"], "last_date": "", "permno": r["permno"],
                                   "cusip": r["cusip"], "note": "IPO offer date"}))
    w = _read("ref_wrds_sp500.parquet")
    if w is not None:
        rows = []
        for rec in w.itertuples(index=False):
            for tk in str(rec.tickers).split(","):
                tk = tk.strip().upper()
                if tk and tk != "NAN":
                    rows.append({"ticker": tk, "source": "wrds_sp500", "name": rec.names,
                                 "first_date": rec.sp500_start, "last_date": rec.sp500_end,
                                 "permno": rec.permno, "note": "S&P 500 membership span of the PERMNO"})
        parts.append(pd.DataFrame(rows))
    f = _read("ref_fja_sp500.parquet")
    if f is not None:
        parts.append(pd.DataFrame({"ticker": f["ticker"], "source": "fja_sp500", "name": "",
                                   "first_date": f["start_date"], "last_date": f["end_date"],
                                   "note": "S&P 500 member under this ticker (fja05680/sp500, MIT)"}))
    k = _read("wikidata_listings.parquet")
    if k is not None:
        parts.append(pd.DataFrame({"ticker": k["ticker"], "source": "wikidata", "name": k["name"],
                                   "first_date": k["start"], "last_date": k["end"], "cik": k["cik"],
                                   "note": k["exchange"] + " " + k["wikidata"]}))
    # Supplemental inventories are intentionally evidence-only.  A name in a
    # vendor's delisted universe or an FTD file does not establish an issuer CIK,
    # an exact listing date, or an exact delisting date.
    for filename in ("additional_listings.parquet", "ftd_evidence.parquet", "alphavantage_evidence.parquet",
                     "csi_evidence.parquet", "occ_evidence.parquet", "historical_document_evidence.parquet",
                     "nyse_action_evidence.parquet"):
        extra = _read(filename)
        if extra is not None:
            parts.append(extra)
    # A quarantined mapping remains visible as a disputed document claim, never
    # as a confirmed CIK or an ownership period. Preserve original identifiers
    # in claimed_cik and archive observation endpoints in explicitly scoped fields.
    assessments = config.STATE / "source_assessments.json"
    if assessments.exists():
        policy = json.loads(assessments.read_text(encoding="utf-8"))
        for source, assessment in policy.get("sources", {}).items():
            path = config.RUNS / f"{source}.parquet"
            if assessment.get("status") != "quarantined" or not path.exists():
                continue
            raw = pd.read_parquet(path)
            parts.append(pd.DataFrame({
                "ticker": raw["ticker"], "source": "quarantined_" + source, "name": raw["name"],
                "first_date": raw["first_seen"], "last_date": raw["last_seen"],
                "cik": "", "claimed_cik": raw["cik"],
                "evidence_kind": "disputed_archived_directory_claim",
                "date_basis": "archive observation envelope, not issuer validity dates",
                "source_record_status": "quarantined_stale_mapping",
                "source_assessment_urls": json.dumps(assessment.get("source_urls", [])),
                "assessment_date": assessment.get("assessed_date", ""),
                "note": assessment.get("reason", "Source quarantined; claimed issuer is not verified"),
            }))
    if not parts:
        return pd.DataFrame(columns=COLS + PROVENANCE_COLS)
    out = pd.concat(parts, ignore_index=True)
    extra_cols = sorted(set(out.columns) - set(COLS + PROVENANCE_COLS))
    out = out.reindex(columns=COLS + PROVENANCE_COLS + extra_cols).fillna("").astype(str)
    out["ticker"] = out["ticker"].map(symbols.canonical)
    out = out[out["ticker"] != ""]
    for source, values in SOURCE_SEMANTICS.items():
        for col, value in zip(("evidence_kind", "date_basis", "source_url"), values):
            out.loc[out["source"].eq(source) & out[col].eq(""), col] = value
    out["date_quality"] = "undated"
    has_date = out["first_date"].ne("") | out["last_date"].ne("")
    out.loc[has_date, "date_quality"] = "valid"
    for col in ("first_date", "last_date"):
        # Reject malformed values before the evidence can enter date filtering.
        # Preserve the exact source text for audit rather than silently losing it.
        text = out[col]
        valid = text.str.fullmatch(r"\d{4}-\d{2}-\d{2}") & pd.to_datetime(text, format="%Y-%m-%d", errors="coerce").notna()
        bad = text.ne("") & ~valid
        out.loc[bad, "raw_" + col] = text[bad]
        out.loc[bad, col] = ""
        out.loc[bad, "date_quality"] = "invalid_date_quarantined"
    inverted = out["first_date"].ne("") & out["last_date"].ne("") & out["first_date"].gt(out["last_date"])
    for col in ("first_date", "last_date"):
        out.loc[inverted, "raw_" + col] = out.loc[inverted, col]
        out.loc[inverted, col] = ""
    out.loc[inverted, "date_quality"] = "inverted_dates_quarantined"
    return out.drop_duplicates().sort_values(["ticker", "first_date", "source"]).reset_index(drop=True)
