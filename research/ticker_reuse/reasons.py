"""Why a ticker gets its score, in plain words.

XGBoost splits each score into one contribution per variable (SHAP values, in log-odds). They
are added up by group, and exp(sum) says how many times the group multiplies the odds of the
average ticker: 1.6 for "Last held by a SPAC" means 1.6 times the average odds.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import xgboost as xgb

NUMBER = {1: "One letter", 2: "Two letters", 3: "Three letters", 4: "Four letters", 5: "Five letters"}
GROUPS = {
    "length": ["len1_2", "len3", "len5", "log_free_same_length"],
    "word": ["is_word", "zipf", "vowel_share", "no_vowel", "repeated_letter", "letter_rarity", "log_same_prefix_active"],
    "free": ["years_free", "year"],
    "holder": ["holder_fund", "holder_spac", "holder_other", "holder_nyse", "ticker_matches_name", "state_de",
               "foreign_incorp", "foreign_missing", "sic_finance", "sic_manufacturing", "sic_services", "sic_mining",
               "sic_retail", "sic_transport_utilities", "sic_wholesale", "sic_unknown"],
    "held": ["log_holder_years", "log_edgar_age", "edgar_age_missing"],
    "past": ["prior_holders", "mean_prior_gap", "mean_prior_gap_missing", "log_ticker_years_held", "log_ticker_age"],
    "size": ["has_xbrl", "log_public_float", "log_shares_out", "log_float_per_share", "log_assets", "log_revenue",
             "log_cash", "profitable", "negative_equity", "penny_proxy", "famous", "was_sp500", "was_ndx", "was_djia",
             "index_years"],
    "trading": ["finra_missing", "otc_after_release", "log_otc_days_30"],
    "names": ["u_prefix_n", "u_letters_n", "u_log_max_val", "u_new_1y", "u_any", "pf_n", "pf_big", "pf_log_max_sold", "pf_new_1y"],
    "taste": ["taste_fund", "taste_company", "taste_change", "near_fund_1y", "near_company_1y", "start2_share_1y", "start3_1y", "longer_1y",
              "shorter_1y", "theme_starts", "theme_bones", "theme_change"],
    "english": ["starts_words", "starts_best", "bones_words", "sound"],
    "counter": ["otc_now", "log_days_since_otc", "otc_unknown"],
    "newcomers": ["reg_starts_1y", "reg_letters_1y", "reg_starts_90d", "match_next", "match_90d", "match_1y", "match_best", "match_n", "match_age"],
    "new_funds": ["fund_next", "fund_90d", "fund_1y", "fund_best", "fund_n", "fund_age"],
}
FAMILY = {"length": "Letters of the ticker", "word": "Letters of the ticker", "free": "Time since it was freed",
          "holder": "Who held it last", "held": "Who held it last", "past": "Its earlier holders",
          "size": "Size of the last holder", "trading": "Trading after it was freed",
          "names": "Private companies whose name fits", "taste": "What newcomers chose lately", "english": "Letters of the ticker",
          "counter": "Trading after it was freed", "newcomers": "Companies about to list whose name gives it",
          "new_funds": "Funds in preparation whose name gives it"}
KIND = {"fund": "Last held by a fund", "spac": "Last held by a SPAC", "other_security": "Last held by a preferred share or a warrant",
        "operating_company": "Last held by a company"}


def contributions(model: list[xgb.Booster], x: pd.DataFrame) -> pd.DataFrame:
    """One column per group: sum of the SHAP values of its variables, mean of the boosters."""
    values = np.mean([b.predict(xgb.DMatrix(x), pred_contribs=True)[:, :-1] for b in model], axis=0)
    shap = pd.DataFrame(values, columns=x.columns)
    known = {c for cols in GROUPS.values() for c in cols}
    missing = [c for c in x.columns if c not in known]
    if missing:
        raise ValueError(f"variables without a group: {missing}")
    return pd.DataFrame({g: shap[[c for c in cols if c in shap]].sum(axis=1) for g, cols in GROUPS.items()})


def families(contrib: pd.DataFrame) -> list[dict]:
    """Share of each family in the scores: mean absolute contribution."""
    by = contrib.T.groupby(FAMILY).sum().T.abs().mean()
    by = by[by > 0].sort_values(ascending=False)
    return [{"label": k, "share": round(float(v / by.sum()), 3)} for k, v in by.items()]


def _span(years: float) -> str:
    if years < 1:
        return "less than a year"
    whole = int(years)
    return "1 year" if whole == 1 else f"{whole} years"


def label(group: str, row) -> str:
    if group == "length":
        return NUMBER.get(len(row.ticker), "Its length")
    if group == "word":
        return "Often seen in English texts" if row.is_word else "Rarely seen in English texts"
    if group == "free":
        return f"Free for {_span(row.years_free)}"
    if group == "holder":
        return KIND[row.holder_kind]
    if group == "held":
        return f"Held for {_span(float(np.expm1(row.log_holder_years)))} by its last holder"
    if group == "past":
        n = int(row.prior_holders)
        return "Only one holder so far" if n == 0 else f"{n}{' or more' if n > 2 else ''} other holder{'s' if n > 1 else ''} before the last one"
    if group == "size":
        return "Size of the last holder" if row.has_xbrl else "Size of the last holder not known"
    if group == "trading":
        return "Still traded over the counter after leaving" if row.otc_after_release else "Stopped trading when it was freed"
    if group == "taste":
        return "Looks like the tickers chosen lately" if row.taste_company + row.taste_fund > 0 else "Unlike the tickers chosen lately"
    if group == "english":
        return "Starts a common English word" if row.starts_words > 0 else "Starts no common English word"
    if group == "counter":
        return "Trades over the counter today" if row.otc_now else "Doesn't trade over the counter today"
    if group == "newcomers":
        return "A company about to list has a name that gives it" if row.match_n > 0 else "No company about to list has a name that gives it"
    if group == "new_funds":
        return "A fund in preparation has a name that gives it" if row.fund_n > 0 else "No fund in preparation has a name that gives it"
    return "Private companies whose name fits"


def explain(contrib: pd.DataFrame, rows: pd.DataFrame, n: int = 4) -> list[list[dict]]:
    """The n strongest groups of each row, strongest first."""
    out = []
    for values, row in zip(contrib.to_numpy(), rows.itertuples(index=False)):
        order = np.argsort(-np.abs(values))[:n]
        out.append([{"label": label(contrib.columns[i], row), "times": round(float(np.exp(values[i])), 2)} for i in order])
    return out
