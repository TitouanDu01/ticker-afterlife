"""Verify saved round-five outputs and regenerate publication reports/figures.

No fitting, model selection, prediction, downloads or decryption occurs here.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from run_research_pipeline import fingerprint_inputs, mutable_cache, validation_code_fingerprints
from ticker_afterlife.research_precision import final_criterion

STAGE = ROOT / "data/experiments/round5_precision"
OUT = ROOT / "data/validation/round5"
BASE = ROOT / "data/raw/continuation/2026-11-14-round5-root/baseline"
SOURCE = ROOT / "data/raw/continuation/2026-11-14-round5-historical"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def bound(base, name, expected):
    path = (base / name).resolve()
    if not path.is_relative_to(base.resolve()) or sha(path) != expected:
        raise ValueError("Artifact changed or path escaped: " + name)


def verify():
    for name, record in read(BASE / "manifest.json")["files"].items():
        bound(BASE, name, record["sha256"])
    for name in ("name_model.json", "name_model_raw_v2.json", "name_model_lexical_v3.json", "name_model_lexical_v3_weakdev_v1.json"):
        if sha(ROOT / "data/release" / name) != sha(BASE / name):
            raise ValueError("A retained prior model changed: " + name)
    complete = read(STAGE / "final_unseal_completed.json")
    started = read(STAGE / "final_unseal_started.json")
    freeze = read(STAGE / "candidate_freeze.json")
    protocol = read(STAGE / "evaluation_protocol.json")
    summary = read(STAGE / "summary.json")
    authorization = read(STAGE / "root_final_authorization.json")
    if (sha(STAGE / "root_final_authorization.json") != started["authorization_sha256"]
            or authorization.get("authorized_once_only_final") is not True
            or not (freeze["frozen_utc"] <= authorization["authorized_utc"] <= started["started_utc"])):
        raise ValueError("Once-only final authorization changed or followed the unseal")
    if not (protocol["registered_utc"] <= freeze["frozen_utc"] <= started["started_utc"] <= complete["completed_utc"]):
        raise ValueError("Registration/selection/final chronology is inconsistent")
    for filename, key in (("evaluation_protocol.json", "protocol_sha256"),
                          ("chosen_model.json", "model_sha256"),
                          ("cohort_manifest.json", "cohort_manifest_sha256"),
                          ("candidate_freeze.json", "candidate_freeze_sha256")):
        actual = sha(STAGE / filename)
        if any(item[key] != actual for item in (authorization, started, complete, summary)):
            raise ValueError("Final assessment hash binding differs: " + filename)
    if complete["no_post_test_refit_or_selection"] is not True or summary["final_test_present"] is not True:
        raise ValueError("A completed untouched assessment is required")
    bound(STAGE, "artifact_manifest.json", complete["artifact_manifest_sha256"])
    manifest = read(STAGE / "artifact_manifest.json")
    for base, mapping in ((STAGE, manifest["artifacts"]), (ROOT, manifest["figure"]),
                          (ROOT, protocol["code_hashes"]), (ROOT, protocol["input_hashes"])):
        for name, expected in mapping.items():
            bound(base, name, expected)
    metrics = pd.read_csv(STAGE / "metrics.csv")
    pd.testing.assert_frame_equal(metrics, pd.DataFrame(summary["results"]), check_dtype=False,
                                  check_exact=False, atol=1e-12, rtol=1e-12)
    # Single-class strata intentionally have undefined PR/F1/AUC values. CSV
    # blanks and JSON null are the same absence, never a numerical zero.
    by_kind_csv = pd.read_csv(STAGE / "by_kind.csv").astype(object)
    by_kind_json = pd.DataFrame(summary["by_kind"]).astype(object)
    pd.testing.assert_frame_equal(by_kind_csv.where(by_kind_csv.notna(), np.nan),
                                  by_kind_json.where(by_kind_json.notna(), np.nan),
                                  check_dtype=False, check_exact=False, atol=1e-12, rtol=1e-12)
    if final_criterion(summary["results"]) != summary["criterion"]:
        raise ValueError("Strict final criterion differs from saved arithmetic")
    candidates = [read(path) for path in (OUT / "latest_reports_run.json", OUT / "latest_all_run.json") if path.exists()]
    candidates = [value for value in candidates if value.get("research_round") == 5]
    if not candidates:
        raise ValueError("A completed round-five all/reports run is required")
    run = max(candidates, key=lambda value: value["finished_utc"])
    core = read(OUT / "latest_core_run.json")
    if not (run["passed"] and core["passed"] and run["research_round"] == core["research_round"] == 5):
        raise ValueError("Successful round-five core and reports phases are required")
    if core["core_input_hashes"] != fingerprint_inputs() or core["mutable_cache_after"]["sha256"] != mutable_cache()["sha256"]:
        raise ValueError("Reconstruction inputs changed after the final pipeline")
    if run.get("validation_code_hashes") != validation_code_fingerprints():
        raise ValueError("Code changed after the selected tests and wheel verification")
    for name, record in run["release_artifact_hashes"].items():
        bound(ROOT, name, record["sha256"])
    run_dir = Path(run["run_dir"])
    validations = {name: read(run_dir / (name + ".json")) for name in
                   ("historical_preservation", "primary_source_validation", "fresh_source_validation", "precision_cohort_validation")}
    if not all(value["passed"] for value in validations.values()):
        raise ValueError("A source/cohort validator did not pass")
    validations["historical_raw_validation"] = read(run_dir / "historical_raw_validation.json")
    if validations["historical_raw_validation"]["status"] != "PASS":
        raise ValueError("Historical raw-source validation did not pass")
    proposal_hash = sha(SOURCE / "proposed_historical_evidence.parquet")
    if (proposal_hash != validations["historical_preservation"]["input_hashes"]["new"]
            or proposal_hash != validations["historical_raw_validation"]["frozen_proposal_sha256"]):
        raise ValueError("Historical staging changed after selected pipeline validation")
    if validations["precision_cohort_validation"]["manifest_sha256"] != summary["cohort_manifest_sha256"]:
        raise ValueError("Pipeline validated another new-company cohort")
    suites = list(ElementTree.parse(run_dir / "pytest.xml").getroot().iter("testsuite"))
    tests = {key: sum(int(suite.attrib.get(key, 0)) for suite in suites) for key in ("tests", "failures", "errors", "skipped")}
    if tests["tests"] == 0 or tests["failures"] or tests["errors"] or tests["skipped"]:
        raise ValueError("Full tests must pass without missing cases")
    wheel = read(run_dir / "wheel_portability.json")
    if wheel["precision_research_model_smoke"].get("score_and_decision_parity") is not True:
        raise ValueError("Installed round-five model parity is absent")
    if (wheel.get("package_source_byte_parity") is not True
            or sha(Path(wheel["archived_wheel"])) != wheel["wheel_sha256"]):
        raise ValueError("Verified archived package is absent or changed")
    return summary, metrics, validations, tests, wheel, run


def figures(summary, metrics, history):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter
    destination = ROOT / "docs/figures"
    destination.mkdir(parents=True, exist_ok=True)
    labels = ["Frozen adapted LR", ("Selected " if summary["development_eligible"] else "Predeclared fallback ") + summary["selected_learner"].upper()]
    colors = ["#476e9a", "#248373"]
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.8))
    x = np.arange(2)
    for delta, field, label, color in ((-.18, "fp", "False matches", "#bf613b"), (.18, "fn", "Missed matches", "#476e9a")):
        values = metrics[field].to_numpy()
        bars = axes[0].bar(x + delta, values, .36, label=label, color=color)
        axes[0].bar_label(bars, padding=4)
    axes[0].set_xticks(x, labels)
    axes[0].set(ylabel="Wrong decisions", title="Same new test: both error types")
    axes[0].set_ylim(0, metrics[["fp", "fn"]].to_numpy().max() * 1.4 + 4)
    axes[0].legend(frameon=False, loc="upper right", fontsize=9)
    for i, field in enumerate(("recall", "precision")):
        bars = axes[1].bar(np.arange(2) + (i-.5)*.36, metrics[field] * 100, .36, label=field.capitalize(), color=colors[i])
        axes[1].bar_label(bars, fmt="%.1f%%", padding=4)
    axes[1].set_xticks(x, labels)
    axes[1].axhline(59, color="#777777", linestyle=":", linewidth=1, label="Recall floor 59%")
    axes[1].set(ylabel="Percent", ylim=(0, 116), title="Frozen operating thresholds; full coverage")
    axes[1].legend(frameon=False, loc="upper right", fontsize=9)
    fig.suptitle(f"Round five | {summary['fresh_test']['pairs']} weak-label pairs, 200 connected test units")
    fig.text(.5, .02, "Constructed SEC filer-name associations; scores uncalibrated; sample precision is not population precision.", ha="center", fontsize=9)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(rect=[0, .065, 1, .95])
    fig.savefig(destination / "round5_precision_comparison.png", dpi=180)
    plt.close(fig)
    grid = pd.read_csv(STAGE / "validation_grid.csv")
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    for learner, color in zip(("lr", "gb", "et"), ("#476e9a", "#248373", "#b77830")):
        points = grid[grid.method.eq(learner)].sort_values("threshold", ascending=False)
        ax.plot(points.recall, points.fp, ".-", ms=3, lw=1, label=learner.upper(), color=color, alpha=.8)
    selected = grid[grid.method.eq(summary["selected_learner"]) & np.isclose(grid.threshold, summary["selected_threshold"])].iloc[0]
    ax.scatter(selected.recall, selected.fp, s=120, marker="*", color="#171717", label="Frozen choice" if summary["development_eligible"] else "Predeclared fallback", zorder=5)
    ax.axvline(summary["selection"]["validation_recall_floor"], color="#777777", ls=":", label="Validation recall floor")
    ax.axhline(summary["selection"]["validation_baseline_fp"], color="#a5573c", ls="--", label="Baseline FP (must improve)")
    ax.fill_between([summary["selection"]["validation_recall_floor"], 1.01], 0,
                    summary["selection"]["validation_baseline_fp"], color="#248373", alpha=.08, label="Required operating region")
    ax.set(xlabel="Validation recall", ylabel="Validation false matches",
           title=f"Validation only: 3 learners × 91 thresholds | {summary['selection']['eligible_operating_points']} eligible",
           xlim=(0, 1.01), ylim=(0, None))
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(.5, .025, "No test outcome selected a model or threshold. No refit on validation. No population error guarantee.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .065, 1, 1])
    fig.savefig(destination / "round5_validation_frontier.png", dpi=180)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    for ax, values, title in ((axes[0], [history["prior_rows"], history["published_rows"]], "Stored historical evidence claims"),
                              (axes[1], [history["baseline_symbols"], len(pd.read_parquet(ROOT / "data/release/universe.parquet"))], "Discovery symbols (all evidence strengths)")):
        bars = ax.bar(["Frozen prior release", "Round five"], values, color=colors)
        ax.bar_label(bars, labels=[f"{v:,}" for v in values], padding=4)
        ax.set_title(title, fontsize=11)
        ax.set_ylim(0, max(values)*1.16)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Primary-source expansion: {history['added_claims']:,} additional attributed claims")
    fig.text(.5, .025, "Publication evidence expands discovery; it does not infer CIKs, issuer votes, trading lifetimes or ML labels.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .065, 1, .93])
    fig.savefig(destination / "round5_source_expansion.png", dpi=180)
    plt.close(fig)


def main():
    summary, metrics, validations, tests, wheel, run = verify()
    history = validations["historical_preservation"]
    figures(summary, metrics, history)
    quality = read(ROOT / "data/release/quality_report.json")
    counts = read(STAGE / "cohort_manifest.json")["counts"]
    cohort_table = pd.DataFrame([{"partition": key, **{field: value[field] for field in ("rows", "units", "companies", "positive_pairs", "negative_pairs")}} for key, value in counts.items()])
    selected = metrics.set_index("method").loc["selected_candidate"]
    baseline = metrics.set_index("method").loc["adapted_baseline"]
    success = summary["criterion"]["passed"] and summary["development_eligible"]
    verdict = ("The fixed criterion passes on the new weak-label sample." if success else "The fixed criterion is not confirmed for adoption; the result is retained without post-test revision.")
    criteria = pd.DataFrame([{"condition": label, "passed": summary["criterion"][key]} for key, label in
                            (("lower_fp", "Strictly fewer false matches"),
                             ("paired_recall_noloss", "Recall at least same-test baseline"),
                             ("absolute_recall_at_least_059", "Recall at least 0.59"),
                             ("full_coverage", "Both methods decide every pair"))])
    paired = pd.DataFrame([{"effect_candidate_minus_baseline": key, **value} for key, value in summary["paired_intervals"]["candidate_minus_baseline"].items()])
    source_rows = pd.read_parquet(SOURCE / "proposed_historical_evidence.parquet")
    documents = source_rows.groupby(["document_id", "published_date", "source_url"], dropna=False).size().rename("claims").reset_index()
    catalog = documents.assign(primary_source=documents.source_url.map(lambda url: f"[FINRA notice]({url})")).drop(columns="source_url")
    display_metrics = metrics[["method", "fp", "fn", "precision", "recall", "f1", "auc", "average_precision"]].copy()
    display_metrics["method"] = display_metrics.method.map({"adapted_baseline": "Frozen adapted LR",
        "selected_candidate": "Selected candidate" if summary["development_eligible"] else "Predeclared LR fallback"})
    event_delta = len(pd.read_parquet(ROOT / "data/release/events.parquet")) - len(pd.read_parquet(BASE / "events.parquet"))
    lines = ["# Ticker Afterlife — fifth continuation", "",
        f"Generated from verified saved outputs on {datetime.now(timezone.utc).isoformat(timespec='seconds')}. No fitting, selection, prediction or test decryption occurs during report regeneration.", "",
        "## Main result", "",
        f"{verdict} On the SAME fresh test, false matches change **{int(baseline.fp)} → {int(selected.fp)}**, missed matches **{int(baseline.fn)} → {int(selected.fn)}**, and recall **{baseline.recall:.1%} → {selected.recall:.1%}**. Both methods decide every pair. Precision changes {baseline.precision:.1%} → {selected.precision:.1%}.", "",
        "![Paired errors and recall](figures/round5_precision_comparison.png)", "",
        display_metrics.round(6).to_markdown(index=False), "",
        "The predeclared final conditions are separate; all must pass:", "", criteria.to_markdown(index=False), "",
        "The previous 433-pair assessment remains unchanged: adapting the old model improved recall to 0.59 but produced 43 false matches. That finding motivated this follow-up. Counts from different test cohorts are not a paired performance comparison. The [round-four report](ROUND4_CONTINUATION_REVIEW.md) also retains the failed earlier primary and weak-company tests.", "",
        "## Sources and database preservation", "",
        f"Added **{history['added_claims']:,}** attributed publication claims from **{len(documents)}** additional accepted notices. Published historical evidence grows **{history['prior_rows']:,} → {history['published_rows']:,}**. The new claims contain **{len(history['novel_symbols'])}** symbols absent from the frozen {history['baseline_symbols']:,}-symbol discovery inventory. All prior published rows and all 12,666 prior document-input rows retain their literal fields and multiplicity under the stated unknown-value policy.", "",
        "![Historical evidence expansion](figures/round5_source_expansion.png)", "",
        "These are original NASD notices hosted by FINRA. Publication, action and retrieval clocks remain separate. Index timestamps are cross-checked against article publication/notice numbering; conflicting dates stay quarantined. A capitalization-only heading fix recovers valid notices without relaxing the notice-number boundary. No CIK, legal-identity vote, ticker lifetime or ML label is inferred from these additions.", "",
        "One additions-date column in notice 96-21 mixes numeric date ordering: 82 publication/name/ticker claims are retained with blank action dates and `quarantined_numeric_date_order`. Original date strings remain in row-level quarantine and raw HTML. Five malformed dates stay excluded. Three 1994 notice-numbered documents reached through a 1995 index conflict with their asserted dates and are rejected. Nothing is silently flipped or interpreted as a genuine prospective schedule.", "",
        catalog.to_markdown(index=False), "",
        "Raw pages, receipts, rejected candidates and offline preservation checks are retained in `data/raw/continuation/2026-11-14-round5-historical/`. The old NYSE sample is preserved; this round does not acquire new NYSE actions. Exact row preservation establishes stored consistency, not completeness or historical truth.", "",
        f"The derived event table separately changes by **{event_delta:+,}** rows versus the frozen release. The `change_pages` input already differed from the last round-four checkpoint when round five began, and stayed unchanged through this rebuild. This is a pre-existing feed refresh, not an effect of the new NASD claims. Its current bytes and comparison are preserved under `data/raw/continuation/2026-11-14-round5-root/preexisting_input_refresh/`.", "",
        "## Training, validation and unseen companies", "",
        cohort_table.to_markdown(index=False), "",
        f"Training additionally reuses only the original **444** weak-development pairs: **{summary['training']['total_pairs']}** total pairs in **{summary['training']['units']}** training units. New training and validation come from one deterministic unused original development stream (first 600 and next 200 units); test uses 200 sampling units from the unused original locked partition, spanning 428 endpoint CIKs/known components. Every endpoint stays in its partition. One current/former-name positive and one hash-random distinct-filer negative are created per unit, plus an available same-first-token control.", "",
        "All earlier weak development/test components, the previous fresh remediation cohort, the original benchmark exclusion closure, the entire 512-component primary reservation and all cached alias keys are excluded from NEW cohorts. Training/validation/test ownership is checked by role and unit; a shared unit string cannot bypass partition separation. The frozen input/output hashes and canonical encrypted test digest are verified before and after release. The private key was persisted outside the workspace before encryption.", "",
        "Labels mean cached SEC filer-name association, not unchanged legal business or security identity. A distinct CIK control is not a complete adjudication of ultimate corporate family. Source/publisher and time independence are not established. These purposeful samples do not estimate market class prevalence.", "",
        "## Fixed model family and validation-only choice", "",
        "All models use the same 38 lexical_v3 name features. Identifier, CIK, component and alias-exclusion metadata never become features. LR uses a training-only StandardScaler, L2 C=1, lbfgs, max_iter=2000 and seed 0. Gradient boosting fixes 150 estimators, rate 0.05, depth 2, minimum leaf 25. Extra trees fixes 300 estimators, depth 8, minimum leaf 10, all features, no bootstrap. Remaining parameters and numerical environment are frozen in the protocol.", "",
        f"Exactly 91 thresholds (0.05 to 0.95 by 0.01) per learner are evaluated on validation. Eligibility requires recall ≥ max(0.65, baseline validation recall + 0.02) = **{summary['selection']['validation_recall_floor']:.3f}** and fewer validation FP than baseline. Choose minimum FP, then higher recall, LR/GB/ET order, then higher threshold. There were **{summary['selection']['eligible_operating_points']}** eligible points. Selected **{summary['selected_learner']}**, threshold **{summary['selected_threshold']:.2f}**; status `{summary['selection']['status']}`. No refit uses validation. An infeasible choice has a predeclared LR/0.5 descriptive fallback, never an adoption claim.", "",
        "![Validation-only operating frontier](figures/round5_validation_frontier.png)", "",
        "The failure is not solely the conservative 0.65 development buffer: across the fixed three learners, the highest validation recall with fewer FP than baseline is 0.575, below even the absolute 0.59 final floor. At recall ≥0.65, minimum FP is 53 for LR, 56 for boosting and 58 for extra trees, versus baseline 39. These are descriptive saved-grid observations, not a relaxed rule or a new selection.", "",
        "The three model files, choice, threshold, protocol, code, environment and cohort were frozen before root's hash-bound once-only release authorization. Only the chosen candidate and frozen adapted baseline were scored on the test. Other new learners were not tried on final data. Replay checks saved scores and arithmetic; it never predicts real final rows again.", "",
        "## Error types and uncertainty", "",
        pd.DataFrame(summary["by_kind"])[["kind", "method", "pairs", "fp", "fn", "tp", "tn"]].to_markdown(index=False), "",
        "The aggregate FP reduction hides a weaker hard-control result: hash-random negative FP falls 38→21, while shared-first-token negative FP rises 2→6. Missed current/former-name associations rise 100→104. The total FP gain therefore does not establish better resolution of similarly named companies.", "",
        paired.round(6).to_markdown(index=False), "",
        "Intervals are descriptive paired connected-unit percentile bootstraps (1,000 resamples, seed 20261115). Positive/negative pairs belonging to one unit move together. They describe this chosen weak-label sample and do not establish a population guarantee, calibrated confidence, or legal-identity safety. The recall interval includes zero; that does not establish noninferiority or convert the failed observed recall-preservation requirement into a pass.", "",
        "## Academic method context", "",
        "[Tong, Feng and Li (Science Advances, 2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623/) motivates making unequal error costs explicit. Its NP umbrella algorithm is **not implemented here**: our empirical validation constraint does not inherit its finite-sample population type-I-error guarantee. The controlled goal is to reduce observed false matches while retaining observed recall.", "",
        "[Saito and Rehmsmeier (PLOS ONE, 2015)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) motivates showing precision–recall alongside ROC summaries in imbalanced settings. We retain confusion counts, prevalence, ROC-AUC and AP rather than treating a single metric as sufficient. Sample precision depends on the pair construction and cannot be transported directly to all candidate issuer matches.", "",
        "## Reproduction and release checks", "",
        f"Full suite: **{tests['tests']} passed**, zero failures/errors/skips. Release quality: **{quality['errors']} errors, {quality['warnings']:,} warnings**. The warnings remain visible in [DATA_QUALITY](DATA_QUALITY.md). Primary-source, previous fresh-cohort, new-cohort and historical-preservation validators pass. Installed-wheel inference matches checkout scores and decisions on synthetic names; packaging does not rescore real final rows.", "",
        "```text", "python scripts/run_research_pipeline.py --research-round 5 --phase all", "python scripts/summarize_round5.py", "```", "",
        "Routine reproduction replays the completed frozen round-four/five candidates without retraining/reselection or locked-test decryption. The original baseline diagnostics still run their existing deterministic fits. This summary generator itself performs no fits or predictions. Logs and current release fingerprints: `data/validation/round5/latest_reports_run.json` (or `latest_all_run.json` for combined runs); scorer artifacts: `data/experiments/round5_precision/`; cohort source validation: `precision_cohort_validation.json` in the selected run directory.", "",
        f"Wheel SHA256: `{wheel['wheel_sha256']}`. Selected model SHA256: `{summary['model_sha256']}`. No automatic production issuer-rule replacement follows this research result.", "",
        "All prior models and reports are preserved. The main remaining gaps are primary-adjudicated unseen rename/reuse examples, independently sourced controls, ultimate-parent genealogy, realistic candidate-generation prevalence, and a future fully frozen external source/time test.", ""]
    text = "\n".join(lines)
    (ROOT / "docs/ROUND5_CONTINUATION_REVIEW.md").write_text(text, encoding="utf-8")
    (STAGE / "REPORT.md").write_text(text.replace("](figures/", "](../../../docs/figures/")
        .replace("](ROUND4_", "](../../../docs/ROUND4_").replace("](DATA_QUALITY.md)", "](../../../docs/DATA_QUALITY.md)"), encoding="utf-8")
    output = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "passed": True,
              "pipeline_manifest_sha256": sha(Path(run["run_dir"]) / "manifest.json"),
              "summary_sha256": sha(STAGE / "summary.json"), "tests": tests, "criterion": summary["criterion"],
              "historical": {key: history[key] for key in ("prior_rows", "published_rows", "added_claims", "baseline_symbols")},
              "publication_artifacts": {name: sha(ROOT / name) for name in ("docs/ROUND5_CONTINUATION_REVIEW.md",
                  "docs/figures/round5_precision_comparison.png", "docs/figures/round5_validation_frontier.png", "docs/figures/round5_source_expansion.png")}}
    (OUT / "publication_validation.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
