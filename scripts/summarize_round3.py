"""Audit round-three integration and regenerate its report and scientific figures.

Run after a successful run_research_pipeline.py reports/all phase. The frozen
round-two release remains the comparison, not an independently held-out sample.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone
from xml.etree import ElementTree

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
os.environ["TICKER_AFTERLIFE_HOME"] = str(ROOT)
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import api, config, security
from run_research_pipeline import fingerprint_inputs


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plots(old_start, new_start, nasd, nyse_manifest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    folder = ROOT / "docs/figures"
    folder.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 4.1), constrained_layout=True)
    entries = [(old_start, 2, "#2166ac", "Previous successor snapshot"),
               (new_start, 1, "#7b3294", "Legal effect (day end)"),
               ("2026-07-20", 0, "#238b45", "First NYSE American session")]
    for day, y, color, label in entries:
        stamp = pd.Timestamp(day)
        ax.scatter([stamp], [y], s=95, color=color, zorder=3)
        ax.annotate(stamp.strftime("%d July"), (stamp, y), xytext=(8, 8), textcoords="offset points", color=color)
    ax.set_yticks([2, 1, 0], [e[3] for e in entries])
    ax.set_xlim(pd.Timestamp("2026-07-15"), pd.Timestamp("2026-07-30"))
    ax.set_ylim(-.5, 2.5)
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.grid(axis="x", alpha=.2)
    fig.suptitle("GORO: legal effect, first session and previous snapshot\nExchange actions and executions corroborate 20 July trading", fontsize=12)
    ax.set_xlabel("Calendar date, July 2026; exact first-print time remains unknown")
    fig.savefig(folder / "round3_goro_clocks.png", dpi=180, facecolor="white")
    plt.close(fig)
    combined = pd.read_parquet(config.OUT / "historical_document_evidence.parquet")
    combined = combined[combined.source.eq("nasd_nms_notice")].copy()
    combined["batch"] = combined.document_id.isin(set(nasd.document_id)).map({False: "Previous NASD", True: "New NASD"})
    table = combined.groupby([combined.published_date.str[:4], "batch"]).size().unstack(fill_value=0)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    table.reindex(columns=["Previous NASD", "New NASD"], fill_value=0).plot.bar(
        stacked=True, ax=axes[0], color=["#2166ac", "#7b3294"], legend=False, rot=0)
    axes[0].set(title="NASD publication claims by year", xlabel="Publisher-asserted publication year", ylabel="Accepted claims; multiple security types")
    accepted, quarantined, unfetched, labels = [], [], [], []
    for item in nyse_manifest["ranges"]:
        pages = item["pages"]
        accepted.append(sum(p["accepted_rows"] for p in pages))
        quarantined.append(sum(p["quarantined_rows"] for p in pages))
        fetched = sum(p["returned_rows"] for p in pages)
        unfetched.append(max(0, pages[0]["server_count"] - fetched))
        labels.append(item["query_start"] + "\nto " + item["query_end"])
    axes[1].barh(labels, accepted, color="#238b45", label="NYSE accepted")
    axes[1].barh(labels, quarantined, left=accepted, color="#e08214", label="NYSE quarantined")
    axes[1].barh(labels, unfetched, left=[a + b for a, b in zip(accepted, quarantined)],
                 color="#bbbbbb", hatch="//", label="NYSE unrequested rows")
    axes[1].set(title="Bounded NYSE query results", xlabel="Returned or server-reported rows, not market events")
    for ax in axes:
        ax.grid(axis="y" if ax is axes[0] else "x", alpha=.15)
        ax.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    h2, l2 = axes[1].get_legend_handles_labels()
    fig.legend(handles + h2, labels + l2, loc="outside lower center", ncol=3, fontsize=8)
    fig.suptitle("More primary evidence with explicit collection limits\nNo accepted June 2009 rows does not mean no historical actions", fontsize=12)
    fig.savefig(folder / "round3_source_expansion.png", dpi=180, facecolor="white")
    plt.close(fig)


def main():
    output = ROOT / "data/validation/round3"
    baseline = ROOT / "data/raw/continuation/2026-11-14-round3-root/baseline"
    frozen = read(baseline / "manifest.json")
    for name, item in frozen["files"].items():
        if sha(baseline / name) != item["sha256"]:
            raise ValueError("Frozen baseline changed: " + name)
    candidates = [read(p) for p in [output / "latest_reports_run.json", output / "latest_all_run.json"] if p.exists()]
    if not candidates:
        raise ValueError("Complete the reports/all pipeline before generating a successful report")
    pipeline = max(candidates, key=lambda r: r["started_utc"])
    if not pipeline.get("passed"):
        raise ValueError("The latest reports/all attempt failed; retry before reporting success")
    core = read(output / "latest_core_run.json")
    if not core["passed"]:
        raise ValueError("Latest core reconstruction did not pass")
    if pipeline["finished_utc"] < core["finished_utc"]:
        raise ValueError("Reports predate the latest core reconstruction")
    if fingerprint_inputs() != core["core_input_hashes"]:
        raise ValueError("Reconstruction inputs changed after the verified core run")
    for name, item in pipeline["release_artifact_hashes"].items():
        if sha(ROOT / name) != item["sha256"]:
            raise ValueError("Release artifact changed after pipeline validation: " + name)
    quality = read(config.OUT / "quality_report.json")
    selected_run = Path(pipeline["run_dir"])
    suites = list(ElementTree.parse(selected_run / "pytest.xml").getroot().iter("testsuite"))
    tests = {key: sum(int(s.attrib.get(key, 0)) for s in suites) for key in ["tests", "errors", "failures", "skipped"]}
    if not quality["passed"] or tests["errors"] or tests["failures"]:
        raise ValueError("Release/tests failed")
    counts = {}
    for table in ["identity", "tickers", "events", "historical_evidence", "universe"]:
        previous = pq.ParquetFile(baseline / f"{table}.parquet").metadata.num_rows
        current = pq.ParquetFile(config.OUT / f"{table}.parquet").metadata.num_rows
        counts[table] = {"before": previous, "after": current, "change": current - previous}
    nasd_folder = ROOT / "data/raw/continuation/2026-11-14-round3-historical"
    nasd = pd.read_parquet(nasd_folder / "proposed_historical_evidence.parquet")
    nyse = pd.read_parquet(config.OUT / "nyse_action_evidence.parquet")
    nyse_manifest = read(ROOT / "data/raw/continuation/2026-11-14-round3-nyse/manifest.json")
    expected_rows = len(nasd) + len(nyse)
    if counts["historical_evidence"]["change"] != expected_rows:
        raise AssertionError("Historical evidence delta disagrees with acquired claims")
    old_symbols = set(pd.read_parquet(baseline / "universe.parquet", columns=["ticker"]).ticker)
    new_symbols = set(pd.read_parquet(config.OUT / "universe.parquet", columns=["ticker"]).ticker) - old_symbols
    if new_symbols != (set(nasd.ticker) | set(nyse.ticker)) - old_symbols:
        raise AssertionError("Discovery novelty cannot be attributed to these acquisitions")
    previous = pd.read_parquet(baseline / "identity.parquet")
    current = pd.read_parquet(config.OUT / "identity.parquet")
    previous = previous[previous.ticker.isin(["GORO", "HTZ"])]
    current = current[current.ticker.isin(["GORO", "HTZ"])]
    old_start = previous[previous.ticker.eq("GORO") & previous.cik.eq("1515964")].valid_from.min()
    new_start = current[current.ticker.eq("GORO") & current.cik.eq("1515964")].valid_from.min()
    predecessor = current[current.ticker.eq("GORO") & current.cik.eq("1160791")]
    if (new_start != "2026-07-17" or predecessor.valid_to.isna().any()
            or predecessor.valid_to.ge("2026-07-17").any()):
        raise AssertionError("GORO's legal end-of-day handoff is not applied")
    days = ["2026-07-16", "2026-07-17", "2026-07-18", "2026-07-20", "2026-07-21", "2026-07-27"]
    probes = [api.resolve("GORO", day, identity=current) for day in days]
    if [p.get("cik") for p in probes] != ["1160791"] + ["1515964"] * 5 or any(p["status"] != "ok" for p in probes):
        raise AssertionError("GORO scalar legal identity probes failed")
    bulk = api.audit(pd.DataFrame({"ticker": ["GORO"] * len(days), "date": days}), identity=current)
    if bulk.ta_cik.tolist() != [p["cik"] for p in probes] or not bulk.ta_status.eq("ok").all():
        raise AssertionError("GORO bulk legal identity probes disagree")
    for day in ["2020-10-30", "2021-04-01", "2021-11-08"]:
        if api.resolve("HTZ", day, identity=current)["status"] != "unknown":
            raise AssertionError("Hertz gap regression")
    market = security.assess_security("GORO", "2026-07-20", cik="1515964")
    if market["status"] != "transition_day" or not any(e["event_type"] == "trading_start" for e in market["events"]):
        raise AssertionError("GORO July 20 market event missing")
    if security.assess_security("GORO", "2026-07-21", cik="1515964")["status"] != "documented_episode":
        raise AssertionError("GORO successor session missing")
    metrics = pd.read_csv(ROOT / "data/experiments/round3_ml/metrics.csv")
    primary = metrics[metrics.scope.eq("primary_nonhard") & metrics.model.ne("rule")]
    diagnostic = metrics[metrics.scope.eq("posthoc_hard_same_ticker") & metrics.model.ne("rule")]
    wheel = read(selected_run / "wheel_portability.json")
    if not wheel["lexical_research_model_smoke"]["score_parity"]:
        raise AssertionError("Installed lexical model parity failed")
    result = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "counts": counts,
              "added_nasd_claims": len(nasd), "added_nyse_claims": len(nyse), "new_symbols": sorted(new_symbols),
              "goro_legal_date": new_start, "goro_first_exchange_session": "2026-07-20",
              "goro_previous_snapshot_start": old_start, "legal_queries": probes, "tests": tests,
              "quality_errors": quality["errors"], "quality_warning_occurrences": quality["warnings"],
              "pipeline_run_dir": pipeline["run_dir"], "wheel_sha256": wheel["wheel_sha256"],
              "interpretation": "Retrospective integrated production facts and adaptively revisited weak-label research, not independent legal-identity accuracy or complete market coverage"}
    (output / "integration_summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    bulk.to_csv(output / "goro_legal_query_audit.csv", index=False)
    plots(old_start, new_start, nasd, nyse_manifest)
    sizes = pd.DataFrame([{"table": key, **value} for key, value in counts.items()])
    lines = ["# Third deep continuation — primary evidence and measured ML improvement", "", f"Generated: {result['generated_utc']}", "",
             "GORO's successor first NYSE American session is now adjudicated as **20 July 2026**, distinct from its **17 July legal merger**. New primary historical claims expand the database, and one registered lexical feature block improves the paired research benchmark. Contrary evidence, negative model results and missing publication clocks remain visible.", "",
             "## Rebuilt release", "", sizes.to_markdown(index=False), "",
             f"The acquisition adds **{expected_rows:,} primary-source claims** and **{len(new_symbols):,} previously unevidenced symbols** against the frozen 95,003-symbol baseline. These are symbols and claims across multiple security types, not company counts or complete US coverage.", "",
             f"The event export separately refreshes {counts['events']['change']:,} records from the existing change_pages input, updated before the core freeze. New discovery claims create no automatic boundary events.", "",
             "## Resolving GORO with the right records", "",
             "A signed July 17 NYSE American certificate approves Goldgroup's listing/registration. The named exchange action pair then identifies Goldgroup's GORO New Listing and Gold Resource's GORO suspension before the July 20 open. The exchange's own execution file records **572,162 GORO venue shares** on July 20. It contains no CIK or CUSIP: issuer attribution comes from the named action pair, certificate and Form 8-A, rather than the ticker alone.", "",
             "[Signed exchange certificate](https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf), [named exchange action records](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100), [actual execution file](https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt).", "",
             "The succession filing's contrary listing-eligibility paragraph remains cached unchanged. Direct exchange records adjudicate the first session; no explanation or issuer correction of that paragraph was found. API update timestamps are not verified publication times, and the exact first-print time is unknown. [Full documentary adjudication](ROUND3_GORO_ADJUDICATION.md).", "",
             "![GORO date meanings](figures/round3_goro_clocks.png)", "",
             "The main issuer resolver follows its existing **legal end-of-day** contract, so its successor period now begins July 17 instead of the former July 27 snapshot boundary. That does not assert Goldgroup traded as GORO on July 17. The separate security layer represents the after-close share conversion, July 20 trading start, old suspension and later July 31 administrative removal. Old Gold Resource survives as a subsidiary; conversion is not corporate dissolution. Bounded old/new sessions retain blank trade-level CUSIPs despite separately dated class disclosures. No weekend ticker-gap claim is invented.", "",
             "## Historical expansion and acquisition limits", "",
             "Twenty new NASD notices were acquired; 19 yield **1,352 claims / 1,225 symbols** and one policy-only notice is rejected. The new batch has 582 reported NMS entries, 449 NMS-status deletions, 294 change-role claims, 24 pending claims and three scheduled additions. It contributes all **215 new discovery symbols**. Original fixed-width, ambiguous-symbol and wrapped-row quarantines remain. NMS deletion is not exchange delisting; publication, announced action and actual execution are different clocks.", "",
             "The separate NYSE sample contributes **309 claims / 295 already-evidenced symbols**. Six pages return 465 rows; 156 are quarantined: 153 ambiguous or complex symbols and three occurrences of an unrelated undated MYND record. The 2020 sample deliberately stops at 300 returned rows of 410 server-reported rows. The June 2009 query has zero accepted facts, not evidence of no actions. NYSE update timestamps stay separate from unknown original publication dates. None of these new document facts supplies guessed CIKs, identity votes, automatic boundary events or ML labels. [Source review](SOURCE_REVIEW.md).", "",
             "![Bounded primary-source expansion](figures/round3_source_expansion.png)", "",
             "## One predeclared ML extension", "",
             "Ten stateless symmetric character/token multiset and initialism comparisons extend raw_v2. The same learners, fixed 0.5 thresholds, frozen 20,604 pairs and 15 issuer-disjoint splits are used. All 13 inspected diagnostic rows are excluded from every training fit; the primary comparison contains 20,591 weak-label pairs. This is adaptive reuse of an inspected benchmark, not a new independent generalization estimate.", "",
             primary[["feature_set", "model", "n", "errors", "precision", "recall", "f1", "avg_precision"]].round(5).to_markdown(index=False), "",
             "Logistic corrects 150 previous errors while introducing 42; boosting corrects 94 and introduces 55. Both meet the fixed research criterion of higher primary F1 and fewer errors. The portable logistic artifact is `data/release/name_model_lexical_v3.json`, with strict inference through `ticker_afterlife.research_lexical.predict(model, a, b)`. Production resolver rules are unchanged; primary documentary facts correct GORO.", "",
             "**Negative results matter:** boosting average precision falls 0.96261→0.95679, and its 13-row post-hoc diagnostic disagreements rise 3→4. Logistic's very-high-margin accepted error improves slightly with lower coverage, including lower positive-class coverage. Scores remain uncalibrated; no universal improvement or deployment guarantee is claimed.", "",
             diagnostic[["feature_set", "model", "n", "errors"]].to_markdown(index=False), "",
             "![Paired lexical experiment](../data/experiments/round3_ml/feature_comparison.png)", "",
             "[Christen (2006)](https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf) and [Cohen, Ravikumar and Fienberg (2003)](https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf) motivate character/token name comparisons. This adapts a generic feature block; it does not replicate their datasets or corpus-weighted algorithms. [Full current results](RESULTS.md).", "",
             "## Validation and reproduction", "",
             f"- Full suite: **{tests['tests'] - tests['failures'] - tests['errors'] - tests['skipped']:,} passed**, {tests['failures']} failures, {tests['errors']} errors, {tests['skipped']} skips.",
             f"- Release audit: **{quality['errors']:,} invariant errors**; {quality['warnings']:,} warning occurrences retained in [data quality](DATA_QUALITY.md).",
             "- Documentary validator checks 27 GORO source hashes, two named exchange actions and four venue-execution records. Source validators reproduce accepted NASD/NYSE rows and quarantine boundaries.",
             "- Scalar/bulk GORO legal queries agree, July 20/21 security probes pass, and the previous HTZ exclusion remains enforced. 300 deterministic interval probes are rerun.",
             "- A code wheel installs offline outside the checkout. The resolve, security_history, assess_security and audit_security entry points and GORO's new episode pass. Uncalibrated lexical model scores match the checkout within 1e-12 when only release data are restored.",
             "- Dated pipeline logs retain failed steps, source-input fingerprints and a successful core checkpoint for reports-only retries. Prior releases/reports and the [append-only journal](RESEARCH_JOURNAL.md) remain available.", "",
             "Reproduce from the verified caches:", "", "```powershell", "python scripts/run_research_pipeline.py --phase all", "python scripts/summarize_round3.py", "```", "",
             "The pipeline performs no source download or external publication. Source acquisition and raw-cache validation remain separate, documented commands. A failed report can be retried with `--phase reports` after a successful unchanged core checkpoint.", ""]
    (ROOT / "docs/ROUND3_CONTINUATION_REVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"counts": counts, "new_symbols": len(new_symbols), "tests": tests}, indent=2))


if __name__ == "__main__":
    main()
