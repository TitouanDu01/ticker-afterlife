"""Render reports, review CSVs and scientific graphs from saved scores only."""
from __future__ import annotations

import json
from pathlib import Path
import hashlib
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/experiments/contextual_issuer_pilot_v1"
summary = json.loads((OUT / "summary.json").read_text())
completion = json.loads((OUT / "completed.json").read_text())
for path, expected in completion["saved"].items():
    if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != expected:
        raise RuntimeError("Changed saved experiment: " + path)
counts = json.loads((OUT / "cohort_counts.json").read_text())
decision = json.loads((OUT / "decision.json").read_text())
frames = {name: pd.read_parquet(OUT / ("final_" + name + ".parquet")) for name in ["contextual_ML", "context_rule", "name_rule"]}
metric = summary["metrics"]
ml, base = metric["contextual_ML"], metric["context_rule"]
delta = summary["paired_top1_difference"]
test = frames["contextual_ML"]
queries = pd.read_parquet(OUT / "queries.parquet")
test_queries = queries.loc[queries.split.eq("test")].set_index("query_id")

# Reuse final predictions, never rerun the learner for these demonstration files.
annotated = test.drop(columns=["reference_cik", "candidate_coverage", "top1_agreement", "reference_rank", "group", "split"]).copy()
annotated = annotated.rename(columns={"score": "association_ranking_score", "margin": "runner_up_margin"})
annotated["evidence"] = annotated.evidence.map(lambda v: json.dumps(list(v)))
annotated.to_csv(OUT / "annotated_financial_rows.csv", index=False)
queue = test.loc[test.candidate_count.gt(0)].sort_values(["score", "margin", "query_id"], kind="stable").head(20).copy()
queue["source_disagreement"] = ~queue.top1_agreement
queue["reference_scope"] = "heldout_vendor_native_CIK_not_legal_gold"
queue["evidence"] = queue.evidence.map(lambda v: json.dumps(list(v)))
queue.to_csv(OUT / "assignment_audit_top20.csv", index=False)
test[["ticker", "date", "name", "market"]].to_csv(OUT / "demo_input.csv", index=False)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.edgecolor": "#cbd5e1"})
teal, navy, grey, amber = "#0d9488", "#0f172a", "#64748b", "#eab308"
fig = plt.figure(figsize=(15, 7.4), facecolor="#f8fafc")
grid = fig.add_gridspec(1, 3, left=.065, right=.975, top=.69, bottom=.23, wspace=.38)
fig.text(.065, .93, "BEFORE THE BACKTEST", fontsize=24, weight="bold", color=navy)
fig.text(.065, .865, "Which historical company links deserve verification?", fontsize=19, color=navy)
fig.text(.065, .77, f"{ml['all_queries']} real test rows   /   {ml['target_groups']} unseen target families   /   one completely withheld query publisher", fontsize=12)
ax = fig.add_subplot(grid[0, 0], facecolor="#f8fafc")
names = ["Name + venue rule", "Contextual ML"]
values = [base["top1_source_agreement"], ml["top1_source_agreement"]]
bars = ax.bar(names, values, color=[grey, teal], width=.58)
ax.axhline(ml["candidate_coverage"], color=amber, linestyle="--", linewidth=1.6, label=f"Candidate ceiling {ml['candidate_coverage']:.1%}")
ax.set(ylim=(0, 1), ylabel="Top proposal agrees with source CIK", title="All rows count, including candidate misses")
ax.yaxis.set_major_formatter(PercentFormatter(1))
for bar, value in zip(bars, values): ax.text(bar.get_x()+bar.get_width()/2, value+.025, f"{value:.1%}", ha="center", weight="bold", fontsize=12)
ax.legend(frameon=False, fontsize=8, loc="lower right")
ax.tick_params(axis="x", labelsize=9)
ax = fig.add_subplot(grid[0, 1], facecolor="#f8fafc")
yield_values = [base["source_mismatches_in_top20_assigned_reviews"], ml["source_mismatches_in_top20_assigned_reviews"], ml["random_review_expected_mismatches_at20"]]
bars = ax.bar(["Rule queue", "ML queue", "Random\n(expected)"], yield_values, color=[grey, teal, "#cbd5e1"], width=.6)
ax.set(ylim=(0, 22), yticks=[0, 5, 10, 15, 20], ylabel="Source disagreements among 20 audits", title="Fixed audit budget")
for bar, value in zip(bars, yield_values): ax.text(bar.get_x()+bar.get_width()/2, value+.5, f"{value:.1f}" if value % 1 else str(int(value)), ha="center", weight="bold", fontsize=12)
ax.tick_params(axis="x", labelsize=9)
ax = fig.add_subplot(grid[0, 2], facecolor="#f8fafc")
status_counts = [ml["auto_accept"], ml["review"]]
bars = ax.bar(["Source\nsupported", "To verify"], status_counts, color=[teal, "#cbd5e1"], width=.6)
ax.set(ylim=(0, ml["all_queries"]*1.15), ylabel="Rows", title="Explicit routing status")
for bar, value in zip(bars, status_counts): ax.text(bar.get_x()+bar.get_width()/2, value+ml["all_queries"]*.025, str(value), ha="center", weight="bold", fontsize=12)
ax.text(.5, .73, f"{ml['accepted_source_disagreements']} source disagreements\namong supported rows", transform=ax.transAxes, ha="center", fontsize=9)
fig.text(.065, .12, f"ML source agreement: {ml['correct']} / {ml['all_queries']}. Missing the right candidate still limits the result.", fontsize=12, weight="bold", color=navy)
fig.text(.065, .061, "Source-CIK agreement is not legal/security identity. Catalogue and information are reconstructed retrospectively. Scores are not calibrated identity probabilities.", fontsize=9, color=grey)
fig.savefig(ROOT / "docs/figures/contextual_issuer_pilot_results.png", dpi=180, facecolor=fig.get_facecolor())
plt.close(fig)

xml_path = ROOT / "data/validation/contextual_pilot_tests.xml"
tests = ET.parse(xml_path).getroot().find("testsuite").attrib if xml_path.exists() else None
test_sentence = f"Full suite: {tests['tests']} tests, {tests['failures']} failures, {tests['errors']} errors." if tests else "Full-suite test evidence is recorded separately after the run."
sign = "+" if delta["point"] >= 0 else ""
better = "The ML model improves the registered descriptive comparison." if summary["descriptive_improvement"] else "The ML model does not improve the registered descriptive comparison."
lines = [
"# Before a backtest: which historical company links deserve verification?", "",
"15 November 2026. **Completed source-heldout experiment, with a proposed issuer and an explicit review status.**", "",
f"{better} On {ml['all_queries']} real held-out rows, source-CIK agreement is **{ml['top1_source_agreement']:.1%} for ML versus {base['top1_source_agreement']:.1%} for the development-selected deterministic rule**. The fixed20-case audit queues contain {ml['source_mismatches_in_top20_assigned_reviews']} ML source disagreements and {base['source_mismatches_in_top20_assigned_reviews']} rule source disagreements. These are comparisons to a withheld vendor association, not independently verified legal errors.", "",
"![Saved final comparison](figures/contextual_issuer_pilot_results.png)", "",
"## Concrete input and output", "",
"Input: ticker, date, company name and market from a user's financial CSV. The prototype retrieves candidate SEC registrants and ranks them. Output: proposed issuer/CIK, supporting source references, candidate type, date gap, ranking score and a status of REVIEW or SOURCE_SUPPORTED. The latter means only that the frozen empirical policy passed; it is not verified security identity or a guarantee that a backtest is safe.", "",
"Demonstration files come from the once-only saved final predictions. They are local research artifacts, not a public redistribution of the vendor input:", "",
"- `data/experiments/contextual_issuer_pilot_v1/demo_input.csv`: actual test input fields, no reference CIK supplied to the model.",
"- `data/experiments/contextual_issuer_pilot_v1/annotated_financial_rows.csv`: proposed issuers, supporting evidence and statuses.",
"- `data/experiments/contextual_issuer_pilot_v1/assignment_audit_top20.csv`: fixed20-case assignment audit with reference-source disagreements visible.", "",
"For a separate user CSV: `python scripts/audit_company_links.py --input my_stocks.csv --output reviewed.csv`. The helper preserves the original input and verifies model/catalogue artifact hashes. It uses this study's restricted fresh SEC catalogue, so it is a research prototype rather than a replacement production resolver. A name-only registry hypothesis always requires review.", "",
"## Source separation and candidate retrieval", "",
"Queries are actual raw Massive/Polygon historical CS/ADRC observations on XNYS/XNAS with native CIKs, bare uppercase symbols and their actual observed name/venue. One lowest-SHA row per issuer and era (2003–09,2010–16,2017–21,2022–26) limits repeated snapshots. Current/later metadata from compiled run envelopes is not substituted into earlier rows.", "",
"The entire Massive publisher family is absent from candidate names, date history and model features. Legitimate query fields and exclusion/group metadata are the only uses. SEC current/former names originate from the SEC bulk submissions archive. An independent audit compared16profileCIKs and16former-nameCIKs (25distinct) directly with the original ZIP, with zero mismatches. This is a bounded field-parity check, not full certification of the catalogue.", "",
"The independent catalogue contains38,722 fresh SEC CIKs and53,033 alias rows before catalogue duplicate normalization. It deliberately excludes previously evaluated/reviewed families, rather than using their names as training negatives. These registry entries include filers without stock attestations. They are hypotheses, not all verified listed firms. The catalogue contains fewer ticker associations because quarantined archived SEC maps, EDGAR-FTS owner heuristics and name-inferred OpenFIGI/fiche/RegSHO identifiers are excluded.", "",
"Candidates are the union of independently attested exact-ticker CIKs and at most five distinct CIKs among the ten best registry-alias WRatio hits above55. Retrieval never sees the reference CIK. Before that name fallback, exact-ticker retrieval covers only241of1,527sampled rows. The right issuer is never forcibly inserted. Query/candidate generation failures remain denominator failures.", "",
"Actual SEC snapshot date sets are retained; gaps inside a first/last envelope never become exact observations. An Item5 claim has only a soft report-year interval and is regex-extracted from a filer document. Neither that year nor SEC first/last filing is an exact ticker lifetime. Current/former registry names are retrospective aliases. This is a reconstruction experiment using available2026metadata, not an investor-information backtest.", "",
"## Freshness, groups and pre-fit corrections", "",
"Known earlier name-study families/aliases, all consumed ticker-reassignment components and reviewed examples are excluded through a cached CIK/alias closure. Target families are then hash-partitioned60/20/20 using exact aliases and known family links. All eras of a target remain together.", "",
"A whole TRAIN query is purged if any candidate belongs to a reserved DEV/TEST target family. A whole DEV query is purged if any candidate belongs to a TEST target family. Individual difficult negative candidates are never dropped. TEST rows are retained even when the correct CIK is absent. Distractors can recur across evaluation queries, so the claim is unseen target families, not that every candidate is unseen everywhere or that ultimate-parent relationships are exhaustive.", "",
"| Partition | Real queries | Target CIKs | Target families | Candidate pairs | Correct CIK available |", "|---|---:|---:|---:|---:|---:|"]
for split in ["train", "validation", "test", "purged_train", "purged_validation"]:
    item = counts[split]
    lines.append(f"| {split} | {item['queries']} | {item['CIKs']} | {item['groups']} | {item['candidate_pairs']} | {item['candidate_coverage']:.1%} |")
lines += ["",
"The first preparation completed before fitting. A review found that one observation-count feature counted grouped records rather than actual snapshot observations. Its original artifacts/executed code are preserved. A documented pre-fit cache correction changes77values in that one feature, with every other feature, candidate, label, query and split unchanged. Sources and original preparation hashes are verified; the new freeze precedes the one real fit. `symbols.py` and the correction recipe are included in frozen code hashes. No outcome score motivated this correction.", "",
"## Fixed learner and registered comparators", "",
"One train-only scaled logistic candidate scorer uses38stateless lexical features and10relational context features. The model has C=1, lbfgs, seed 0, no resampling and one fit. Each real query's candidate rows have total sample weight one. CIKs, ticker identities, family identifiers, reference labels and earlier model predictions are not explanatory features. The portable JSON implementation matches the estimator's probabilities numerically; its outputs remain uncalibrated association-ranking scores.", "",
"The deterministic comparator uses the same candidates and query rows: maximum alias WRatio, soft date proximity and a fixed small venue adjustment. Five predeclared name/time weights are compared on DEV only; top1 agreement, then MRR, then smaller time weight break ties. The selected time weight is " + str(decision["time_weight"]) + ". Therefore the chosen rule is the name-and-venue comparator in this run. This is the best rule in the registered five-point grid, not the best possible deterministic matcher. An exact-normalized-alias/full-string rule was not separately registered; the result cannot establish superiority over all stronger lexical rules. No ablation isolates a benefit from dates rather than lexical representation.", "",
"The review policy searches126fixed DEV score/margin settings. It requires at least50accepted queries,25target groups and99%empirical source agreement; otherwise it accepts none. Unsupported registry-only candidates always need review. Separately, the fixed20-case audit queue ranks ALL assigned rows by low score/margin, including any source-supported rows. That assignment audit is distinct from the routed REVIEW status. Neither uncertainty nor source disagreement is a gold legal-error label.", "",
"## Once-only final results", "",
"| Method | Correct source assignments | All-query agreement | Wrong assignments | Unassigned | Source disagreements in20audits | Source-supported rows | Disagreements among supported |",
"|---|---:|---:|---:|---:|---:|---:|---:|"]
for name, label in [("context_rule", "DEV-selected rule"), ("contextual_ML", "Contextual ML")]:
    item = metric[name]
    lines.append(f"| {label} | {item['correct']} / {item['all_queries']} | {item['top1_source_agreement']:.2%} | {item['wrong_assignments']} | {item['unassigned']} | {item['source_mismatches_in_top20_assigned_reviews']} / {item['reviewed_assigned_budget']} | {item['auto_accept']} | {item['accepted_source_disagreements']} |")
missing = ml["all_queries"] - round(ml["candidate_coverage"] * ml["all_queries"])
lines += ["",
f"The paired all-query agreement difference is {sign}{100*delta['point']:.2f} percentage points. A 500-resample target-family bootstrap gives descriptive95% interval [{100*delta['descriptive95pct'][0]:.2f}, {100*delta['descriptive95pct'][1]:.2f}] points. This is descriptive inference on the selected retrospective sample, not a population or legal-accuracy guarantee.", "",
f"Candidate coverage is {ml['candidate_coverage']:.2%}: the reference CIK is absent for {missing} test rows. Conditional ML agreement when that candidate exists is {ml['conditional_top1_if_reference_available']:.2%}; this secondary number must not replace all-query agreement. Missing candidates are a major remaining limitation. Source mismatches can also be errors in the vendor reference, not necessarily errors by the proposed resolver.", "",
f"The ML 20-case audit contains {ml['source_mismatches_in_top20_assigned_reviews']} source disagreements, versus a random sample's expected {ml['random_review_expected_mismatches_at20']:.2f} among the ML-assigned rows. The rule's queue finds {base['source_mismatches_in_top20_assigned_reviews']}. Report both: a useful audit queue does not by itself establish ML superiority. After those audits, {ml['wrong_assignments']-ml['source_mismatches_in_top20_assigned_reviews']} ML source mismatches and {base['wrong_assignments']-base['source_mismatches_in_top20_assigned_reviews']} rule source mismatches remain outside the queue. An audit is not proof a human can resolve every disagreement.", "",
f"The policy labels {ml['auto_accept']} rows source-supported ({ml['auto_accept_coverage']:.1%} coverage), with {ml['accepted_source_disagreements']} observed reference disagreements. Remaining {ml['review']} rows receive REVIEW. Even zero observed disagreements in a small set does not establish zero future error. Scores and statuses are not security-identity probabilities or operational clearance.", "",
"## Why this fits the project better than predicting reuse", "",
"This experiment acts directly on the historical rows a financial researcher wants to join before training or backtesting. It returns a proposed issuer and an inspectable queue. It is therefore closer to Ticker Afterlife's practical purpose than estimating a ticker's next owner.", "",
"The earlier reuse model and this task have different outcomes, classes and data. Its ROC-AUC.520or7/49events among189priorities cannot be numerically compared to issuer-assignment accuracy. The relevant test here is the same-query comparison with the registered deterministic matching rule. Neither task demonstrates improved investment returns. A new primary-adjudicated benchmark is still necessary before claiming real legal/security errors prevented.", "",
"## Post-result diagnostic examples and scope limit", "",
"Saved predictions change five disagreements into reference-source agreements, without any reverse changes: APA/2017-04-03, TMTC/2023-10-02, FNBG/2017-07-03, IGTA/2023-04-03 and NXJ/2015-04-02. These are descriptive examples from the consumed final, not extra independent tests. For example, the WRatio rule links the short name Apache to Apache Junction Landfill Corp, while the learned scorer proposes APACHE CORP. This reveals a lexical partial-match/tie weakness in the registered rule, not proof that ML or time features are necessary to solve that case.", "",
"The mechanically selected vendor-CS/ADRC cohort is not an independently certified operating-company universe. NXJ is a fund example retained exactly as sampled. Its [2015 SEC report](https://www.sec.gov/Archives/edgar/data/1087786/000089180415000434/nxj.htm) and [filing index](https://www.sec.gov/Archives/edgar/data/1087786/0000891804-15-000434-index.htm) identify the New Jersey Dividend Advantage municipal fund under CIK 1087786. This post-result primary check does not certify all 293 rows or exact security continuity, and it does not change a label, scope filter or score. Vendor type fields need independent scope validation in a separately registered future study.", "",
"## Reproduction and checks", "",
"`python scripts/evaluate_contextual_pilot.py --phase replay` verifies frozen inputs and saved arithmetic without fitting or rescoring. The four phases refuse to overwrite an earlier fit or final batch. `python scripts/report_contextual_pilot.py` reproduces reports/graphs/CSV views from saved scores. The earlier release and all guarded prior experiments remain unchanged.", "",
"Seventeen new focused tests cover label-blind retrieval/features, publisher separation, actual date sets, candidate misses, former names, query retention, empirical abstention, portable scores and the CSV helper. " + test_sentence,
"", "Independent source and construction audits check all 7,748 pair labels, 38,743 CIK component assignments, every split/purge, the 77 count corrections, and 20 sampled retrieval/features against 436 native observations and 20 raw query rows, with zero mismatches. Records are in `data/validation/contextual_*audit*.json`; full suite evidence is in `data/validation/contextual_pilot_tests.xml`. No previous final cohort is rescored or used to tune this study. No slides were changed as part of this model test.", "",
"## Academic grounding", "",
"- [Li et al. (2011), Linking Temporal Records](https://www.vldb.org/pvldb/vol4/p956-li.pdf): temporal value evolution motivates soft date context; its global clustering/decay model is not reproduced here.",
"- [Ding et al., JEL](https://arxiv.org/abs/2411.02695): financial company entity linking at JPMorgan Chase; this is a simpler candidate-ranking experiment, not its enterprise system or dataset.",
"- [Peeters, Der and Bizer (2024), WDC Products](https://www.openproceedings.org/2024/conf/edbt/paper-14.pdf): unseen-entity evaluation and label quality motivate grouped controls; their product benchmark is a different domain.",
"- [Meduri et al. (2020), Active Learning in Entity Matching](https://arxiv.org/abs/2003.13114): label acquisition and model-quality objectives differ from detecting existing errors under a fixed audit budget. No active-learning gain is claimed.", "",
"## Short English classroom explanation", "",
"> Before a backtest, my model checks which company a historical row probably refers to. It uses the ticker, date, name and market, then shows the proposed issuer and its evidence. I compare it with a registered matching rule on later-held-out company groups, using a different publisher for the reference. The scores measure agreement with that source, so ambiguous cases still need verification. This makes machine learning part of checking the dataset before another model uses it.", "",
]
# Light copy-editing of numeric prose while preserving all underlying values.
replacements = {"16profileCIKs": "16 profile CIKs", "16former-nameCIKs": "16 former-name CIKs", "25distinct": "25 distinct", "contains38,722": "contains 38,722", "and53,033": "and 53,033", "above55": "above 55", "only241of1,527sampled": "only 241 of 1,527 sampled", "available2026metadata": "available 2026 metadata", "partitioned60/20/20": "partitioned 60/20/20", "changes77values": "changes 77 values", "uses38stateless": "uses 38 stateless", "and10relational": "and 10 relational", "searches126fixed": "searches 126 fixed", "least50accepted": "least 50 accepted", "queries,25target": "queries, 25 target", "and99%empirical": "and 99% empirical", "fixed20-case": "fixed 20-case", "a500-resample": "a 500-resample", "descriptive95%": "descriptive 95%", "0or7/49events": "0 or 7/49 events", "among189priorities": "among 189 priorities", "classifies20": "classifies 20", "20audits": "20 audits", "in20audits": "in 20 audits", "20-case": "20-case", "samequery": "same query", "later-held-out company groups": "held-out target company groups"}
body = "\n".join(lines)+"\n"
for old, new in replacements.items(): body = body.replace(old, new)
(ROOT / "docs/CONTEXTUAL_ISSUER_ML_PILOT.md").write_text(body, encoding="utf-8")
print(json.dumps({"report": "docs/CONTEXTUAL_ISSUER_ML_PILOT.md", "figure": "docs/figures/contextual_issuer_pilot_results.png",
                  "saved_scores_only": True, "fits": 0, "new_predictions": 0, "test_queries": len(test)}))
