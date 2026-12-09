"""Verify the round-four release and render its source/locked-test comparison.

Consumes completed saved evaluations only; never fits, selects, decrypts or scores.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from xml.etree import ElementTree

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
os.environ["TICKER_AFTERLIFE_HOME"] = str(ROOT)
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import api, config, security, research_unseen
from run_research_pipeline import fingerprint_inputs

STAGE = ROOT / "data/experiments/round4_unseen"
OUTPUT = ROOT / "data/validation/round4"
REMEDIATION = ROOT / "data/experiments/round4_remediation"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def completed_evaluation():
    """Check the saved decision chronology and hashes without opening test keys."""
    decision_path = STAGE / "chosen_policy_decision.json"
    decision = read(decision_path)
    protocol_path = STAGE / "evaluation_protocol.json"
    protocol = read(protocol_path)
    started = read(STAGE / "final_unseal_started.json")
    completed = read(STAGE / "final_unseal_completed.json")
    summary = read(STAGE / "summary.json")
    decision_hash = sha(decision_path)
    if not (protocol["registered_utc"] <= decision["frozen_utc"] <= started["unsealed_utc"] <= completed["completed_utc"]):
        raise ValueError("Registration/decision/test chronology is inconsistent")
    if (decision["protocol_sha256"] != sha(protocol_path)
            or any(item["decision_sha256"] != decision_hash for item in (started, completed, summary))
            or completed["no_refit_or_policy_revision"] is not True
            or summary["final_test_present"] is not True):
        raise ValueError("The completed final test does not match the frozen decision")
    for name, expected in read(STAGE / "score_artifact_manifest.json")["files"].items():
        if sha(STAGE / name) != expected:
            raise ValueError("Saved score artifact changed: " + name)
    for name, expected in protocol["protocol"]["implementation_hashes"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("Registered evaluation implementation changed: " + name)
    for name, expected in decision["frozen_model_hashes"].items():
        if sha(STAGE / "pool_historical_stock/frozen_models" / name) != expected:
            raise ValueError("Frozen model changed: " + name)
    for name, expected in [("primary_cohort/cohort_manifest.json", decision["primary_manifest_sha256"]),
                           ("weak_probe_manifest.json", decision["weak_manifest_sha256"])]:
        if sha(STAGE / name) != expected:
            raise ValueError("Frozen cohort changed: " + name)
    metrics = pd.read_csv(STAGE / "unseen_metrics.csv")
    recorded = pd.DataFrame(summary["results"])
    pd.testing.assert_frame_equal(metrics, recorded, check_dtype=False, check_exact=False, atol=1e-12, rtol=1e-12)
    secondary_recorded = pd.DataFrame(summary.get("secondary_results", []))
    if len(secondary_recorded):
        secondary_csv = pd.read_csv(STAGE / "secondary_unseen_metrics.csv")
        pd.testing.assert_frame_equal(secondary_csv, secondary_recorded, check_dtype=False, check_exact=False, atol=1e-12, rtol=1e-12)
    final = metrics[metrics.partition.eq("final_test")]
    if (len(final) != 6 or final[["cohort", "method"]].duplicated().any()
            or set(zip(final.cohort, final.method)) != {(c, m) for c in ("primary", "weak") for m in ("raw_v2", "lexical_v3", "chosen_policy")}):
        raise ValueError("Final results do not include both cohorts and all fixed methods")
    return summary, decision, final


def completed_remediation():
    """Verify the second, disjoint assessment without fitting or scoring."""
    summary = read(REMEDIATION / "summary.json")
    completed = read(REMEDIATION / "final_unseal_completed.json")
    artifact_path = REMEDIATION / "artifact_manifest.json"
    artifact = read(artifact_path)
    if (summary["final_test_present"] is not True
            or completed["no_post_test_refit_or_selection"] is not True
            or completed["artifact_manifest_sha256"] != sha(artifact_path)):
        raise ValueError("The separate remediation assessment is incomplete or changed")
    for name, expected in artifact["artifacts"].items():
        if sha(REMEDIATION / name) != expected:
            raise ValueError("Remediation artifact changed: " + name)
    for name, expected in artifact["figure"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("Remediation figure changed: " + name)
    for filename, field in [("evaluation_protocol.json", "protocol_sha256"),
                            ("candidate_freeze.json", "candidate_freeze_sha256"),
                            ("name_model_lexical_v3_weakdev_v1.json", "model_sha256"),
                            ("fresh_cohort_manifest.json", "fresh_cohort_manifest_sha256")]:
        if sha(REMEDIATION / filename) != completed[field]:
            raise ValueError("Remediation freeze/hash mismatch: " + filename)
    if (summary["protocol_sha256"] != completed["protocol_sha256"]
            or summary["candidate_freeze_sha256"] != completed["candidate_freeze_sha256"]
            or summary["fresh_test"]["manifest_sha256"] != completed["fresh_cohort_manifest_sha256"]):
        raise ValueError("Remediation summary refers to another frozen assessment")
    metrics = pd.read_csv(REMEDIATION / "metrics.csv")
    pd.testing.assert_frame_equal(metrics, pd.DataFrame(summary["results"]), check_dtype=False,
                                  check_exact=False, atol=1e-12, rtol=1e-12)
    if len(metrics) != 3 or set(metrics.method) != {"raw_v2", "lexical_v3", "lexical_v3_weakdev_v1"}:
        raise ValueError("Expected exactly two frozen baselines and one revised candidate")
    by_method = metrics.set_index("method")
    candidate, raw, lexical = (by_method.loc[name] for name in ("lexical_v3_weakdev_v1", "raw_v2", "lexical_v3"))
    passed = bool(candidate.errors < raw.errors and candidate.errors < lexical.errors and candidate.recall >= lexical.recall)
    if passed != summary["criterion"]["passed"]:
        raise ValueError("The reported remediation criterion differs from saved metrics")
    if (summary["training"]["pairs"] != 444 or summary["training"]["units"] != 200
            or summary["training"]["sha256"] != sha(STAGE / "weak_development.parquet")):
        raise ValueError("Candidate training does not match the authorized development data")
    return summary, metrics


def remediation_publication_report(summary, metrics):
    """Derive the readable experiment report from verified immutable outputs."""
    kinds = pd.read_csv(REMEDIATION / "by_kind.csv")
    paired = pd.DataFrame([
        {"baseline": name, "error_change_pp": 100*values["point"],
         "lower_pp": 100*values["lower"], "upper_pp": 100*values["upper"]}
        for name, values in summary["paired_intervals"]["candidate_minus_baseline_error_rate"].items()])
    lines = ["# Development-only adaptation on a fresh unseen-filer cohort", "",
             "This publication report is generated from the hash-verified saved assessment. It adds no fitting, prediction, decryption or selection. The registered scorer, original figure and original failed first test remain unchanged.", "",
             "## Question and frozen method", "",
             "The first unseen-filer test exposed poor substantial-rename recall. One separate follow-up tests whether adapting the same 38 lexical features to historical current/former-name associations improves matching. Its hypothesis was informed by that first result; it is not presented as the first study's original preregistration.", "",
             "Training is limited to 444 frozen weak-development pairs in 200 connected units (200 positive, 244 negative). StandardScaler is fitted only on those training features. L2 logistic regression uses C=1, lbfgs, max_iter=2000 and random_state=0. The threshold stays 0.5. No primary, secondary or original final-test row enters training. No feature, model, hyperparameter or threshold grid is used.", "",
             "The independent sampler froze 433 fresh pairs in 200 connected units: 200 current/former-name positives, 200 hash-random distinct-filer negatives and 33 available first-token negatives. Every earlier weak development/test component and known alias, the original benchmark closure and the entire 512-component primary reservation are excluded. Endpoint filers number 433; this does not establish 433 independent ultimate business families.", "",
             "The candidate, protocol, numerical environment and cohort hashes were fixed before one authorized unseal. A pre-fit lost encryption-key capture was preserved and recovered against the exact original plaintext digest; no row was resampled or scored during recovery. The one-candidate experiment stops after this assessment, regardless of result.", "",
             "## Fresh results", "",
             metrics.round(6).to_markdown(index=False), "",
             "The criterion required strictly fewer errors than both frozen baselines and positive recall no lower than old lexical_v3. It **passes**: 125 errors versus 148 raw and 160 lexical; F1 improves from 0.34959 to 0.65374 against lexical. All models decide every pair, so this gain does not come from rejecting difficult observations.", "",
             "**The false-match cost is material.** Against old lexical, missed matches fall 157→82 and recall rises 0.215→0.590, but false matches rise 3→43 and precision falls 0.93478→0.73292. A financial-data application may place a much greater cost on merging unrelated firms. The result does not establish safer issuer decisions or justify automatic deployment.", "",
             "![Fresh error counts and precision/recall tradeoff](../../../docs/figures/round4_remediation_comparison.png)", "",
             "## Case types and paired uncertainty", "",
             kinds[["kind", "method", "pairs", "errors", "fp", "fn"]].to_markdown(index=False), "",
             "The extra false matches are concentrated in random negatives: 40 versus 2 for lexical, while near-negative false matches rise 1→3. Rename misses fall 157→82. Single-class strata are described with confusion counts rather than interpreted through absent-class F1 or ROC-AUC.", "",
             "Descriptive paired 95% unit-bootstrap intervals for candidate-minus-baseline error, in percentage points:", "",
             paired.round(4).to_markdown(index=False), "",
             "All pairs within each connected sampling unit are resampled together (1,000 draws, seed 20261114). These intervals describe this purposeful weak-label sample; they are not population legal-identity guarantees. The observed signs and magnitude do not remove source dependence, label noise or uncertain ultimate-parent links.", "",
             "## Reproduction and scope", "",
             "Labels are cached SEC current/former-name filer associations. Historical stock status is candidate metadata, not a new filing-adjudicated stock universe. A continuing CIK/name association does not prove unchanged business, security, exact legal effect or when an investor knew the information. Scores remain uncalibrated, and sampled prevalence is not deployment prevalence.", "",
             "The separate first test still has nine lexical errors in ten small primary pairs and an infeasible review-policy experiment. Its source-backed failures remain in the [full continuation report](../../../docs/ROUND4_CONTINUATION_REVIEW.md). The [exploratory overlap comparison](../../../docs/ROUND4_TRAINING_DOMAIN_SHIFT.md) uses only old data and known development, and does not prove error causation.", "",
             "The distinct research artifact is `name_model_lexical_v3_weakdev_v1.json`; portable inference uses `ticker_afterlife.research_remediation.predict`. Training-only portable score parity is within 3.33e-16. Production issuer rules and original model artifacts are not automatically replaced.", "",
             "```powershell", "python scripts/evaluate_ml_remediation_round4.py --phase replay",
             "python scripts/run_research_pipeline.py --research-round 4 --phase reports",
             "python scripts/summarize_round4.py", "```", "",
             "Replay verifies saved artifacts and never fits, predicts real test rows or decrypts again. The main report generator produces this publication report separately from the immutable assessment. New candidates require a new protocol and fresh companies. [Method and academic background](../../../docs/METHOD.md).", ""]
    (REMEDIATION / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def plot_sources(nasd, nyse_manifest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    combined = pd.read_parquet(config.OUT / "historical_document_evidence.parquet")
    combined = combined[combined.source.eq("nasd_nms_notice")].copy()
    combined["batch"] = combined.document_id.isin(set(nasd.document_id)).map({False: "Previous NASD", True: "Round-four NASD"})
    table = combined.groupby([combined.published_date.str[:4], "batch"]).size().unstack(fill_value=0)
    figure, axes = plt.subplots(1, 2, figsize=(12, 5.2), constrained_layout=True)
    table.reindex(columns=["Previous NASD", "Round-four NASD"], fill_value=0).plot.bar(
        stacked=True, ax=axes[0], color=["#2166ac", "#7b3294"], legend=False, rot=0)
    axes[0].set(title="Primary NASD claims by publication year", xlabel="Publisher-asserted year", ylabel="Claims across multiple security types")
    totals = table.sum(axis=1)
    axes[0].set_ylim(0, totals.max() * 1.12)
    for position, total in enumerate(totals):
        axes[0].text(position, total + 6, str(total), ha="center", fontsize=8)
    accepted, quarantine, remainder, labels = [], [], [], []
    for item in nyse_manifest["ranges"]:
        pages = item["pages"]
        accepted.append(sum(page["accepted_rows"] for page in pages))
        quarantine.append(sum(page["quarantined_rows"] for page in pages))
        remainder.append(max(0, pages[0]["server_count"] - sum(page["returned_rows"] for page in pages)))
        labels.append(item["query_start"] + "\nto " + item["query_end"])
    axes[1].barh(labels, accepted, color="#238b45", label="NYSE accepted")
    axes[1].barh(labels, quarantine, left=accepted, color="#e08214", label="NYSE quarantined")
    axes[1].barh(labels, remainder, left=[a+b for a, b in zip(accepted, quarantine)], color="#bbbbbb", hatch="//", label="Server-reported remainder")
    axes[1].set_xlim(0, max(a+b+c for a, b, c in zip(accepted, quarantine, remainder)) * 1.12)
    for position, (a, q) in enumerate(zip(accepted, quarantine)):
        if a:
            axes[1].text(a / 2, position, str(a), ha="center", va="center", color="white", fontsize=9)
            axes[1].text(a + q / 2, position, str(q), ha="center", va="center", fontsize=9)
        else:
            axes[1].text(5, position, "0 accepted / 1 quarantined", va="center", fontsize=9)
    axes[1].set(title="Bounded NYSE responses", xlabel="Response rows; not distinct market events")
    for ax in axes:
        ax.grid(axis="y" if ax is axes[0] else "x", alpha=.15)
        ax.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    other_handles, other_labels = axes[1].get_legend_handles_labels()
    figure.legend(handles + other_handles, labels + other_labels, loc="outside lower center", ncol=3, fontsize=8)
    figure.suptitle("Historical evidence expanded with publication and action dates kept separate\nAll five bounded 2020 response pages obtained; complete market history remains unverified", fontsize=12)
    folder = ROOT / "docs/figures"
    folder.mkdir(exist_ok=True)
    figure.savefig(folder / "round4_source_expansion.png", dpi=180, facecolor="white")
    plt.close(figure)


def plot_first_unseen_test(final, secondary):
    """Publication figure; leaves the registered scorer and its output intact."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    intervals = read(STAGE / "connected_unit_intervals.json")
    figure, axes = plt.subplots(1, 3, figsize=(12, 4.7), constrained_layout=True, sharey=True)
    sections = [("primary", "Screened primary", final[final.cohort.eq("primary")]),
                ("weak", "Weak-label filer names", final[final.cohort.eq("weak")]),
                ("secondary_parent_linked", "Secondary: negative-only", secondary)]
    for ax, (cohort, title, frame) in zip(axes, sections):
        for position, (model, color) in enumerate((("raw_v2", "#2166ac"), ("lexical_v3", "#7b3294"))):
            rows = frame[frame.method.eq(model)] if len(frame) else pd.DataFrame()
            if rows.empty or not rows.iloc[0].pairs:
                ax.text(.5, .5, "Unavailable", transform=ax.transAxes, ha="center")
                continue
            item = rows.iloc[0]
            ax.bar(position, item.forced_decision_error, width=.55, color=color)
            ci = intervals.get(f"final_test:{cohort}:{model}", {}).get("intervals", {}).get("accepted_error")
            if ci and item.connected_units >= 10:
                ax.errorbar(position, item.forced_decision_error,
                            yerr=[[max(0, item.forced_decision_error-ci["lower"])],
                                  [max(0, ci["upper"]-item.forced_decision_error)]],
                            color="black", capsize=4, linewidth=1)
            ax.text(position, min(1.05, item.forced_decision_error+.055),
                    f"{int(item.forced_decision_errors)}/{int(item.pairs)}", ha="center", fontsize=10)
        baseline = frame[frame.method.eq("lexical_v3")] if len(frame) else pd.DataFrame()
        size = (f"{int(baseline.iloc[0].pairs)} pairs / {int(baseline.iloc[0].connected_units)} units"
                if len(baseline) else "No eligible rows")
        ax.set(title=title + "\n" + size, ylim=(0, 1.13), xticks=[0, 1], xticklabels=["Raw v2", "Lexical v3"])
        ax.grid(axis="y", alpha=.15)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    axes[0].set_ylabel("Observed forced-decision error fraction")
    figure.suptitle("First unseen test: historical name changes expose weak points\nNo abstention policy selected; both frozen models decide every pair", fontsize=12)
    figure.supxlabel("Counts above bars are wrong/all pairs. Unit-bootstrap intervals shown only where at least 10 units exist.\nSelected primary/secondary cases and weak labels do not establish population legal accuracy.", fontsize=9)
    figure.savefig(ROOT / "docs/figures/round4_first_unseen_test.png", dpi=180, facecolor="white")
    plt.close(figure)


def plot_remediation_publication(metrics):
    """Show the gain and false-match cost without altering the bound figure."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    import numpy as np

    methods = ["raw_v2", "lexical_v3", "lexical_v3_weakdev_v1"]
    table = metrics.set_index("method").loc[methods]
    names = ["Frozen raw", "Frozen lexical", "Adapted lexical"]
    positions = np.arange(3)
    figure, axes = plt.subplots(1, 2, figsize=(12, 5.3), constrained_layout=True)
    axes[0].bar(positions, table.fn, color="#e6ab02", label="Missed matches")
    axes[0].bar(positions, table.fp, bottom=table.fn, color="#d73027", label="False matches")
    for position, row in enumerate(table.itertuples()):
        axes[0].text(position, row.errors+5, f"{int(row.errors)}/{int(row.pairs)}", ha="center", fontsize=10)
    axes[0].set(title="Fewer mistakes, with a different mix", ylabel="Wrong pairs out of 433", ylim=(0, 225),
                xticks=positions, xticklabels=names)
    axes[0].legend(loc="upper right", fontsize=9)
    width = .32
    first = axes[1].bar(positions-width/2, table.precision, width, color="#2166ac", label="Precision")
    second = axes[1].bar(positions+width/2, table.recall, width, color="#238b45", label="Positive recall")
    for bars in (first, second):
        axes[1].bar_label(bars, labels=[f"{bar.get_height():.1%}" for bar in bars], padding=4, fontsize=9)
    axes[1].set(title="Recovering renames increases false matches", ylabel="Fraction on this selected weak-label test",
                ylim=(0, 1.25), xticks=positions, xticklabels=names)
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1].set_yticks(np.arange(0, 1.01, .2))
    axes[1].legend(loc="upper right", fontsize=9)
    for ax in axes:
        ax.grid(axis="y", alpha=.15)
        ax.set_axisbelow(True)
    figure.suptitle("Development-only adaptation: a fresh 433-pair / 200-unit test\nOne fixed candidate; all prior evaluation companies and aliases excluded", fontsize=12)
    figure.supxlabel("False matches: 4 raw / 3 lexical / 43 adapted. Missed matches: 144 / 157 / 82.\nWeak SEC name associations; no population legal-identity or deployment guarantee.", fontsize=9)
    figure.savefig(ROOT / "docs/figures/round4_remediation_comparison.png", dpi=180, facecolor="white")
    plt.close(figure)


def main():
    baseline = ROOT / "data/raw/continuation/2026-11-14-round4-root/baseline"
    for name, item in read(baseline / "manifest.json")["files"].items():
        if sha(baseline / name) != item["sha256"]:
            raise ValueError("Frozen baseline changed: " + name)
    candidates = [read(path) for path in (OUTPUT / "latest_reports_run.json", OUTPUT / "latest_all_run.json") if path.exists()]
    if not candidates:
        raise ValueError("Complete the round-four reports/all pipeline first")
    pipeline = max(candidates, key=lambda item: item["started_utc"])
    core = read(OUTPUT / "latest_core_run.json")
    if not pipeline["passed"] or not core["passed"] or pipeline["finished_utc"] < core["finished_utc"]:
        raise ValueError("Reports must pass after the latest successful core rebuild")
    if pipeline.get("research_round") != 4 or core.get("research_round") != 4:
        raise ValueError("The selected pipeline/checkpoint must belong to round four")
    if not any(step["name"] == "unseen_companies" and step.get("exit_code") == 0 for step in pipeline["steps"]):
        raise ValueError("The selected pipeline did not replay the completed unseen-company evaluation")
    if not any(step["name"] == "primary_source_validation" and step.get("exit_code") == 0 for step in pipeline["steps"]):
        raise ValueError("The selected pipeline did not revalidate the primary documentary cache")
    if not any(step["name"] == "remediation" and step.get("exit_code") == 0 for step in pipeline["steps"]):
        raise ValueError("The selected pipeline did not replay the separate remediation assessment")
    if fingerprint_inputs() != core["core_input_hashes"]:
        raise ValueError("Reconstruction inputs changed after the successful core freeze")
    for name, item in pipeline["release_artifact_hashes"].items():
        if sha(ROOT / name) != item["sha256"]:
            raise ValueError("Release artifact changed after pipeline verification: " + name)
    selected_run = Path(pipeline["run_dir"])
    suites = list(ElementTree.parse(selected_run / "pytest.xml").getroot().iter("testsuite"))
    tests = {key: sum(int(suite.attrib.get(key, 0)) for suite in suites) for key in ("tests", "errors", "failures", "skipped")}
    quality = read(config.OUT / "quality_report.json")
    wheel = read(selected_run / "wheel_portability.json")
    if (tests["errors"] or tests["failures"] or not quality["passed"]
            or not wheel["lexical_research_model_smoke"]["score_parity"]
            or not wheel.get("unseen_research_policy_smoke", {}).get("score_and_decision_parity")
            or not wheel.get("remediation_research_model_smoke", {}).get("score_parity")):
        raise ValueError("Test, release-invariant or installed-wheel validation failed")
    summary, decision, final = completed_evaluation()
    remediation, remediation_metrics = completed_remediation()
    plot_remediation_publication(remediation_metrics)
    remediation_publication_report(remediation, remediation_metrics)
    fresh_validation = read(selected_run / "fresh_source_validation.json")
    if (not fresh_validation.get("passed", fresh_validation.get("status") == "PASS")
            or fresh_validation["manifest_sha256"] != remediation["fresh_test"]["manifest_sha256"]):
        raise ValueError("The selected run did not validate released fresh-test exclusions")
    primary_validation = read(selected_run / "primary_source_validation.json")
    if (not primary_validation["passed"] or primary_validation["manifest_sha256"] != decision["primary_manifest_sha256"]
            or primary_validation["locked_test"] is None):
        raise ValueError("The released primary-test evidence was not validated")
    counts = {}
    for table in ("identity", "tickers", "events", "historical_evidence", "universe"):
        before = pq.ParquetFile(baseline / f"{table}.parquet").metadata.num_rows
        after = pq.ParquetFile(config.OUT / f"{table}.parquet").metadata.num_rows
        counts[table] = {"before": before, "after": after, "change": after-before}
    nasd_stage = ROOT / "data/raw/continuation/2026-11-14-round4-historical"
    nasd = pd.read_parquet(nasd_stage / "proposed_historical_evidence.parquet")
    catalog = nasd.groupby(["document_id", "published_date", "source_url"]).agg(
        accepted_claims=("ticker", "size"), distinct_symbols=("ticker", "nunique")).reset_index().sort_values(["published_date", "document_id"])
    catalog["primary_notice"] = [f"[{doc.removeprefix('nasd_')}]({url})" for doc, url in zip(catalog.document_id, catalog.source_url)]
    nyse = read(OUTPUT / "nyse_continuation_validation.json")
    acquisition = read(nasd_stage / "collection_summary.json")
    expected = len(nasd) + nyse["new_uuid_rows"]
    if counts["historical_evidence"]["change"] != expected:
        raise ValueError("Historical evidence growth differs from validated acquisitions")
    old_symbols = set(pd.read_parquet(baseline / "universe.parquet", columns=["ticker"]).ticker)
    new_symbols = set(pd.read_parquet(config.OUT / "universe.parquet", columns=["ticker"]).ticker) - old_symbols
    if new_symbols != set(nasd.ticker) - old_symbols or nyse["new_symbols"]:
        raise ValueError("Discovery growth cannot be attributed to the validated sources")
    if api.resolve("GORO", "2026-07-17")["cik"] != "1515964" or security.assess_security("GORO", "2026-07-20", cik="1515964")["status"] != "transition_day":
        raise ValueError("GORO legal/trading-clock regression")
    if any(api.resolve("HTZ", day)["status"] != "unknown" for day in ("2020-10-30", "2021-04-01", "2021-11-08")):
        raise ValueError("Documented Hertz gap regression")
    diagnostics = read(config.OUT / "source_diagnostics.json")["summary"]
    if diagnostics["historical_evidence_rows"] != counts["historical_evidence"]["after"] or diagnostics["events"] != counts["events"]["after"]:
        raise ValueError("Source diagnostics are stale")
    result = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "counts": counts,
              "added_nasd_claims": len(nasd), "added_nyse_claims": nyse["new_uuid_rows"], "new_symbols": sorted(new_symbols),
              "tests": tests, "quality_errors": quality["errors"], "quality_warning_occurrences": quality["warnings"],
              "unseen_decision_sha256": sha(STAGE / "chosen_policy_decision.json"), "unseen_final_assessment": summary["final_assessment"],
              "remediation_criterion": remediation["criterion"], "remediation_fresh_test": remediation["fresh_test"],
              "pipeline_run_dir": pipeline["run_dir"], "wheel_sha256": wheel["wheel_sha256"],
              "limits": "Selected historical-domain cohorts, incomplete ultimate-parent graph, same SEC publisher, no population-accuracy or complete-market-history claim"}
    (OUTPUT / "integration_summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    plot_sources(nasd, read(ROOT / "data/raw/continuation/2026-11-14-round4-nyse/manifest.json"))
    classifier_columns = ["cohort", "method", "pairs", "connected_units", "endpoint_filers", "forced_decision_errors", "forced_precision", "forced_recall", "forced_f1", "forced_auc", "forced_average_precision"]
    policy_columns = ["cohort", "pairs", "connected_units", "accepted_pairs", "accepted_errors", "coverage", "accepted_error", "accepted_errors_per_all_pairs", "positive_coverage", "negative_coverage", "errors_or_unresolved"]
    kinds = pd.read_csv(STAGE / "unseen_metrics_by_kind.csv")
    kinds = kinds[kinds.partition.eq("final_test") & kinds.method.eq("chosen_policy")]
    primary_scores = pd.read_parquet(STAGE / "final_primary_scores.parquet")
    primary_scores["policy_action"] = (["decided" if keep else "deferred" for keep in research_unseen.accepted(primary_scores, decision["chosen_policy"])]
                                       if len(primary_scores) else pd.Series(dtype=str))
    mistakes = primary_scores[primary_scores.p_lexical_v3.ge(.5).ne(primary_scores.label)].drop_duplicates("evaluation_group").head(3).copy()
    if len(mistakes):
        mistakes["documented_label"] = mistakes.label.map({1: "same registrant", 0: "distinct registrants"})
        illustrations = mistakes[["a", "b", "documented_label", "p_raw_v2", "p_lexical_v3", "policy_action"]].round(5).to_markdown(index=False)
    elif len(primary_scores):
        illustrations = "No forced-decision lexical errors occur in this selected primary sample. That does not establish zero population risk."
    else:
        illustrations = "No strict primary test rows survived the declared eligibility checks; no primary error rate can be estimated."
    documentary_path = STAGE / "primary_documentary_error_examples.json"
    documentary_links = []
    if documentary_path.exists():
        documented = read(documentary_path)
        if (documented["cohort_manifest_sha256"] != decision["primary_manifest_sha256"]
                or documented["saved_score_sha256"] != sha(STAGE / "final_primary_scores.parquet")):
            raise ValueError("Post-test documentary examples refer to another cohort/score file")
        for case in documented["examples"]:
            citations = [f"[SEC registry]({case['registry']['source_url']})"]
            citations.extend(f"[Filed name history, {source['filing_date']}]({source['source_url']})"
                             for source in case.get("primary_filing_name_history", [])[:1])
            documentary_links.append(f"- {case['a']} / {case['b']}: " + "; ".join(citations) + ".")
    secondary = pd.DataFrame(summary.get("secondary_results", []))
    cohort_counts = pd.concat([pd.DataFrame(summary["results"]), secondary], ignore_index=True)
    cohort_counts = cohort_counts[cohort_counts.method.eq("lexical_v3")][
        ["partition", "cohort", "pairs", "connected_units", "endpoint_filers", "positive_pairs", "negative_pairs"]]
    if len(secondary):
        secondary = secondary[secondary.partition.eq("final_test") & secondary.method.ne("chosen_policy")]
    secondary_columns = ["cohort", "method", "pairs", "connected_units", "endpoint_filers", "positive_pairs", "negative_pairs", "forced_decision_errors", "forced_decision_error"]
    secondary_table = (secondary[secondary_columns].round(5).to_markdown(index=False)
                       if len(secondary) else "No secondary final-test cohort was available.")
    shift = read(OUTPUT / "training_domain_shift.json")
    positive_shift = {row["dataset"]: row for row in shift["class_statistics"] if row["label"] == 1}
    old_positive, development_positive = (positive_shift[name] for name in ("old_benchmark", "weak_development"))
    plot_first_unseen_test(final, secondary)
    lines = ["# Fourth deep continuation: new companies, primary history and honest uncertainty", "", f"Generated: {result['generated_utc']}", "",
             "A first unseen-filer test exposed weak historical-rename performance and an undersized strict primary sample. A separate development-only refit is assessed on another untouched cohort, while preserving the first results. Primary sources, weak labels, sampling units and family limitations remain distinct.", "",
             "## A development-only refit on a second untouched test", "",
             "The single fixed candidate uses the same 38 lexical features, training-only standardization and L2 logistic regression (C=1, lbfgs, max_iter=2000, seed=0), fit only to 444 weak-development pairs in 200 connected units. The threshold stays 0.5; no hyperparameter or feature grid is tried. The hypothesis was informed by the first test, so this is a separate follow-up experiment with a new frozen assessment, not a revision of that test.", "",
             f"Fresh assessment: **{remediation['fresh_test']['pairs']:,} pairs / {remediation['fresh_test']['connected_units']:,} connected units / {remediation['fresh_test']['endpoint_filers']:,} endpoint filers**. It excludes all prior weak development/test components and known aliases plus the complete 512-component primary reservation. No new source downloads are involved; labels are cached SEC current/former-name associations, not independently adjudicated legal truth.", "",
             remediation_metrics[["method", "pairs", "errors", "error_rate", "precision", "recall", "f1", "auc", "average_precision"]].round(5).to_markdown(index=False), "",
             "Fixed research criterion: strictly fewer errors than both frozen baselines, with positive recall no lower than lexical_v3. Result: **" + ("passed" if remediation["criterion"]["passed"] else "not passed") + "**. This descriptive criterion is not a population risk guarantee; all metric tradeoffs and paired-unit intervals remain in the full experiment report. The code, candidate and new cohort were frozen before its once-only unseal. No further candidate is searched after this result, and production issuer rules are not automatically replaced.", "",
             "**The tradeoff matters:** versus frozen lexical, total errors fall 160→125 and missed matches 157→82, but false matches rise 3→43. Precision falls 93.48%→73.29% while recall rises 21.50%→59.00%. This is a measured weak-label research gain, not a safer legal-identity decision or a universal model improvement. The distinct versioned artifact is `data/release/name_model_lexical_v3_weakdev_v1.json`, with strict inference through `ticker_afterlife.research_remediation.predict`.", "",
             "![Development-only candidate and false-match cost](figures/round4_remediation_comparison.png)", "",
             "[Full separate remediation assessment](../data/experiments/round4_remediation/REPORT.md).", "",
             "## First locked assessment: failures and feasibility limits", "",
             "Final confirmation: **" + summary["final_assessment"]["status"].replace("_", " ") + "**. This is a descriptive check on selected historical companies, not a population guarantee.", "",
             "Exact cohorts, with pairs, connected sampling units and endpoint filers distinguished:", "",
             cohort_counts.to_markdown(index=False), "",
             final[final.method.ne("chosen_policy")][classifier_columns].round(5).to_markdown(index=False), "",
             "The tiny primary test has nine positive pairs and one negative. Its high average precision describes ranking under that selected class mix; it does not rescue the nine errors at the fixed threshold or establish accurate legal decisions.", "",
             "The original 15,817 benchmark CIKs, cached exact/sorted-core aliases and known legal-successor components are excluded. Development, locked-test, primary and weak samples use disjoint reserved components. Primary cases require actual common-equity exchange-listing evidence plus filer-name identity evidence. Metadata-only weak cases have not all received the same manual stock verification. Neither the publisher nor the time period is independent of all earlier source collection, and complete ultimate-parent separation has not been established.", "",
             "Strict-primary feasibility is itself a result: before any scores, the minimum development sample was fixed at ten connected units, including at least three positive and three negative units. If source/family exclusions leave fewer, policy selection is declared infeasible and lexical_v3 is retained without searching the margin grid. Zero rows mean unavailable evaluation, not zero errors. Broader parent-linked historical examples, when retained, are descriptive secondary results and cannot rescue this criterion.", "",
             "## First-study review policy: infeasible", "",
             "The sole proposed review rule would accept a pair only when raw_v2 and lexical_v3 agree and both are sufficiently far from 0.5. Its grid, objective and coverage floors were fixed before scores, but no abstention rule was selected because strict development was undersized. Both models share training and nested features, so agreement is correlated and scores remain uncalibrated. No classifier was refitted in this first study.", "",
             "Frozen development decision:", "", "```json", json.dumps(decision["chosen_policy"], indent=2), "```", "",
             "Retained baseline on the first locked test:", "",
             final[final.method.eq("chosen_policy")][policy_columns].round(5).to_markdown(index=False), "",
             "Accepted error counts only decided pairs. Rejected pairs remain unresolved; they are included in errors_or_unresolved. Abstention does not improve the underlying classifier's forced-decision F1. A development gain that fails the locked coverage/error checks is reported as unconfirmed without revising the policy. Connected-unit resampling keeps multiple aliases together; 1,000 bootstrap draws describe eligible selected cohorts, with small-sample and zero-event limitations. Intervals are omitted below ten units. Purposeful unit sampling does not imply population pair prevalence or precision.", "",
             "Results by predeclared case type:", "",
             kinds[["cohort", "kind", "pairs", "forced_decision_errors", "accepted_pairs", "accepted_errors", "rejected_pairs"]].to_markdown(index=False), "",
             "Post-test illustrations: up to three lexical forced-classifier errors, one per affected connected unit in frozen primary row order. Policy action shows whether each error remains decided or is deferred. These are descriptive examples, not new training data or a basis for policy revision. Registrant identity is documented in the primary-cohort evidence bundle; a score alone cannot establish the name history.", "",
             illustrations, "",
             "\n".join(documentary_links), "",
             "## Exploratory diagnosis: a different name-pair task", "",
             f"Positive pairs with no shared retained core token rise from **{old_positive['zero_overlap_fraction']:.2%}** in the old benchmark to **{development_positive['zero_overlap_fraction']:.2%}** in known weak development; median Jaccard overlap changes from {old_positive['median_jaccard']:.2f} to {development_positive['median_jaccard']:.2f}. Old positives are mainly cross-source same-filer descriptions; new positives are current/former filer-name associations. The negative sampling mix changes too. This does not imply all old positives were cosmetic, prove why accuracy fell, or establish a population effect.", "",
             "The bounded comparison was performed after the first test using only the old frozen pairs and known development data. It uses unchanged normalization and a simple token-set Jaccard formula, with no model calls, new vocabulary, tuning or fresh-test access. It did not change the fixed refit's features or criterion.", "",
             "![Exploratory name-overlap composition](figures/round4_training_domain_shift.png)", "",
             "[Diagnostic formulas, source recipes, exclusions and input hashes](ROUND4_TRAINING_DOMAIN_SHIFT.md).", "",
             "## Broader historical examples: descriptive secondary results", "",
             "These source-covered filer/name cases are outside the original benchmark CIKs and known aliases, but confirmed or unresolved later parent links prevent a strict novel-family claim. Both secondary partitions are first scored after the decision is frozen. They never enter policy selection, coverage floors, feasibility or final confirmation. Their sample cannot replace missing strict cases.", "",
             secondary_table, "",
             "A negative-only secondary test can count false matches among those negatives; it cannot estimate positive-class recall, positive F1 or ROC-AUC. Conditional class composition is shown above rather than hidden behind an overall score.", "",
             "![First unseen test, without a selected abstention policy](figures/round4_first_unseen_test.png)", "",
             "[Full unseen-company report and per-kind diagnostics](../data/experiments/round4_unseen/REPORT.md). The repeatedly inspected earlier benchmark remains archived in [round three](ROUND3_CONTINUATION_REVIEW.md); its results are adaptive research comparisons.", "",
             "## More primary historical evidence", "",
             pd.DataFrame([{"table": table, **value} for table, value in counts.items()]).to_markdown(index=False), "",
             f"This continuation adds **{expected:,} primary-source claims**: **{len(nasd):,} NASD claims** from **{acquisition['accepted_notice_documents']} additional notices**, plus **{nyse['new_uuid_rows']} new NYSE action UUIDs**. It contributes **{len(new_symbols):,} new discovery symbols** against the frozen {len(old_symbols):,}-symbol baseline. Claims and symbols include multiple security types and are not counts of operating companies.", "",
             "The combined historical-document input now contains 12,666 claims: 3,066 primary NASD notice claims and 9,600 weaker 1997 mailing-inventory claims. The exchange input contains 367 accepted UUID claims across bounded samples. All 410 server-reported rows of the October–November 2020 query were obtained; 238 pass strict attribution and symbol checks, while 172 remain quarantined. A terminal API page does not prove complete historical coverage. The unrelated null-date June 2009 row supplies no accepted fact.", "",
             "![Primary historical expansion](figures/round4_source_expansion.png)", "",
             "Notice 87-80 has a publisher-asserted 30 December 1987 publication date but describes scheduled additions on 1 December. The two prospective claims are preserved and explicitly flagged as chronology warnings; neither date is silently rewritten. Reported NMS status, pending status, publication, scheduled action and actual exchange trading remain separate facts. These feeds introduce no guessed CIKs, identity votes, automatic ticker boundaries or model labels.", "",
             f"The existing event feed separately changes by {counts['events']['change']:,} rows versus the baseline; this is not attributed to the new discovery claims. GORO's previously resolved 17 July legal effect / 20 July first NYSE American session and the documented HTZ non-use interval continue to pass. [GORO documentary adjudication](ROUND3_GORO_ADJUDICATION.md), [primary sources and commands](SOURCE_REVIEW.md).", "",
             "New primary-notice catalog (publication dates are publisher-asserted; symbols overlap across notices):", "",
             catalog[["primary_notice", "published_date", "accepted_claims", "distinct_symbols"]].to_markdown(index=False), "",
             "## Academic basis and replication limits", "",
             "[Peeters, Der and Bizer, WDC Products (EDBT 2024)](https://arxiv.org/abs/2301.09521) motivates evaluating generalization to unseen entities separately from familiar entities. This project adapts that evaluation concern to issuer names; it does not reproduce their product dataset, matchers or reported performance.", "",
             "[El-Yaniv and Wiener (JMLR 2010)](https://jmlr.org/papers/v11/el-yaniv10a.html) formalizes the risk/coverage tradeoff in selective classification. Our fixed agreement-margin gate is a practical experiment, not their noise-free algorithm or its guarantees. [Liang, Peng and Sun (TMLR 2024)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12470254/) studies selective classification under distribution shifts; its deep-model results are not evidence that this name matcher is robust. The historical-domain shift and both class coverages remain visible here.", "",
             "## Reproduction and validation", "",
             f"Full suite: **{tests['tests']-tests['errors']-tests['failures']-tests['skipped']:,} passed**, {tests['failures']} failures, {tests['errors']} errors, {tests['skipped']} skips. Release audit: **{quality['errors']:,} invariant errors**, **{quality['warnings']:,} warning occurrences** retained. Existing unknown dates and unconfirmed events are not relabelled as verified.", "",
             "The pipeline rebuilds from cached sources, verifies input fingerprints, repeats temporal probes and tests an offline wheel installation outside the checkout. Installed lexical scores and the frozen research policy agree with the checkout on synthetic names; packaging never rescores real locked-test rows. The frozen decision, source/model/cohort hashes and once-only test-unseal markers are retained. Routine replay verifies saved predictions; it never fits, retunes or decrypts the test again.", "",
             "```powershell", "python scripts/run_research_pipeline.py --research-round 4 --phase all", "python scripts/summarize_round4.py", "```", "",
             "Source acquisition and primary adjudication are separate recorded procedures. The above replay needs the completed saved evaluation and unchanged caches. New final-test experiments require fresh companies and a new protocol. [Append-only research journal](RESEARCH_JOURNAL.md).", ""]
    (ROOT / "docs/ROUND4_CONTINUATION_REVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"counts": counts, "new_symbols": len(new_symbols), "tests": tests, "unseen_final_assessment": summary["final_assessment"]}, indent=2))


if __name__ == "__main__":
    main()
