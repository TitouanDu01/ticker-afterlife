"""Public API: resolve a ticker at a date, list its users, audit a dataset."""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path

import pandas as pd

from . import config, symbols

PUBLISHED = "stock_periods.csv.gz"
PUBLISHED_URL = "https://titouandu01.github.io/ticker-afterlife/files/" + PUBLISHED


def load(path: str | None = None) -> pd.DataFrame:
    """The table every function below reads.

    In order: `path` if given, the full identity table built locally
    (data/release/identity.parquet), the table published with the site (site/files/ in a
    clone), and the same file downloaded from the site. The published table covers NYSE and
    NASDAQ stocks and ADRs only, so a fund or an OTC ticker is "unknown" there.
    """
    file = Path(path) if path else config.OUT / "identity.parquet"
    if path is None and not file.exists():
        file = config.ROOT / "site" / "files" / PUBLISHED
        if not file.exists():
            return _download_published().copy()
    stat = file.stat()
    # Include modification time and size so a daily rebuild in the same process
    # cannot leave the public API pointing at yesterday's cached table.
    return _load_cached(str(file.resolve()), stat.st_mtime_ns, stat.st_size).copy()


@lru_cache(maxsize=4)
def _load_cached(path: str, modified_ns: int, size: int) -> pd.DataFrame:
    return _prep(pd.read_parquet(path) if path.endswith(".parquet") else _read_csv(path))


@lru_cache(maxsize=1)
def _download_published() -> pd.DataFrame:
    try:
        return _prep(_read_csv(PUBLISHED_URL))
    except OSError as error:
        raise FileNotFoundError(f"no local identity table, and {PUBLISHED_URL} could not be read: {error}") from error


def _read_csv(source: str) -> pd.DataFrame:
    """Only an empty cell is missing: NA is a real ticker."""
    return pd.read_csv(source, dtype={"ticker": str, "cik": str, "issuer_id": str},
                       keep_default_na=False, na_values=[""])


def _prep(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the open-ended helper columns to any identity frame (parquet, CSV, custom)."""
    frame = frame.copy()
    frame["ticker"] = frame["ticker"].fillna("").map(symbols.canonical)
    for col in ("valid_from", "valid_to", "valid_to_max", "valid_from_min"):
        if col not in frame:
            if col == "valid_from_min":
                frame[col] = frame["valid_from"]
            elif col == "valid_to_max":
                frame[col] = frame["valid_to"]
            else:
                raise ValueError(f"identity table is missing {col}")
        frame[col] = pd.to_datetime(frame[col], errors="raise").dt.strftime("%Y-%m-%d")
    for col in ("valid_to", "valid_to_max", "valid_from_min"):
        frame[col] = frame[col].where(frame[col].notna() & frame[col].astype(str).ne(""), None)
    frame["cik"] = (frame["cik"].fillna("").astype(str).str.strip()
                    .str.replace(r"\.0$", "", regex=True).str.lstrip("0"))
    frame["valid_from_min"] = frame["valid_from_min"].fillna(frame["valid_from"])
    frame["_to"] = frame["valid_to"].fillna("9999-12-31")
    frame["_to_max"] = frame["valid_to_max"].fillna(frame["valid_to"]).fillna("9999-12-31")
    return frame


def _iso(day) -> str:
    stamp = pd.Timestamp(day)
    if pd.isna(stamp):
        raise ValueError("a non-missing date is required")
    return stamp.date().isoformat()


def history(ticker: str, identity: pd.DataFrame | None = None) -> pd.DataFrame:
    """Every issuer that used `ticker`, oldest first."""
    ident = load() if identity is None else _prep(identity)
    out = ident[ident["ticker"] == symbols.canonical(ticker)].sort_values("valid_from")
    return out.drop(columns=["_to", "_to_max"], errors="ignore").reset_index(drop=True)


def issuer(cik: str | int, identity: pd.DataFrame | None = None) -> pd.DataFrame:
    """Every ticker an issuer (CIK) used, oldest first: its ticker lineage."""
    ident = load() if identity is None else _prep(identity)
    key = str(cik).strip().removesuffix(".0").lstrip("0")
    if not key or not key.isdigit():
        raise ValueError("CIK must be a positive integer")
    out = ident[ident["cik"] == key].sort_values("valid_from")
    return out.drop(columns=["_to", "_to_max"], errors="ignore").reset_index(drop=True)


def resolve(ticker: str, day, identity: pd.DataFrame | None = None) -> dict:
    """Who used `ticker` on `day`.

    status: "ok" (one reconstructed candidate), "uncertain" (date in
    the window between two users or overlapping claims; candidates listed),
    "unknown" (never seen then). These are reconstructed effective dates, not
    evidence that the information was available to an investor on that date.
    An "ok" result can carry heuristic quality flags and reduced confidence.
    A candidate with zero or missing confidence is returned as uncertain, and so is a
    period known only from an undated last ticker (the company is likely right, the
    dates are a guess).
    Quality/boundary/source metadata is included when present in the identity table.
    """
    ident = load() if identity is None else _prep(identity)
    d = _iso(day)
    rows = ident[ident["ticker"] == symbols.canonical(ticker)]
    exact = rows[(rows["valid_from"] <= d) & (rows["_to"] >= d)]
    optional = [c for c in ("identity_quality_flags", "boundary_basis", "n_source_families", "cik_source",
                           "start_date_basis", "start_reference_date", "start_source_url",
                           "verified_transition_date", "verified_transition_url", "verified_transition_basis",
                           "verified_symbol_gaps")
                if c in ident]
    undated = (len(exact) == 1 and "identity_quality_flags" in exact
               and "undated_last_ticker" in str(exact.iloc[0]["identity_quality_flags"]))
    if (len(exact) == 1 and not undated and pd.notna(exact.iloc[0]["confidence"])
            and float(exact.iloc[0]["confidence"]) > 0):
        r = exact.iloc[0]
        result = {"status": "ok", "ticker": symbols.canonical(ticker), "date": d, "cik": r["cik"],
                "issuer_id": r["issuer_id"], "issuer_name": r["issuer_name"],
                "confidence": float(r["confidence"]), "valid_from": r["valid_from"],
                "valid_to": None if pd.isna(r["valid_to"]) else r["valid_to"]}
        metadata = r[optional].astype(object)
        result.update(metadata.where(metadata.notna(), None).to_dict())
        return result
    window = rows[(rows["valid_from_min"] <= d) & (rows["_to_max"] >= d)]
    cands = pd.concat([exact, window]).drop_duplicates(["issuer_id", "valid_from"])
    if len(cands):
        return {"status": "uncertain", "ticker": symbols.canonical(ticker), "date": d,
                "reason": "undated_last_ticker" if undated else
                "zero_or_missing_confidence" if len(exact) == 1 else "overlapping_or_boundary_window",
                "candidates": _nullable_records(cands[["cik", "issuer_id", "issuer_name", "valid_from", "valid_to",
                                     "valid_from_min", "valid_to_max", "confidence"] + optional])}
    return {"status": "unknown", "ticker": symbols.canonical(ticker), "date": d}


def _nullable_records(frame: pd.DataFrame) -> list[dict]:
    """Keep pandas missing sentinels out of public JSON-shaped API results."""
    values = frame.astype(object)
    return values.where(values.notna(), None).to_dict("records")


def audit(df: pd.DataFrame, ticker_col: str = "ticker", date_col: str = "date",
          cik_col: str | None = None, identity: pd.DataFrame | None = None) -> pd.DataFrame:
    """Attach the issuer of each (ticker, date) row and flag identity risks.

    Added columns:
      ta_cik, ta_issuer, ta_status   -> resolution at the row's own date
      ta_issuers_in_series           -> distinct issuers behind this ticker across the
                                        rows of df (>1 means the series mixes companies)
      ta_flag                        -> ok | mixed_issuers | uncertain_boundary | unknown |
                                        cik_mismatch (when cik_col is given)
      ta_quality_flags, ta_confidence -> included when the identity table supplies
                                        those fields; status "ok" is not a quality guarantee
    """
    ident = load() if identity is None else _prep(identity)
    work = df[[ticker_col, date_col]].copy()
    work["_t"] = work[ticker_col].fillna("").astype(str).map(symbols.canonical)
    work["_d"] = pd.to_datetime(work[date_col], errors="raise").dt.strftime("%Y-%m-%d")
    if work["_d"].isna().any():
        raise ValueError("audit dates must not be missing")
    keys = work[["_t", "_d"]].drop_duplicates()
    quality_cols = [c for c in ("identity_quality_flags", "confidence") if c in ident]
    cand = keys.merge(ident[["ticker", "cik", "issuer_id", "issuer_name", "valid_from", "_to",
                             "valid_from_min", "_to_max"] + quality_cols], left_on="_t", right_on="ticker", how="left")
    inside = (cand["valid_from"] <= cand["_d"]) & (cand["_to"] >= cand["_d"])
    near = (cand["valid_from_min"] <= cand["_d"]) & (cand["_to_max"] >= cand["_d"])
    exact = cand[inside].drop_duplicates(["_t", "_d"], keep=False)
    if "confidence" in exact:
        exact = exact[pd.to_numeric(exact["confidence"], errors="coerce").gt(0)]
    if "identity_quality_flags" in exact:
        # Match resolve(): an undated last-ticker claim identifies a plausible
        # issuer but cannot establish who used the symbol on a particular day.
        # Do not turn this uncertainty into a safe join merely because the
        # heuristic confidence is positive.
        exact = exact[~exact["identity_quality_flags"].fillna("").str.contains(
            "undated_last_ticker", regex=False)]
    # An overlap of multiple exact periods is uncertain too. Previously those
    # rows were dropped from exact and incorrectly reported as unknown.
    unc = cand[near | inside][["_t", "_d"]].drop_duplicates()
    res = keys.merge(exact[["_t", "_d", "cik", "issuer_id", "issuer_name"] + quality_cols], on=["_t", "_d"], how="left")
    res = res.merge(unc.assign(_unc=True), on=["_t", "_d"], how="left")
    res["ta_status"] = "unknown"
    res.loc[res["_unc"].eq(True), "ta_status"] = "uncertain"
    res.loc[res["issuer_id"].notna(), "ta_status"] = "ok"
    out = work.merge(res, on=["_t", "_d"], how="left")
    n_iss = out.groupby("_t")["issuer_id"].transform("nunique")
    flag = pd.Series("ok", index=out.index)
    flag[out["ta_status"].eq("unknown")] = "unknown"
    flag[out["ta_status"].eq("uncertain")] = "uncertain_boundary"
    flag[(n_iss > 1) & out["ta_status"].eq("ok")] = "mixed_issuers"
    result = df.copy()
    result["ta_cik"] = out["cik"].to_numpy()
    result["ta_issuer"] = out["issuer_name"].to_numpy()
    result["ta_status"] = out["ta_status"].to_numpy()
    result["ta_issuers_in_series"] = n_iss.to_numpy()
    for col, added in (("identity_quality_flags", "ta_quality_flags"), ("confidence", "ta_confidence")):
        if col in quality_cols:
            result[added] = out[col].to_numpy()
    if cik_col:
        raw = df[cik_col]
        given = (raw.where(raw.notna(), "").astype(str).str.strip()
                    .str.replace(r"\.0$", "", regex=True).str.lstrip("0")
                    .replace({"nan": "", "None": "", "<NA>": ""})).to_numpy()
        known = out["cik"].notna() & out["cik"].ne("")
        mismatch = known.to_numpy() & (given != "") & (out["cik"].to_numpy() != given)
        flag[mismatch] = "cik_mismatch"
    result["ta_flag"] = flag.to_numpy()
    return result


def audit_report(audited: pd.DataFrame, ticker_col: str = "ticker") -> pd.DataFrame:
    """One line per ticker with problems, worst first."""
    bad = audited[audited["ta_flag"] != "ok"]
    if bad.empty:
        return pd.DataFrame(columns=[ticker_col, "rows", "flags", "issuers"])
    return (bad.groupby(ticker_col)
               .agg(rows=("ta_flag", "size"), flags=("ta_flag", lambda s: ",".join(sorted(set(s)))),
                    issuers=("ta_issuers_in_series", "max"))
               .sort_values(["issuers", "rows"], ascending=False).reset_index())


def evidence(ticker: str) -> pd.DataFrame:
    """Older facts about a ticker from sources without a company id (Tiingo, Ritter IPOs with
    CRSP PERMNO, WRDS S&P 500 history, Wikidata). Mostly useful before 2001."""
    path = config.OUT / "historical_evidence.parquet"
    if not path.exists():
        return pd.DataFrame()
    frame = pd.read_parquet(path)
    return frame[frame["ticker"] == symbols.canonical(ticker)].reset_index(drop=True)


def index_members(index: str, day, source: str | None = None) -> pd.DataFrame:
    """Members of an index on a day: "sp500" (1925-), "djia" (1884-), "ndx" (2007-),
    "sp400" (2012-), "sp600" (2019-). One row per security with issuer_id where the ticker
    resolves. `source` forces one of the sources kept in index_membership.parquet."""
    from . import indexes
    path = config.OUT / "index_membership.parquet"
    if not path.exists():
        return pd.DataFrame()
    return indexes.members(pd.read_parquet(path), index, day, source)


def today() -> str:
    return date.today().isoformat()
