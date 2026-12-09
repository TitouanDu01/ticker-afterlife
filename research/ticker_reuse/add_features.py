"""More variables for each released ticker, all known on the release day (no look-ahead).

Reads releases.parquet (make_dataset.py) and writes releases_plus.parquet.

Groups of variables
- size    : last holder's last XBRL facts filed on or before the release day (2009+ filers):
            public float (USD, = market value held by non-affiliates), shares outstanding,
            float per share (a lower bound of the share price), assets, revenue, net income,
            equity, cash, days since the last XBRL filing (a company that stopped filing long
            before is a dead shell).
- profile : SIC industry division, Delaware / foreign incorporation, years since first filing.
- fame    : was the ticker in the S&P 500, S&P 400/600, Nasdaq-100 or Dow Jones with this holder.
- climate : new listed periods and releases in the 90 days before, IPOs (Ritter) in the year before.
- symbol  : ticker = initials of the holder's name, repeated letter, letter rarity, number of
            listed tickers alive on the release day with the same first two letters, years since
            the ticker was first seen, total years it was held.

XBRL comes from the SEC bulk file companyfacts.zip (local copy; path in COMPANYFACTS).

    python research/ticker_reuse/add_features.py
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RELEASE = ROOT / "data" / "release"
COMPANYFACTS = Path(r"C:/Users/barou/market_data/edgar/bulk/companyfacts.zip")
LISTED = {"NYSE", "NASDAQ", "NYSE American", "NYSE Arca", "Cboe"}
WINDOW_DAYS = 90

CONCEPTS = {  # output name -> (taxonomy, [concepts in order of preference], unit)
    "public_float": ("dei", ["EntityPublicFloat"], "USD"),
    "shares_out": ("dei", ["EntityCommonStockSharesOutstanding"], "shares"),
    "assets": ("us-gaap", ["Assets"], "USD"),
    "revenue": ("us-gaap", ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                            "SalesRevenueNet", "RevenuesNetOfInterestExpense"], "USD"),
    "net_income": ("us-gaap", ["NetIncomeLoss", "ProfitLoss"], "USD"),
    "equity": ("us-gaap", ["StockholdersEquity",
                           "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"], "USD"),
    "cash": ("us-gaap", ["CashAndCashEquivalentsAtCarryingValue", "Cash"], "USD"),
}
# English letter frequencies (%), for a "rare letters" score
LETTER_FREQ = dict(zip("ETAOINSHRDLCUMWFGYPBVKJXQZ",
                       [12.7, 9.1, 8.2, 7.5, 7.0, 6.7, 6.3, 6.1, 6.0, 4.3, 4.0, 2.8, 2.8, 2.4, 2.4,
                        2.2, 2.0, 2.0, 1.9, 1.5, 1.0, 0.8, 0.15, 0.15, 0.10, 0.07]))
GENERIC = {"THE", "INC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "PLC", "LP", "LLC", "SA", "NV",
           "AG", "HOLDINGS", "HOLDING", "GROUP", "COMMON", "STOCK", "SHARES", "CLASS", "ORDINARY",
           "DEPOSITARY", "AMERICAN", "ADS", "ADR", "OF", "AND", "&"}
SIC_DIVISION = [(100, 999, "agri"), (1000, 1499, "mining"), (1500, 1799, "construction"),
                (2000, 3999, "manufacturing"), (4000, 4999, "transport_utilities"),
                (5000, 5199, "wholesale"), (5200, 5999, "retail"), (6000, 6799, "finance"),
                (7000, 8999, "services"), (9100, 9999, "public")]


# ----------------------------------------------------------------- size (XBRL)
def _facts_for(raw: dict) -> dict[str, list[tuple[str, str, float]]]:
    """name -> [(filed, end, value)] for the concepts above, all units merged."""
    out = {}
    facts = raw.get("facts", {})
    for name, (tax, concepts, unit) in CONCEPTS.items():
        rows = []
        for concept in concepts:
            node = facts.get(tax, {}).get(concept, {}).get("units", {}).get(unit, [])
            rows += [(f.get("filed", ""), f.get("end", ""), float(f["val"])) for f in node
                     if f.get("val") is not None and f.get("filed")]
            if rows:
                break
        out[name] = sorted(rows)
    return out


def load_xbrl(ciks: set[str]) -> dict[str, dict]:
    if not COMPANYFACTS.exists():
        print("companyfacts.zip missing: size variables left empty")
        return {}
    out = {}
    with zipfile.ZipFile(COMPANYFACTS) as z:
        names = set(z.namelist())
        for cik in ciks:
            member = f"CIK{int(cik):010d}.json"
            if member in names:
                out[cik] = _facts_for(json.loads(z.read(member)))
    return out


def size_features(r: pd.DataFrame) -> pd.DataFrame:
    ciks = {c for c in r["holder_cik"] if c.isdigit()}
    xbrl = load_xbrl(ciks)
    rows = []
    for cik, day in zip(r["holder_cik"], r["release_day"]):
        facts = xbrl.get(cik, {})
        row, last_filed = {}, ""
        for name in CONCEPTS:
            known = [f for f in facts.get(name, []) if f[0] <= day and f[1] <= day]
            row[name] = known[-1][2] if known else np.nan
            if known:
                last_filed = max(last_filed, known[-1][0])
        row["has_xbrl"] = bool(last_filed)
        row["days_since_last_xbrl"] = ((pd.Timestamp(day) - pd.Timestamp(last_filed)).days
                                       if last_filed else np.nan)
        rows.append(row)
    out = pd.DataFrame(rows, index=r.index)
    out["float_per_share"] = out["public_float"] / out["shares_out"].where(out["shares_out"] > 0)
    for col in ("public_float", "shares_out", "assets", "revenue", "cash"):
        out[f"log_{col}"] = np.log10(out[col].clip(lower=0) + 1)
    out["log_float_per_share"] = np.log10(out["float_per_share"].clip(lower=0) + 0.01)
    out["profitable"] = np.where(out["net_income"].isna(), np.nan, (out["net_income"] > 0).astype(float))
    out["negative_equity"] = np.where(out["equity"].isna(), np.nan, (out["equity"] < 0).astype(float))
    out["penny_proxy"] = np.where(out["float_per_share"].isna(), np.nan,
                                  (out["float_per_share"] < 1).astype(float))
    return out


# ----------------------------------------------------------------- profile
def sic_division(sic) -> str:
    try:
        code = int(sic)
    except (TypeError, ValueError):
        return "unknown"
    return next((name for lo, hi, name in SIC_DIVISION if lo <= code <= hi), "unknown")


def profile_features(r: pd.DataFrame) -> pd.DataFrame:
    issuers = pd.read_parquet(RELEASE / "sec_issuers.parquet", columns=["cik", "sic", "state", "first_filing"])
    issuers["cik"] = issuers["cik"].astype(str)
    m = r[["holder_cik", "release_day"]].merge(issuers.drop_duplicates("cik"), how="left",
                                               left_on="holder_cik", right_on="cik")
    m.index = r.index
    out = pd.DataFrame(index=r.index)
    out["sic_division"] = m["sic"].map(sic_division)
    state = m["state"].fillna("").str.upper()
    out["state_de"] = (state == "DE").astype(float)
    us_states = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH "
                    "NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR".split())
    out["foreign_incorp"] = np.where(state == "", np.nan, (~state.isin(us_states)).astype(float))
    first = pd.to_datetime(m["first_filing"], errors="coerce")
    # first EDGAR filing is a fact of the past only when it is before the release
    age = (pd.to_datetime(r["release_day"]) - first).dt.days / 365.25
    out["edgar_age_years"] = age.where(age >= 0)
    return out


# ----------------------------------------------------------------- fame
def fame_features(r: pd.DataFrame) -> pd.DataFrame:
    idx = pd.read_parquet(RELEASE / "index_membership.parquet")
    idx["issuer_id"] = idx["issuer_id"].astype(str)
    idx = idx[idx["start_date"].fillna("") != ""]
    groups = {"sp500": {"sp500"}, "sp_mid_small": {"sp400", "sp600"}, "ndx": {"ndx"}, "djia": {"djia"}}
    out = pd.DataFrame(0.0, index=r.index, columns=[f"was_{g}" for g in groups] + ["index_years"])
    by_ticker = {t: g for t, g in idx.groupby("ticker")}
    for i, (t, cik, day) in enumerate(zip(r["ticker"], r["holder_cik"], r["release_day"])):
        g = by_ticker.get(t)
        if g is None:
            continue
        g = g[(g["start_date"] <= day)]
        if cik:
            g = g[(g["issuer_id"] == cik) | (g["cik"].astype(str) == cik)]
        if g.empty:
            continue
        for name, members in groups.items():
            out.iat[i, list(out.columns).index(f"was_{name}")] = float(g["index"].isin(members).any())
        ends = pd.to_datetime(g["end_date"].replace("", None).fillna(day).clip(upper=day))
        out.iat[i, out.columns.get_loc("index_years")] = float(
            ((ends - pd.to_datetime(g["start_date"])).dt.days.clip(lower=0) / 365.25).max())
    out["famous"] = (out[[f"was_{g}" for g in groups]].sum(axis=1) > 0).astype(float)
    return out


# ----------------------------------------------------------------- market climate
def climate_features(r: pd.DataFrame, identity: pd.DataFrame) -> pd.DataFrame:
    listed = identity[identity["exchange_group"].isin(LISTED)]
    starts = np.sort(pd.to_datetime(listed["valid_from"], errors="coerce").dropna().to_numpy())
    rel_days = np.sort(pd.to_datetime(r["release_day"]).to_numpy())
    ipos = pd.read_parquet(RELEASE / "ritter_ipos.parquet", columns=["date"])
    ipo_days = np.sort(pd.to_datetime(ipos["date"], errors="coerce").dropna().to_numpy())
    day = pd.to_datetime(r["release_day"]).to_numpy()
    win = np.timedelta64(WINDOW_DAYS, "D")

    def count(sorted_days, lo, hi):
        return np.searchsorted(sorted_days, hi, "right") - np.searchsorted(sorted_days, lo, "left")

    out = pd.DataFrame(index=r.index)
    out["new_listings_90d"] = count(starts, day - win, day)
    out["releases_90d"] = count(rel_days, day - win, day) - 1
    out["ipos_365d"] = count(ipo_days, day - np.timedelta64(365, "D"), day)
    return out


# ----------------------------------------------------------------- symbol
def initials(name: str) -> tuple[str, str]:
    words = [w for w in re.sub(r"[^A-Z0-9 ]", " ", (name or "").upper()).split() if w not in GENERIC]
    return "".join(w[0] for w in words if w[0].isalpha()), (words[0] if words else "")


def symbol_features(r: pd.DataFrame, identity: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=r.index)
    match = []
    for t, name in zip(r["ticker"], r["holder_name"]):
        ini, first = initials(name)
        match.append(float(ini.startswith(t) or first.startswith(t) or (len(t) >= 3 and t in first)))
    out["ticker_matches_name"] = match
    out["repeated_letter"] = [float(len(set(t)) < len(t)) for t in r["ticker"]]
    out["letter_rarity"] = [float(np.mean([-np.log(LETTER_FREQ.get(c, 0.05) / 100) for c in t])) for t in r["ticker"]]
    listed = identity[identity["exchange_group"].isin(LISTED) & identity["ticker"].str.match(r"^[A-Z]{1,5}$")]
    listed = listed.assign(vf=listed["valid_from"], vt=listed["valid_to"].fillna("").replace("", "9999-12-31"))
    first_seen = identity.groupby("ticker")["valid_from"].min()
    held = identity.assign(vt=identity["valid_to"].fillna("").replace("", "2026-11-14"))
    by_prefix = {p: g[["vf", "vt"]].to_numpy() for p, g in listed.groupby(listed["ticker"].str[:2])}
    by_ticker = {t: g[["valid_from", "vt"]].to_numpy() for t, g in held.groupby("ticker")}
    neigh, age, years = [], [], []
    for t, day in zip(r["ticker"], r["release_day"]):
        spans = by_prefix.get(t[:2])
        neigh.append(float(((spans[:, 0] <= day) & (spans[:, 1] >= day)).sum()) if spans is not None else 0.0)
        fs = first_seen.get(t)
        age.append((pd.Timestamp(day) - pd.Timestamp(fs)).days / 365.25 if isinstance(fs, str) and fs else np.nan)
        s = by_ticker.get(t)
        tot = 0.0
        if s is not None:
            for a, b in s:
                if a and a <= day:
                    tot += (pd.Timestamp(min(b, day)) - pd.Timestamp(a)).days / 365.25
        years.append(tot)
    out["same_prefix_active"] = neigh
    out["ticker_age_years"] = age
    out["ticker_years_held"] = years
    return out


def main() -> None:
    r = pd.read_parquet(HERE / "releases.parquet")
    identity = pd.read_parquet(RELEASE / "identity.parquet",
                               columns=["ticker", "valid_from", "valid_to", "exchange_group"])
    identity["valid_to"] = identity["valid_to"].fillna("")
    parts = [r, size_features(r), profile_features(r), fame_features(r),
             climate_features(r, identity), symbol_features(r, identity)]
    out = pd.concat(parts, axis=1)
    out.to_parquet(HERE / "releases_plus.parquet", index=False)
    out.to_csv(HERE / "releases_plus.csv", index=False)
    cov = out[["has_xbrl", "public_float", "float_per_share", "assets", "famous"]].notna().mean()
    print(f"{len(out)} releases, {out.shape[1]} columns")
    print("XBRL found:", round(out["has_xbrl"].mean(), 3), "| public float known:", round(out["public_float"].notna().mean(), 3),
          "| famous:", round(out["famous"].mean(), 3))
    print(out.groupby("release_year")["public_float"].apply(lambda s: round(s.notna().mean(), 2)).to_string())


if __name__ == "__main__":
    main()
