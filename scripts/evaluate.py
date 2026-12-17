"""Evaluate the database and the name-matching model; writes docs/RESULTS.md.

1. Gold cases (docs/gold_cases.csv): famous ticker/date pairs with a known company.
2. Name matcher: rule vs logistic vs boosting, disjoint endpoint CIKs, labels from
   SEC-confirmed (ticker, CIK, date) pairs (vendor CIKs alone are not trusted).
3. Vendor CIK check: share of Massive (ticker, CIK) records whose name matches no
   SEC name of that CIK, by decade of last observation.
4. Ticker reuse statistics.
"""
from __future__ import annotations

import re
import sys
import json
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

import ticker_afterlife as ta  # noqa: E402
from ticker_afterlife import build, config, ml, selective, symbols  # noqa: E402
from ticker_afterlife.runs import load_runs  # noqa: E402
from ticker_afterlife.sources import massive  # noqa: E402


def gold() -> pd.DataFrame:
    cases = pd.read_csv(config.ROOT / "docs" / "gold_cases.csv")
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


def selective_diagnostics(table: pd.DataFrame) -> list[str]:
    """Save held-out predictions and fixed-margin review diagnostics."""
    predictions = table.attrs["predictions"]
    config.write_parquet_atomic(predictions, config.OUT / "name_model_oof.parquet")
    curves = selective.risk_coverage(predictions)
    curves.to_csv(config.OUT / "name_model_risk_coverage.csv", index=False)
    selective.review_queue(predictions).to_csv(config.OUT / "name_model_review_queue.csv", index=False)
    fingerprint = hashlib.sha256(predictions.to_csv(index=False).encode("utf-8")).hexdigest()
    metadata = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "prediction_sha256": fingerprint, "rows": len(predictions),
                "margins_fixed_before_evaluation": list(selective.DEFAULT_MARGINS),
                "models": list(selective.MODELS), "threshold_selection": "none",
                "score_interpretation": "Model scores are not calibrated historical identity probabilities.",
                "label_interpretation": "Sampled SEC/vendor weak labels; different CIKs can represent reorganizations.",
                "validation": table.attrs["validation"]}
    (config.OUT / "name_model_selective.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    figures = config.ROOT / "docs" / "figures"
    figures.mkdir(exist_ok=True)
    selective.plot_risk_coverage(curves, figures / "name_model_risk_coverage.png")
    overview = curves[curves.kind.eq("all") & curves.margin.isin([0, .3, .45])]
    columns = ["model", "margin", "pairs", "accepted_pairs", "coverage", "errors", "accepted_error",
               "positive_coverage", "negative_coverage"]
    return ["### Original baseline: abstention and review diagnostics", "",
            "Seven margins were fixed before evaluation; no threshold was selected from these results. "
            "The acceptance rule is |model score - 0.5| >= margin. Coverage is the accepted share; "
            "error is disagreement with weak labels among accepted pairs. Zero accepted cases have "
            "undefined error. Class-specific coverage exposes rejection of almost all positive pairs "
            "even when the accepted error looks small. These are diagnostic curves, not calibrated risk guarantees.", "",
            overview[columns].round(4).to_markdown(index=False), "",
            "Per-kind and same-ticker curves remain available in the reproducible CSV artifacts. "
            "These curves belong to the original baseline training design described above, separately from "
            "the paired raw_v2 experiment.", "",
            "High model scores do not establish a legal issuer or security transition. "
            "The review queue prioritizes same-ticker pairs, model disagreements and scores near "
            "the decision boundary without using label outcomes to rank cases. It does not relabel data "
            "or change production identity assignments.", "",
            "![Held-out abstention diagnostics](figures/name_model_risk_coverage.png)", "",
            "Reproducible artifacts: data/release/name_model_oof.parquet, "
            "name_model_risk_coverage.csv, name_model_review_queue.csv and name_model_selective.json. "
            "Selective-classification background: "
            "[El-Yaniv and Wiener (2010)](https://www.jmlr.org/papers/volume11/el-yaniv10a/el-yaniv10a.pdf), "
            "[Geifman and El-Yaniv (2019)](https://proceedings.mlr.press/v97/geifman19a.html). "
            "This implements fixed-margin diagnostics, not their learning algorithms or guarantees.", ""]


def precision_diagnostics() -> list[str]:
    """Show the finite round-five assessment from verified saved arithmetic."""
    folder = config.DATA / "experiments/round5_precision"
    path = folder / "summary.json"
    if not path.exists():
        return []
    summary = json.loads(path.read_text(encoding="utf-8"))
    if not summary.get("final_test_present"):
        return []
    completed_path = folder / "final_unseal_completed.json"
    if not completed_path.exists():
        raise ValueError("Round-five results lack a once-only completion record")
    import hashlib
    completed = json.loads(completed_path.read_text(encoding="utf-8"))
    artifact_path = folder / "artifact_manifest.json"
    if hashlib.sha256(artifact_path.read_bytes()).hexdigest() != completed["artifact_manifest_sha256"]:
        raise ValueError("Round-five saved artifact manifest changed")
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    for base, values in ((folder, artifact["artifacts"]), (config.ROOT, artifact["figure"])):
        for name, expected in values.items():
            if hashlib.sha256((base / name).read_bytes()).hexdigest() != expected:
                raise ValueError("Round-five saved artifact changed: " + name)
    metrics = pd.DataFrame(summary["results"])
    pd.testing.assert_frame_equal(pd.read_csv(folder / "metrics.csv"), metrics, check_dtype=False,
                                  check_exact=False, atol=1e-12, rtol=1e-12)
    from ticker_afterlife.research_precision import final_criterion
    if final_criterion(summary["results"]) != summary["criterion"]:
        raise ValueError("Round-five criterion contradicts saved metrics")
    status = "passed" if summary["criterion"]["passed"] else "not passed"
    selection = summary["selection"]
    return ["### Latest assessment: the false-match and recall tradeoff", "",
            "Round five addresses the previous refit's false-match cost. It uses the same 38 name features, "
            "444 legacy training pairs plus 600 new training units, 200 separate validation units and "
            "200 locked test units. Known components and all cached aliases are separated and earlier "
            "evaluation cases and the entire primary reservation are excluded from the new cohorts.", "",
            f"Three fixed learners and 91 thresholds per learner were compared on validation only. "
            f"Selected learner: **{selection['learner']}**, threshold **{selection['threshold']:.2f}**. "
            "The candidate was frozen without refitting on validation; only that candidate and the frozen "
            "adapted LR baseline were assessed once on the new test.", "",
            metrics[["method", "pairs", "fp", "fn", "precision", "recall", "f1", "auc", "average_precision"]].round(5).to_markdown(index=False), "",
            f"Strict final criterion **{status}**: fewer false positives than the baseline on this same "
            "test, recall at least its recall and at least 0.59, with full coverage. "
            f"Validation selection status: `{selection['status']}`. No candidate is reselected after this result.", "",
            "These are constructed SEC filer-name associations, not primary adjudications of legal or security "
            "identity. Sample precision does not estimate population precision. This empirical selection "
            "has no Neyman–Pearson error guarantee or automatic production promotion.", "",
            "![Round-five false matches and recall](figures/round5_precision_comparison.png)", "",
            "[Full round-five sources, methods and validation report](ROUND5_CONTINUATION_REVIEW.md). "
            "Replay: `python scripts/evaluate_ml_round5.py --phase replay`.", ""]


def remediation_diagnostics() -> list[str]:
    """Publish only the saved, completed second assessment; never fit or score."""
    folder = config.DATA / "experiments/round4_remediation"
    path = folder / "summary.json"
    if not path.exists():
        return []
    summary = json.loads(path.read_text(encoding="utf-8"))
    if not summary.get("final_test_present"):
        return []
    if not (folder / "final_unseal_completed.json").exists():
        raise ValueError("Fresh remediation results lack their once-only completion record")
    metrics = pd.DataFrame(summary["results"])
    status = "passed" if summary["criterion"]["passed"] else "not passed"
    return ["### Separate development-only refit: a second untouched cohort", "",
            "The first locked test below exposed poor historical-rename performance. This motivated "
            "one separate candidate, keeping the same 38 lexical features and a fixed 0.5 threshold. "
            "A training-only scaler and L2 logistic regression (C=1, lbfgs, max_iter=2000, seed=0) use "
            "only 444 frozen weak-development pairs in 200 units. Original final, primary and secondary "
            "rows never enter this fit. There is no hyperparameter/feature search or revision after "
            "the fresh assessment.", "",
            metrics[["method", "pairs", "connected_units", "errors", "error_rate", "precision", "recall", "f1", "auc", "average_precision"]].round(5).to_markdown(index=False), "",
            f"Fixed criterion **{status}**: strictly fewer fresh errors than both frozen baselines "
            "and positive recall no lower than lexical_v3. Fresh companies exclude every prior weak "
            "development/test component and aliases plus the whole 512-component primary reservation. "
            "The candidate/model/code/cohort are frozen before a once-only new test. This is a "
            "follow-up hypothesis informed by the first result, not its original preregistration or a "
            "replacement of that failed assessment.", "",
            "These are weak SEC filer-name associations and historically observed stock candidates. "
            "Same-publisher conventions, sampled prevalence and incomplete ultimate-parent genealogy "
            "remain limitations. Scores are uncalibrated and no population legal-identity accuracy "
            "or automatic production-model replacement is claimed. Per-kind confusion counts and "
            "paired connected-unit intervals are retained in the full separate experiment.", "",
            "The gain comes with a material false-match regression: 3→43 false positives versus old "
            "lexical, despite 157→82 missed matches. Precision falls 0.9348→0.7329. This tradeoff must "
            "accompany the higher F1/recall; it is not a safer legal-identity decision.", "",
            "![Fresh refit and its false-match cost](figures/round4_remediation_comparison.png)", "",
            "[Full separate assessment](../data/experiments/round4_remediation/REPORT.md). "
            "Replay: `python scripts/evaluate_ml_remediation_round4.py --phase replay`.", ""]


def round4_diagnostics() -> list[str]:
    """Lead with genuinely new-company final cohorts once unseal is complete."""
    folder = config.DATA / "experiments/round4_unseen"
    path = folder / "summary.json"
    if not path.exists():
        return []
    summary = json.loads(path.read_text(encoding="utf-8"))
    if not summary.get("final_test_present"):
        return []
    if not (folder / "final_unseal_completed.json").exists():
        raise ValueError("Round-four summary has final rows without a completed unseal record")
    results = pd.DataFrame(summary["results"])
    final = results[results.partition.eq("final_test")]
    classifiers = final[final.method.ne("chosen_policy")]
    policy = final[final.method.eq("chosen_policy")]
    decision = summary["chosen_policy"]
    status = summary["final_assessment"]["status"]
    lines = ["### First new-filer locked test: primary adjudication and separate weak probe", "",
            "This assessment uses companies outside every original 20,604-pair endpoint CIK and all "
            "cached exact-name/known legal-family alias components touching those companies. "
            "The two portable logistic models are frozen. Deterministic component partitions separate "
            "development from an encrypted final test; primary adjudication and the larger SEC-name "
            "weak probe use disjoint reserved components. The test was unsealed only after the "
            "development policy and model/protocol/cohort hashes were fixed. No classifier was refitted, "
            "and the original 13 inspected cases are not reused in these new cohorts.", "",
            "The population consists of historically observed NYSE/Nasdaq stock-company candidates, "
            "not a newly verified current-listed universe. Primary cases additionally require filing/listing "
            "evidence. An initial current-only screen was insufficient and was amended before scoring. "
            "Known alias/family exclusion is incomplete ultimate-parent genealogy; source conventions "
            "and historical periods are not independently held out. The new case mix differs from the "
            "earlier benchmark, so old-versus-new F1 is not a paired improvement estimate.", "",
            "Frozen-classifier results on the locked cohorts (primary and weak labels are not pooled):", "",
            classifiers[["cohort", "method", "pairs", "connected_units", "endpoint_filers", "forced_decision_errors", "forced_precision",
                         "forced_recall", "forced_f1", "forced_auc", "forced_average_precision"]].round(5).to_markdown(index=False), "",
            f"Development chose mode `{decision['mode']}` with margin `{decision.get('margin')}`. "
            "Strict selection requires at least ten connected development units and three units per "
            "label; otherwise the experiment is infeasible and retains lexical_v3 without evaluating "
            "a margin grid. Parent-linked secondary cases cannot rescue those counts. "
            "The finite candidate family accepts only agreeing frozen-model decisions above a minimum "
            "score margin, selected using primary development error and coverage floors on both "
            "development cohorts. If no candidate strictly improves primary-development accepted error "
            "while retaining 60% overall and 50% of each label, lexical_v3 is retained.", "",
            policy[["cohort", "pairs", "forced_decision_errors", "accepted_pairs", "accepted_errors", "rejected_pairs",
                    "coverage", "accepted_error", "accepted_errors_per_all_pairs", "positive_coverage", "negative_coverage",
                    "errors_or_unresolved"]].round(5).to_markdown(index=False), "",
            f"Predeclared locked-test confirmation assessment: **{status}**. "
            "This assessment cannot change the frozen policy. Rejections are unresolved work, not correct "
            "answers; underlying forced predictions/F1 do not improve through abstention. Both classifiers "
            "share training pairs and nested features, so their agreement is correlated model behavior. "
            "Scores remain uncalibrated.", "",
            "Primary cases are a small purposeful case-control sample. Report counts and connected-unit "
            "resampling intervals with that scope (no interval is estimated below ten units); final "
            "sampling balance is not assumed after source/family attrition. Zero observed errors or boundary-degenerate intervals "
            "do not establish zero deployment risk. Separate by-kind results, development selection, "
            "model/input fingerprints and intervals are in data/experiments/round4_unseen. "
            "The earlier experiments below reuse an inspected benchmark and are retained as historical "
            "research, separately from this new-company assessment.", "",
            "Reproduce saved outputs with `python scripts/evaluate_ml_round4.py --phase replay`; "
            "replay verifies saved artifacts and never retunes or decrypts the final test again.", "",
            "![First locked test; no abstention policy selected](figures/round4_first_unseen_test.png)", ""]
    secondary = pd.DataFrame(summary.get("secondary_results", []))
    if not secondary.empty:
        table = secondary[secondary.partition.eq("final_test") & secondary.method.ne("chosen_policy")]
        lines += ["#### Secondary CIK/alias-novel cases with known later-parent links", "",
                  "These descriptive cases are not an economic-family cold-start test. Both their development "
                  "and final rows were scored only after policy freeze and final authorization. They never "
                  "enter strict selection, coverage floors, confirmation or the primary/weak totals above.", "",
                  table[["method", "pairs", "connected_units", "endpoint_filers", "positive_pairs", "negative_pairs",
                         "forced_decision_errors", "forced_decision_error"]].round(5).to_markdown(index=False), "",
                  "Negative-only strata cannot estimate positive recall, matching F1 or AUC. "
                  "Read their class counts and observed errors rather than interpreting a conventional F1 of zero.", ""]
    return lines


def round3_diagnostics(current_pairs: pd.DataFrame) -> list[str]:
    """Report the registered lexical experiment with its observed tradeoffs."""
    folder = config.DATA / "experiments" / "round3_ml"
    summary_path = folder / "summary.json"
    frozen_path = folder / "reference_raw_v2" / "name_model_oof.parquet"
    if not summary_path.exists() or not frozen_path.exists():
        return []
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    table = pd.DataFrame(summary["metrics"])
    primary = table[table.scope.eq("primary_nonhard") & table.model.ne("rule")]
    indexed = table.set_index(["scope", "feature_set", "model"])
    changes = pd.DataFrame(summary["paired_changes"])
    frozen = pd.read_parquet(frozen_path)
    columns = ["a", "b", "label", "kind", "cik_a", "cik_b"]
    same_population = (len(frozen) == len(current_pairs) and
                       frozen[columns].fillna("").astype(str).reset_index(drop=True).equals(
                           current_pairs[columns].fillna("").astype(str).reset_index(drop=True)))
    old_ap = indexed.loc[("primary_nonhard", "raw_v2", "boosting"), "avg_precision"]
    new_ap = indexed.loc[("primary_nonhard", "lexical_v3", "boosting"), "avg_precision"]
    hard_counts = {model: [int(indexed.loc[("posthoc_hard_same_ticker", feature, model), "errors"])
                           for feature in ("raw_v2", "lexical_v3")] for model in ("logistic", "boosting")}
    decisions = summary["research_criterion_passes"]
    selected_model = ("The portable logistic research model is data/release/name_model_lexical_v3.json, used with "
                      "ticker_afterlife.research_lexical.predict." if decisions["logistic"] else
                      "The portable research choice remains raw_v2; the lexical logistic candidate is retained only as an experiment.")
    ap_direction = "decreases" if new_ap < old_ap else "increases" if new_ap > old_ap else "is unchanged"
    title = ("### Prior adaptive benchmark experiment: lexical_v3 versus raw_v2" if round4_diagnostics() else
             "### Latest research experiment: lexical_v3 versus raw_v2")
    return [title, "",
            "One predeclared block adds ten stateless comparisons: character bigram/trigram multiset "
            "Dice, token-multiplicity Dice/containment and core initialism comparisons. It adds no "
            "learned vocabulary, issuer/ticker identifiers or adjudication labels. The fixed learners, "
            "thresholds, 20,604 frozen pairs and 15 issuer-fold-pair splits are unchanged. Both endpoint "
            "issuers are excluded from training, and all 13 diagnostic pairs are globally excluded from "
            "every fit for both representations. Primary results use 20,591 non-diagnostic weak-label pairs.", "",
            ("The frozen pair population matches the current ordinary benchmark." if same_population else
             "This experiment uses the frozen prior pair population; the current ordinary benchmark differs."), "",
            primary[["feature_set", "model", "n", "errors", "precision", "recall", "f1", "auc", "avg_precision"]]
                .round(5).to_markdown(index=False), "",
            changes[changes.scope.eq("primary_nonhard")].to_markdown(index=False), "",
            "The predeclared research criterion requires strictly higher primary F1 AND fewer primary "
            f"errors. Logistic meets it: {decisions['logistic']}; boosting: {decisions['boosting']}. "
            + selected_model + " This leaves the production resolver and earlier "
            "research models unchanged.", "",
            f"Tradeoffs remain visible: boosting average precision {ap_direction}: {old_ap:.5f} → {new_ap:.5f}. "
            f"On the original 13 post-hoc rows, logistic errors change {hard_counts['logistic'][0]} → "
            f"{hard_counts['logistic'][1]}, while boosting errors change {hard_counts['boosting'][0]} → "
            f"{hard_counts['boosting'][1]}. These diagnostics were not used for selection. Fixed-margin "
            "coverage and class-specific rejection results are retained in round3_ml/risk_coverage.csv; "
            "no threshold or calibration procedure was fitted.", "",
            "This is adaptive research on a benchmark inspected across multiple rounds, not a new "
            "independent generalization estimate. Scores are uncalibrated; issuer-disjoint does not mean "
            "corporate-family, time or source-disjoint. Name agreement cannot establish legal-filer or "
            "security-class identity, and overlapping training sets preclude naive independent-fold significance claims.", "",
            "Academic grounding: [Christen (2006), q-gram/name comparisons]"
            "(https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf) and "
            "[Cohen, Ravikumar and Fienberg (2003), character/token entity-name comparisons]"
            "(https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf). "
            "This adapts generic comparison ideas; it does not replicate their datasets or corpus-weighted methods.", "",
            "Reproduce with `python scripts/evaluate_ml_round3.py`. The registered design, per-kind metrics, "
            "held-out predictions, changed error rows, risk curves, strict portable model and standalone "
            "report are in data/experiments/round3_ml.", "",
            "![Paired lexical comparison](../data/experiments/round3_ml/feature_comparison.png)", ""]


def round2_diagnostics(current_pairs: pd.DataFrame) -> list[str]:
    """Include the separate paired ablation without confusing its training rule.

    The ordinary benchmark below retains its original training population. This
    comparison refits BOTH representations after globally withholding the 13
    diagnostic pairs; its effects must be compared within that paired design.
    """
    folder = config.DATA / "experiments" / "round2_ml"
    summary_path = folder / "summary.json"
    frozen_path = folder / "baseline_release" / "name_model_oof.parquet"
    if not summary_path.exists() or not frozen_path.exists():
        return []
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    frozen = pd.read_parquet(frozen_path)
    columns = ["a", "b", "label", "kind", "cik_a", "cik_b"]
    same_population = (len(frozen) == len(current_pairs)
                       and frozen[columns].fillna("").astype(str).reset_index(drop=True).equals(
                           current_pairs[columns].fillna("").astype(str).reset_index(drop=True)))
    table = pd.DataFrame(summary["metrics"])
    primary = table[table.scope.eq("primary_nonhard") & table.model.ne("rule")]
    diagnostic = table[table.scope.eq("posthoc_hard_same_ticker") & table.model.ne("rule")]
    title = ("### Prior round-two research: raw-information improvement" if
             (config.DATA / "experiments/round3_ml/summary.json").exists() else
             "### Current research model: paired raw-information improvement")
    return [title, "",
            "The legacy normalization discards some original digits, legal-form, share-class and suffix information. "
            "A versioned extension adds 17 generic comparison features while retaining the same learners and "
            "fixed 0.5 thresholds. It contains no absolute company names, tickers or CIK values as features.", "",
            ("The pair population matches the current benchmark. " if same_population else
             "This is a frozen earlier pair population; it differs from the current benchmark. ") +
            "All 13 original same-ticker cases are excluded from EVERY training fit for BOTH the refitted "
            "baseline and the extension. Both endpoint issuers remain excluded from each test fold. "
            "The primary comparison contains 20,591 non-diagnostic weak-label pairs. Compare these "
            "paired results with each other; the original baseline below uses a different training design.", "",
            primary[["feature_set", "model", "n", "errors", "precision", "recall", "f1", "auc", "avg_precision"]]
                .round(5).to_markdown(index=False), "",
            "Original weak-label hard cases are post-hoc diagnostics, not independent adjudicated ground truth:", "",
            diagnostic[["feature_set", "model", "n", "errors", "accuracy"]].round(5).to_markdown(index=False), "",
            "These are descriptive paired improvements on sampled weak labels. Rows share issuers and the "
            "cross-validation fits share training observations, so no independent-fold significance test or "
            "deployment error guarantee is claimed. Newly adjudicated cases are not read by this experiment.", "",
            "The portable logistic research artifact is data/release/name_model_raw_v2.json. It declares its "
            "feature set and version and works with ml.predict. The legacy name_model.json and production "
            "resolver heuristics are retained. The new scores remain uncalibrated.", "",
            "Reproduce with `python scripts/evaluate_ml_round2.py`; verified cached predictions regenerate "
            "the figure and versioned research artifact. A fresh output directory fits the same declared protocol.", "",
            "![Paired feature comparison](../data/experiments/round2_ml/feature_comparison.png)", ""]


def name_matching_report(pairs: pd.DataFrame, table: pd.DataFrame, kinds: pd.DataFrame, model: dict) -> list[str]:
    """Lead with the paired research comparison; retain original metrics once."""
    validation = table.attrs["validation"]
    lines = ["## 2. Name matching: research comparisons and original baseline", "",
             "Versioned research representations are compared on identical frozen pairs and issuer "
             "splits within each experiment. Earlier experiments and the original baseline are retained for "
             "reproducibility. These models compare names; historical legal identity still requires "
             "dated evidence. Scores are not calibrated probabilities.", ""]
    lines += precision_diagnostics()
    lines += remediation_diagnostics()
    lines += round4_diagnostics()
    lines += round3_diagnostics(pairs)
    lines += round2_diagnostics(pairs)
    lines += ["### Original baseline benchmark (retained for reproducibility)", "",
              "This is the original 11-feature representation and training rule: the 13 diagnostic "
              "pairs may enter training whenever their endpoint issuers are not held out. The paired "
              "research comparison above globally excludes those 13 from both representations' "
              "training, so its effect sizes must be calculated within that comparison.", "",
              f"Pairs: {pairs['kind'].value_counts().to_dict()}", "",
              "Issuer CIKs are partitioned into five folds. Each unordered fold pair defines a test split; "
              "training excludes the union of the two endpoint folds. Same-fold pairs hold out one fold. "
              "Every supplied pair is scored exactly once, including cross-fold negatives. "
              "This removes the previous within-fold-only scoring selection bias. "
              "Training fractions vary across splits and are reported rather than assumed equal. "
              "Thresholds are fixed before evaluation. The supplied pairs are deliberately sampled, "
              "so even complete scoring does not estimate deployment precision. "
              "Different CIKs provide weak negative labels and may include corporate reorganizations. "
              "The benchmark is an entity-resolution task, not a trading backtest.", "",
              f"Validation: {validation['validation_splits']} fitted splits; "
              f"{validation['evaluated_pairs']:,}/{validation['input_pairs']:,} pairs scored; "
              f"input/scored positive share {validation['input_positive_share']:.2%}/"
              f"{validation['evaluation_positive_share']:.2%}. "
              "Per-split pair and issuer counts are saved to data/release/name_model_validation.json.", "",
              table.to_markdown(), "", "Original baseline accuracy by pair type:", "", kinds.to_markdown(), "",
              f"Retained original logistic model (threshold {model['threshold']:.2f}): data/release/name_model.json. "
              "The separate research artifact is data/release/name_model_raw_v2.json.", ""]
    lines += selective_diagnostics(table)
    return lines


def main() -> None:
    lines = ["# Results", "", f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}", "", "These are retrospective identity checks. They do not establish that "
             "historical identities were known at the time, and the small gold set is a smoke test, "
             "not an estimate of population accuracy.", ""]
    g = gold()
    lines += [f"## 1. Gold cases: {g['correct'].sum()} / {len(g)} correct", "",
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
