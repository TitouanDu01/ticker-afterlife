"""Compare the frozen round-two baseline with the rebuilt release.

    python scripts/summarize_round2.py

This is a descriptive integration audit. It does not estimate population accuracy
or independently validate the post-hoc adjudication cohort.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import api, config, security


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    baseline = config.RAW / "continuation/2026-11-14-round2-root/baseline"
    target = config.DATA / "validation/round2"
    target.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((baseline / "manifest.json").read_text(encoding="utf-8"))
    # This script reads the separately frozen baseline, never an earlier count
    # copied into prose. Verify its original bytes before making comparisons.
    for filename, record in manifest.items():
        path = baseline / filename
        if path.stat().st_size != record["bytes"] or sha(path) != record["sha256"]:
            raise ValueError("Frozen baseline changed: " + str(path))
    before = pd.read_parquet(baseline / "identity.parquet")
    after = pd.read_parquet(config.OUT / "identity.parquet")
    transitions = pd.read_csv(config.DATA / "reference/proposals/2026-11-14_round2_reuse/verified_issuer_transitions_proposed.csv", dtype=str)
    rows = []
    for event in transitions.to_dict("records"):
        for phase, frame in [("baseline", before), ("rebuilt", after)]:
            new = frame[frame.ticker.eq(event["ticker"]) & frame.cik.eq(event["new_cik"])]
            old = frame[frame.ticker.eq(event["ticker"]) & frame.cik.eq(event["old_cik"])]
            first = new.valid_from.min() if len(new) else None
            closed = old.valid_to.dropna()
            last = closed[closed.ne("")].max() if len(closed[closed.ne("")]) else None
            rows.append({"ticker": event["ticker"], "phase": phase, "old_cik": event["old_cik"],
                         "new_cik": event["new_cik"], "legal_effective_date": event["effective_date"],
                         "old_periods": len(old),
                         "open_old_periods": int((old.valid_to.isna() | old.valid_to.eq("")).sum()),
                         "first_new_period": first, "last_old_period": last,
                         "new_start_minus_legal_days": ((pd.Timestamp(first) - pd.Timestamp(event["effective_date"])).days
                                                        if first else None),
                         "date_basis": event["date_basis"], "source_url": event["source_url"]})
    comparison = pd.DataFrame(rows)
    comparison.to_csv(target / "legal_transition_comparison.csv", index=False)
    rebuilt = comparison[comparison.phase.eq("rebuilt")]
    if rebuilt.old_periods.eq(0).any() or rebuilt.open_old_periods.gt(0).any():
        raise AssertionError("A verified predecessor is missing or remains open after its legal handoff")
    if rebuilt.first_new_period.ne(rebuilt.legal_effective_date).any():
        raise AssertionError("A verified new-issuer legal boundary was not applied")
    if (pd.to_datetime(rebuilt.last_old_period) >= pd.to_datetime(rebuilt.legal_effective_date)).any():
        raise AssertionError("A predecessor crosses the verified legal handoff")
    legal_queries = []
    for event in transitions.to_dict("records"):
        query = api.resolve(event["ticker"], event["effective_date"], identity=after)
        legal_queries.append(query)
        if query["status"] != "ok" or query.get("cik") != event["new_cik"]:
            raise AssertionError("Verified legal-date query did not uniquely resolve to its successor: " + event["ticker"])
    probes = []
    for day in ["2020-10-29", "2020-10-30", "2021-04-01", "2021-11-08", "2021-11-09"]:
        probes.append({"ticker": "HTZ", "date": day,
                       "baseline_status": api.resolve("HTZ", day, identity=before)["status"],
                       "rebuilt_status": api.resolve("HTZ", day, identity=after)["status"],
                       "security_status": security.assess_security("HTZ", day, cik="1657853")["status"]})
    for probe in probes[1:4]:
        if probe["rebuilt_status"] != "unknown":
            raise AssertionError("The main resolver still supplies an issuer inside its documented HTZ gap")
    bulk = api.audit(pd.DataFrame({"ticker": ["HTZ"] * 3,
                                   "date": ["2020-10-30", "2021-04-01", "2021-11-08"]}), identity=after)
    if not bulk.ta_status.eq("unknown").all():
        raise AssertionError("The bulk resolver disagrees on the documented gap")
    goro = after[after.ticker.eq("GORO")]
    goro_old = goro[goro.cik.eq("1160791")].valid_to.dropna().max()
    goro_new = goro[goro.cik.eq("1515964")].valid_from.min()
    counts = {}
    for table in ["identity", "tickers", "events", "historical_evidence", "universe"]:
        old, new = pd.read_parquet(baseline / f"{table}.parquet"), pd.read_parquet(config.OUT / f"{table}.parquet")
        counts[table] = {"before": len(old), "after": len(new), "change": len(new) - len(old)}
        if table == "universe":
            new_symbols = sorted(set(new.ticker) - set(old.ticker))
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "counts": counts, "net_new_discovery_symbols": len(new_symbols),
              "new_discovery_symbols": new_symbols, "integrated_legal_transitions": len(rebuilt),
              "legal_date_resolver_queries": legal_queries,
              "hertz_resolver_probes": probes,
              "goro_policy": "Primary listing contradiction remains unresolved; no forced transition or gap.",
              "goro_snapshot_boundary": {"old_last_date": goro_old, "new_first_date": goro_new,
                                          "status": "snapshot_reconstruction_not_primary_verified_trading"},
              "limitations": "Seven inspected legal handoffs are integration checks, not an independent holdout. Legal end-of-day identity is distinct from first trading. No completeness or calibrated accuracy claim.",
              "release_hashes": {table: sha(config.OUT / f"{table}.parquet") for table in counts}}
    (target / "integration_summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5.2), constrained_layout=True)
    plot = comparison.pivot(index="ticker", columns="phase", values="new_start_minus_legal_days")
    ax.barh(plot.index, plot.baseline, color="#2166ac", label="Previous reconstructed first successor date")
    ax.scatter(plot.rebuilt, plot.index, color="#7b3294", s=45, zorder=3, label="Primary-verified legal handoff")
    ax.axvline(0, color="#666666", linewidth=.8)
    ax.set_xlim(-.4, max(1, float(plot.baseline.max())) + .5)
    ax.set_xlabel("Days relative to verified corporate effective date")
    ax.set_title("Seven corrected legal-issuer handoffs\nDates are not independently verified first trading sessions")
    ax.grid(axis="x", alpha=.18)
    ax.set_axisbelow(True)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", fontsize=8)
    figure = config.ROOT / "docs/figures/round2_legal_handoffs.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=180, facecolor="white")
    plt.close(fig)
    quality = json.loads((config.OUT / "quality_report.json").read_text(encoding="utf-8"))
    wheel = json.loads((target / "wheel_portability.json").read_text(encoding="utf-8"))
    suites = list(ElementTree.parse(config.DATA / "validation/round2_pytest.xml").getroot().iter("testsuite"))
    tests = {key: sum(int(s.attrib.get(key, 0)) for s in suites) for key in ("tests", "errors", "failures", "skipped")}
    if not quality["passed"] or tests["errors"] or tests["failures"]:
        raise AssertionError("Cannot report a successful continuation with failed release/tests")
    metrics = pd.read_csv(config.DATA / "experiments/round2_ml/metrics.csv")
    primary = metrics[metrics.scope.eq("primary_nonhard") & metrics.model.ne("rule")]
    sizes = pd.DataFrame([{"table": key, **value} for key, value in counts.items()])
    handoffs = comparison.pivot(index="ticker", columns="phase", values="first_new_period").reset_index()
    handoffs = handoffs.merge(rebuilt[["ticker", "legal_effective_date"]], on="ticker")
    lines = ["# Second deep continuation — Ticker Afterlife", "",
             f"Generated: {report['generated_utc']}", "",
             "The continuation adds historical document evidence, corrects seven legal-issuer handoffs, "
             "enforces a documented Hertz ticker gap, and improves a versioned research name matcher. "
             "The new document facts and adjudication labels are kept outside ML training. The paired "
             "experiment also excludes the 13 original diagnostic rows from every fit; the original "
             "baseline retains its earlier training design.", "",
             "## Rebuilt database", "", sizes.to_markdown(index=False), "",
             f"The new documents add **{len(new_symbols):,} previously unevidenced symbols** against the "
             "frozen 94,705-symbol baseline. Counts include multiple security types and weaker evidence; "
             "they do not measure market completeness, new companies or confirmed delistings. "
             "Event changes refresh pre-existing stored inputs; the newly acquired documents add no boundary events.", "",
             "## Historical acquisition", "",
             "The integrated evidence contains **9,995 claims covering 9,844 symbols**: 9,600 simple-symbol "
             "rows in a 7 April 1997 mailing-list inventory and 395 primary NASD claims from six notices "
             "published in 1984, 1989 and 1993. Seven publication days span 29 May 1984 to 7 April 1997. "
             "381 claims preserve a separate announced/reported action date; pending actions retain an "
             "unknown date. 167 spaced class/warrant fields and three unrelated routing tables remain quarantined.", "",
             "Publication, observation and action dates stay distinct. NMS-status deletion does not mean "
             "exchange delisting. The new sources contribute neither CIKs nor identity votes, corporate-action "
             "events or ML truth labels. Redistributability is not established merely by public access. "
             "[Source review and primary links](SOURCE_REVIEW.md).", "",
             "## Reuse adjudication and identity corrections", "",
             "The 13 inspected weak-negative examples reduce to eight distinct legal-issuer transactions. "
             "Seven safe dates are integrated using predecessor and successor primary filings. These are "
             "legal end-of-day identities, not independently verified first trading sessions.", "",
             handoffs.to_markdown(index=False), "",
             "![Seven legal handoff corrections](figures/round2_legal_handoffs.png)", "",
             "**GORO remains unresolved at the trading boundary.** The July 17 legal merger is documented, "
             "but its succession filing, contemporaneous ticker branding and later retrospective listing "
             "statement disagree. No automatic transition or ticker gap is forced. Its stored "
             f"{goro_old} / {goro_new} snapshot boundary is not verified adjudication. "
             "[Document packet and conflict](ROUND2_REUSE_ADJUDICATION.md).", "",
             "The HTZ/CIK 1657853 exclusion, 30 October 2020 through 8 November 2021, now constrains "
             "the main identity reconstruction as well as the separate security layer. Exact and possible "
             "windows are clipped after CIK enrichment. Both scalar and batch queries abstain inside the "
             "gap, while other owners and alternative tickers remain unaffected. An earlier-cutoff edge "
             "found in review was corrected so the splitter cannot create a successor after its cutoff.", "",
             pd.DataFrame(probes).to_markdown(index=False), "",
             "## Measured ML improvement", "",
             "One registered block of 17 raw-name comparison features retains original numeric, legal-form, "
             "class and suffix information. The same learners, fixed thresholds, frozen pairs and 15 "
             "issuer-disjoint splits compare both representations. All 13 inspected diagnostic rows are "
             "excluded from every training fit for both. The primary comparison has 20,591 pairs.", "",
             primary[["feature_set", "model", "n", "errors", "precision", "recall", "f1", "avg_precision"]].round(5).to_markdown(index=False), "",
             "Boosting corrects 409 previous errors while introducing 124; logistic corrects 269 and "
             "introduces 110. Thus neither extension improves every pair. The versioned portable logistic "
             "research model is `data/release/name_model_raw_v2.json`; the production resolver keeps its "
             "existing rules. Scores remain uncalibrated. The 13 post-hoc cases are diagnostic, never an "
             "independent holdout or a basis for threshold selection.", "",
             "![Same-pair feature comparison](../data/experiments/round2_ml/feature_comparison.png)", "",
             "Cached OOF results are checked against pair values, labels, folds, feature schema, excluded "
             "training counts and hashes. The original fitting implementation is preserved; a validation-only "
             "amendment verifies unchanged training definitions. Saved-model inference rejects malformed "
             "schemas, array dimensions, nonfinite parameters and invalid scales. "
             "[Full evaluation and academic sources](RESULTS.md).", "",
             "## Validation and reproducibility", "",
             f"- Full suite: **{tests['tests'] - tests['failures'] - tests['errors'] - tests['skipped']:,} passed**, {tests['failures']} failures, {tests['errors']} errors, {tests['skipped']} skips.",
             f"- Rebuilt release gate: **{quality['errors']:,} invariant errors**, {quality['warnings']:,} warning occurrences. Warnings remain visible in [data quality](DATA_QUALITY.md).",
             "- Adjudication validator verifies all 40 raw-document/snapshot hashes and eight short primary excerpts.",
             "- Seven legal handoffs, both Hertz resolver paths and the frozen baseline hashes pass integration assertions.",
             "- Independent review reproduces all 9,995 source facts, checks all 12 raw-file hashes and 214 explicit raw action-date cells, and runs 300 multi-gap interval probes.",
             f"- Offline wheel build/install and all four public issuer/security API entry points pass outside the checkout; SHA-256 `{wheel['wheel_sha256']}`.",
             "- [Structured research journal](RESEARCH_JOURNAL.md) retains previous results, failed access and corrective decisions.", "",
             "Reproduce from the existing cached inputs:", "", "```powershell",
             "$env:TICKER_AFTERLIFE_PROGRESS='1'", "python scripts/build_release.py", "python scripts/build_security.py",
             "python scripts/build_universe.py", "python scripts/check_quality.py", "python scripts/evaluate_ml_round2.py",
             "python scripts/evaluate.py", "python scripts/evaluate_delistings.py", "python scripts/plot_security_history.py",
             "python scripts/source_diagnostics.py", "python scripts/write_status.py",
             "python scripts/validate_round2_reuse_adjudication.py", "python scripts/check_identity_gap_intervals.py",
             "python -m pytest -q --junitxml=data/validation/round2_pytest.xml",
             "python scripts/check_wheel_portability.py --output data/validation/round2/wheel_portability.json",
             "python scripts/summarize_round2.py", "```", "",
             "The acquisition and experiment caches are required for these exact comparisons. A full core "
             "rebuild is deliberately separate from document downloading. None of these results establishes "
             "a complete security master, information available in real time, or independent legal-identity accuracy.", ""]
    (config.ROOT / "docs/ROUND2_CONTINUATION_REVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"counts": counts, "net_new_symbols": len(new_symbols), "integrated_handoffs": len(rebuilt)}, indent=2))


if __name__ == "__main__":
    main()
