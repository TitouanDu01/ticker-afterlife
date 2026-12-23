"""Evaluate the database and the name-matching model; writes docs/RESULTS.md.

1. Known cases (tests/known_cases.csv): famous ticker/date pairs with a known company.
2. Name matcher: rule vs logistic vs boosting, disjoint endpoint CIKs, labels from
   SEC-confirmed (ticker, CIK, date) pairs (vendor CIKs alone are not trusted).
3. Vendor CIK check: share of Massive (ticker, CIK) records whose name matches no
   SEC name of that CIK, by decade of last observation.
4. Ticker reuse statistics.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

import ticker_afterlife as ta  # noqa: E402
from ticker_afterlife import build, config, ml, symbols  # noqa: E402
from ticker_afterlife.runs import load_runs  # noqa: E402
from ticker_afterlife.sources import massive  # noqa: E402


def gold() -> pd.DataFrame:
    cases = pd.read_csv(config.ROOT / "tests" / "known_cases.csv")
    out = []
    for r in cases.itertuples(index=False):
        res = ta.resolve(r.ticker, r.date)
        if res["status"] == "ok":
            got = res["issuer_name"]
        elif res["status"] == "uncertain":
            got = " / ".join(c["issuer_name"] for c in res["candidates"])
        else:
            got = ""
        correct = bool(re.search(r.expected_name_regex, got.upper())) if res["status"] == "ok" else False
        out.append({"ticker": r.ticker, "date": r.date, "status": res["status"], "got": got,
                    "correct": correct, "why": r.why})
    return pd.DataFrame(out)


def sec_name_table() -> pd.DataFrame:
    prof = pd.read_parquet(config.OUT / "sec_issuers.parquet", columns=["cik", "name"]).assign(**{"from": "", "to": ""})
    hist = pd.read_parquet(config.OUT / "sec_name_history.parquet")
    return pd.concat([prof, hist]).fillna("").astype(str).drop_duplicates()


def confirmed_massive_snaps() -> dict[str, pd.DataFrame]:
    """Massive rows independently corroborated by SEC within 45 days.

    This constructs retrospective weak labels, not labels known in real time.
    """
    assessments = build.source_assessments()
    sources = [s for s in ("sec_daily", "wb_sec_company_tickers", "wb_sec_ticker_txt")
               if assessments.get(s, {}).get("status") != "quarantined"]
    if not sources:
        return {}
    sec = pd.concat([load_runs(s) for s in sources])
    sec = sec[sec["cik"] != ""]
    out = {}
    for p in sorted((config.RAW / "massive_hist").glob("*.parquet")):
        d = pd.Timestamp(p.stem)
        lo, hi = (d - pd.Timedelta(days=45)).date().isoformat(), (d + pd.Timedelta(days=45)).date().isoformat()
        live = sec[(sec["first_seen"] <= hi) & (sec["last_seen"] >= lo)][["ticker", "cik"]].drop_duplicates()
        if live.empty:
            continue
        snap = massive.normalize(pd.read_parquet(p))
        snap["ticker"] = snap["ticker"].map(symbols.canonical)
        live["ticker"] = live["ticker"].map(symbols.canonical)
        snap = snap.merge(live.drop_duplicates(), on=["ticker", "cik"])
        if len(snap):
            out[p.stem] = snap
    return out


def references() -> list[str]:
    """Outside checks the build never used: royelee (ticker, date, CIK) observations and
    Quant-Lodge old -> new symbol pairs with CIK."""
    out = ["## 5. Outside reference checks", ""]
    ro = pd.read_parquet(config.OUT / "ref_royelee_observations.parquet")
    ro = ro[ro["cik"].notna() & ro["cik"].astype(str).ne("")].copy()
    ro["cik"] = ro["cik"].astype(str).str.lstrip("0")
    a = ta.audit(ro, cik_col="cik")
    ok = a[a["ta_status"] == "ok"]
    agree = (ok["ta_cik"].astype(str).str.lstrip("0") == ok["cik"]).mean()
    by_year = (a.assign(year=a["date"].str[:4], resolved=a["ta_status"].eq("ok"),
                        agree=a["ta_cik"].astype(str).str.lstrip("0").eq(a["cik"]))
                 .groupby("year")[["resolved", "agree"]].mean().round(3))
    out += [f"royelee: {len(a):,} (ticker, date, CIK) observations. Resolved to one issuer: "
            f"{(a['ta_status'] == 'ok').mean():.1%}; CIK agrees when resolved: {agree:.1%}.", "",
            "By year (share resolved, share with the same CIK):", "", by_year.to_markdown(), ""]
    ql = pd.read_parquet(config.OUT / "ref_quantlodge_changes.parquet")
    ident = pd.read_parquet(config.OUT / "identity.parquet", columns=["ticker", "cik"])
    pairs = set(zip(ident["ticker"], ident["cik"].astype(str)))
    ql = ql[ql["cik"].notna() & ql["cik"].astype(str).ne("")].copy()
    ql["cik"] = ql["cik"].astype(str).str.lstrip("0")
    ql["old_ticker"] = ql["old_ticker"].map(symbols.canonical)
    ql["new_ticker"] = ql["new_ticker"].map(symbols.canonical)
    old_ok = [(t, c) in pairs for t, c in zip(ql["old_ticker"], ql["cik"])]
    new_ok = [(t, c) in pairs for t, c in zip(ql["new_ticker"], ql["cik"])]
    both = sum(o and n for o, n in zip(old_ok, new_ok))
    out += [f"Quant-Lodge: {len(ql):,} old -> new symbol pairs with CIK. Old ticker carries that CIK in the "
            f"database: {sum(old_ok) / len(ql):.1%}; new ticker: {sum(new_ok) / len(ql):.1%}; both: "
            f"{both / len(ql):.1%}.", ""]
    return out


def coverage() -> list[str]:
    ident = pd.read_parquet(config.OUT / "identity.parquet", columns=["valid_from", "valid_to", "cik"])
    rows = []
    for year in range(1995, date.today().year + 1):
        d = f"{year}-07-01"
        alive = ident[(ident["valid_from"] <= d) & (ident["valid_to"].fillna("9999") >= d)]
        rows.append({"year": year, "tickers": len(alive), "with_cik": int((alive["cik"].fillna("") != "").sum())})
    return ["## 6. Coverage (periods alive on July 1 of each year)", "",
            pd.DataFrame(rows).to_markdown(index=False), ""]


def name_matching_report(pairs: pd.DataFrame, table: pd.DataFrame, kinds: pd.DataFrame, model: dict) -> list[str]:
    """How well three simple models tell whether two company names are the same issuer."""
    validation = table.attrs["validation"]
    return ["## 2. Name matching", "",
            f"Pairs: {pairs['kind'].value_counts().to_dict()}", "",
            "The CIKs are split into five folds. A pair is scored by a model that has seen neither of its "
            "two companies, and every pair is scored once. The pairs are sampled on purpose (many hard "
            "ones), so these scores do not say how often the full build is right.", "",
            f"{validation['validation_splits']} fitted splits, {validation['evaluated_pairs']:,} of "
            f"{validation['input_pairs']:,} pairs scored, {validation['evaluation_positive_share']:.1%} positive.", "",
            table.to_markdown(), "", "Accuracy by pair type:", "", kinds.to_markdown(), "",
            f"Saved model: logistic regression, threshold {model['threshold']:.2f}, data/release/name_model.json.", ""]


def main() -> None:
    lines = ["# Results", "", f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}", "", "These checks are made with today's knowledge of who held each ticker. "
             "The known cases are a small hand-made list, so their score is not an accuracy rate "
             "for the whole table.", ""]
    g = gold()
    lines += [f"## 1. Known cases: {g['correct'].sum()} / {len(g)} correct", "",
              g.to_markdown(index=False), ""]

    snaps = confirmed_massive_snaps()
    if snaps:
        pairs = ml.make_pairs(snaps, sec_name_table(), max_per_class=15000)
        table, kinds = ml.evaluate(pairs)
        validation = table.attrs["validation"]
        validation["excluded_label_sources"] = [s for s, assessment in build.source_assessments().items()
                                                if assessment.get("status") == "quarantined"]
        validation["generated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        validation_path = config.OUT / "name_model_validation.json"
        temporary = validation_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(validation, indent=2) + "\n", encoding="utf-8")
        temporary.replace(validation_path)
        model = ml.fit_and_save(pairs, float(table.loc["logistic", "threshold"]))
        lines += name_matching_report(pairs, table, kinds, model)

    v = pd.read_parquet(config.OUT / "vendor_cik_check.parquet")
    share = v.groupby("cik_check")["n_runs"].sum()
    lines += ["## 3. Vendor (Massive) CIK check", "",
              "Each Massive (CIK, name) is compared with every SEC name of that CIK (current and former).", "",
              share.rename("runs").to_frame().to_markdown(), "",
              f"Suspect share: {share.get('suspect', 0) / share.sum():.1%} of checked runs.", "",
              "Lowest-scoring examples:", "",
              v[v["cik_check"] == "suspect"].sort_values("n_runs", ascending=False).head(15).to_markdown(index=False), ""]
    lines += references()

    t = pd.read_parquet(config.OUT / "tickers.parquet")
    lines += ["## 4. Ticker reuse", "",
              f"- tickers: {len(t):,}", f"- used by 2+ different companies: {int(t['reused'].sum()):,}",
              f"- same company, new CIK (reorganizations): {int(t['cik_changed'].sum()):,}", "",
              "Highest collision risk:", "",
              t.sort_values("collision_risk_score", ascending=False).head(15).to_markdown(index=False), ""]
    lines += coverage()
    (config.ROOT / "docs" / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
