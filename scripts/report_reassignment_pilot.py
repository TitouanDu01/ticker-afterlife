"""Render saved reassignment predictions only: never fit or score a model."""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.research_reassignment import FEATURES, digest

OUT = ROOT / "data/experiments/reassignment_pilot_v1"
summary = json.loads((OUT / "summary.json").read_text())
completed = json.loads((OUT / "completed.json").read_text())
for path, expected in completed["saved"].items():
    if digest(ROOT / path) != expected:
        raise RuntimeError("Changed saved experiment: " + path)
pred = pd.read_csv(OUT / "saved_predictions.csv")
counts = json.loads((OUT / "cohort_counts.json").read_text())
audit = json.loads((OUT / "source_audit.json").read_text())
train = pd.read_csv(OUT / "train_risk_rows.csv")
final = pred.loc[pred.split.eq("test") & pred.horizon.eq(8) & pred.label.notna()]
y = final.label.to_numpy(int)
test = summary["splits"]["test"]["8"]
scores = test["models"]
ml = scores["logistic_hazard"]
pooled = scores["pooled_baseline"]
length = scores["length_baseline"]
ci = summary["paired_component_bootstrap"]
constant = [f for f in FEATURES if train[f].nunique() == 1]
zero_brier = float(y.mean())
suite_path = ROOT / "data/validation/reassignment_pilot_tests.xml"
suite = ET.parse(suite_path).getroot().find("testsuite") if suite_path.exists() else None
test_sentence = (f"The full suite passes {suite.attrib['tests']} tests with {suite.attrib['failures']} failures and {suite.attrib['errors']} errors. "
                 if suite is not None else "Full-suite evidence is recorded separately. ")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.labelcolor": "#334155",
                     "text.color": "#0f172a", "axes.edgecolor": "#cbd5e1"})
navy, teal, grey, red = "#0f172a", "#0d9488", "#64748b", "#e85d5d"
fig = plt.figure(figsize=(15, 7.8), facecolor="#f8fafc")
grid = fig.add_gridspec(1, 3, left=.055, right=.975, top=.72, bottom=.22, wspace=.35)
fig.text(.055, .93, "CAN A TICKER HAVE A PREDICTABLE SECOND LIFE?", fontsize=22, weight="bold", color=navy)
fig.text(.055, .875, "Retrospective pilot • first roster return with a different CIK • approximately two years", fontsize=12)
fig.text(.055, .80, f"1,887 recent episodes   |   1,883 resolved   |   49 different-CIK returns   |   4 unresolved", fontsize=13, weight="bold")

ax = fig.add_subplot(grid[0, 0], facecolor="#f8fafc")
pr, rc, _ = precision_recall_curve(y, final.logistic_hazard)
ax.step(rc, pr, where="post", color=teal, linewidth=2, label=f"Logistic hazard · AP {ml['average_precision']:.3f}")
prb, rcb, _ = precision_recall_curve(y, final.length_baseline)
ax.step(rcb, prb, where="post", color=grey, linestyle="--", label=f"Length rule · AP {length['average_precision']:.3f}")
ax.axhline(y.mean(), color=red, linewidth=1, label=f"Event rate · {y.mean():.1%}")
ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Recall of different-CIK returns", ylabel="Precision", title="Ranking signal remains weak")
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.legend(loc="upper right", frameon=False, fontsize=8)

ax = fig.add_subplot(grid[0, 1], facecolor="#f8fafc")
horizons = [1, 2, 4, 8]
observed, predicted, historical = [], [], []
for q in horizons:
    item = summary["splits"]["test"][str(q)]["models"]
    observed.append(item["logistic_hazard"]["prevalence"])
    predicted.append(item["logistic_hazard"]["mean_prediction"])
    historical.append(item["pooled_baseline"]["mean_prediction"])
ax.plot([0] + horizons, [0] + historical, "--", color=grey, label="Historical pooled rule")
ax.plot([0] + horizons, [0] + predicted, "o-", color=teal, linewidth=2, label="Mean model estimate")
ax.plot([0] + horizons, [0] + observed, "s-", color=navy, label="Observed resolved fraction")
ax.set(xlim=(0, 8), ylim=(0, max(historical) * 1.13), xticks=[0, 1, 2, 4, 8], xlabel="Quarterly observations after absence", ylabel="Cumulative different-CIK first return", title="Forecast a horizon, not an exact date")
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.legend(loc="upper left", frameon=False, fontsize=8)

ax = fig.add_subplot(grid[0, 2], facecolor="#f8fafc")
budget = ml["top_decile_budget"]
caught = budget * ml["top_decile_precision"]
ax.barh(["Target event", "Other outcome"], [caught, budget - caught], color=[teal, "#cbd5e1"], height=.55)
ax.set_xlim(0, budget)
ax.set_xlabel("Episodes in the top 10% of model scores")
ax.set_title(f"Only {caught:.0f} of {budget} prioritized episodes hit")
for i, value in enumerate([caught, budget - caught]):
    ax.text(value + 2 if value < 100 else value - 8, i, f"{value:.0f}", va="center", ha="left" if value < 100 else "right", weight="bold", color=navy)
ax.text(.02, .48, f"{caught:.0f} / 49 events found ({ml['top_decile_recall']:.1%})\n{budget - caught:.0f} alerts do not meet the target", transform=ax.transAxes, fontsize=10)

fig.text(.055, .105, f"ROC-AUC {ml['roc_auc']:.3f} · near chance. AP gain interval includes zero. Research prototype; no operational adoption.", fontsize=11, weight="bold")
fig.text(.055, .052, "Different CIK may be a related reorganization. Cached vendor states are retrospective; these are not verified exchange reuse or bankruptcy labels.", fontsize=9, color=grey)
figure = ROOT / "docs/figures/reassignment_pilot_results.png"
figure.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(figure, dpi=180, facecolor=fig.get_facecolor())
plt.close(fig)

lines = [
"# Ticker Afterlife: predicting a symbol's observed second life",
"",
"15 November 2026. **A real retrospective ML pilot has now been run. Its predictive signal is weak; it remains a research prototype.**",
"",
f"On {test['known']:,} resolved test episodes from 2020–2023, the fixed model ranks {caught:.0f} of the {ml['events']} target events in its highest-scoring {budget} episodes. That is {ml['top_decile_precision']:.1%} precision and {ml['top_decile_recall']:.1%} recall. Another {test['unresolved']} episodes are unresolved and are never counted as correct negatives.",
"",
"![Saved test results](figures/reassignment_pilot_results.png)",
"",
"## The question, usefulness and honest target",
"",
"At the first observed absence of each vacancy spell, can a model anticipate whether the symbol's first return in the next eight quarterly rosters will carry a different vendor-reported CIK? The output is a cumulative risk curve after one, two, four and eight observations, approximately 3, 6, 12 and 24 months. It can inform a research review queue for historical financial-data joins. It does not select profitable investments.",
"",
"This targets observed vendor assignment, not verified reuse by an unrelated company. A CIK change can be a related corporate reorganization. An absent symbol is not necessarily released, delisted or bankrupt. First return with the same CIK is a terminal competing outcome for that episode, even if a later second return changes CIK. Direct CIK changes without an absent quarter are outside the cohort.",
"",
"## Data and independent partitions",
"",
f"The audit uses {sum(a['used'] for a in audit)} nonempty raw date-specific Massive rosters from October 2003 to October 2026, totalling {sum(a['rows'] for a in audit):,} observations. Three leading 2003 files are empty and excluded. Internal empty, short, suspiciously truncated and non-quarterly rosters cause a hard stop. These guards do not prove market completeness.",
"",
"Origins require exact native uppercase symbols of one to five letters, a native CIK, prior XNYS/XNAS venue and type CS/OS/ADRC/ADRP/REIT. The protocol allows preferred ADRs; none occurs in the eligible departures. Actual selected training origins are all CS; validation has 531 CS/11 ADRC and test 1,775 CS/112 ADRC. ALL instruments remain in roster presence and return checks. Lowercase/punctuation are never silently canonicalized into another symbol.",
"",
"| Partition / origin years | Episodes | Components | Different CIK | Same CIK | No return | Unknown first return |",
"|---|---:|---:|---:|---:|---:|---:|",
]
for split, years in [("train", "2004–2012"), ("validation", "2015–2017"), ("test", "2020–2023")]:
    item = counts[split]
    s = item["statuses"]
    lines.append(f"| {split.title()} / {years} | {item['episodes']:,} | {item['components']:,} | {s.get('different_cik',0)} | {s.get('same_cik',0)} | {s.get('no_return',0):,} | {s.get('unknown_return',0)} |")
lines += [
"",
"Full-series native CIK/ticker connected components are reserved chronologically: later partitions exclude every component already reserved earlier, including unresolved episodes. This future graph only prevents evaluation overlap; it never enters features. Known illustrative and previously adjudicated diagnostic components are excluded. Separation applies within this new experiment, not a claim that its companies were never inspected anywhere in the project. Unknown parent/affiliate relationships may remain.",
"",
"Training outcomes mature by end 2014, validation by end 2019, and test by end 2025, with gaps before subsequent prediction periods. No split or operating threshold was selected after predictions. The validation split is diagnostic only: no tuning, calibration or refit follows it.",
"",
"## Fixed ML method",
"",
f"One unweighted, L2-regularized multinomial logistic hazard model (C=1, lbfgs, seed0) fits {len(train):,} observed training risk intervals. A train-only scaler transforms nine landmark features: symbol length, vowel/repetition shares, log prior presence, log continuous observed-owner spell, log prior CIK changes, last venue and ADR/REIT indicators. Eight quarter indicators describe forecast time. No names, CIK identifiers, return metadata, existing reuse flags, collision scores or resolver labels enter predictors.",
"",
"Features come directly from raw prefixes, since compiled observation runs retain metadata from their last observation. Durations are observed-prefix quantities, not true company lifetimes. Missing-CIK observations break a continuous known-owner spell. The ADR/REIT indicators are constant in training and cannot supply learned ADR/REIT effects.",
"",
"Each quarter has probabilities h_none, h_different and h_same. Starting from S=1, update F_different += S×h_different and S *= h_none. This preserves competing returns. Unknown first-return CIK censors before that interval; seven quarters without a return cannot become a two-year negative. Only known labels enter each horizon's metrics, using the same mask for every model. Complete-case evaluation may be biased if identity missingness is informative.",
"",
"Baselines use fixed quarterly three-state training frequencies with 0.5 smoothing, pooled or split by symbol length 1–3/4–5. The portable JSON model matches estimator probabilities exactly on its training numerical parity check. Model and baselines were saved before validation/test scoring, and the final score batch ran once.",
"",
"## Saved test results at eight quarters",
"",
"| Method | Average precision ↑ | ROC-AUC ↑ | Brier ↓ | Mean estimated risk | Precision in top 10% | Recall in top 10% |",
"|---|---:|---:|---:|---:|---:|---:|",
]
for name, key in [("Historical pooled rule", "pooled_baseline"), ("Historical length rule", "length_baseline"), ("Logistic competing-risk hazard", "logistic_hazard")]:
    m = scores[key]
    lines.append(f"| {name} | {m['average_precision']:.4f} | {m['roc_auc']:.4f} | {m['brier']:.5f} | {m['mean_prediction']:.2%} | {m['top_decile_precision']:.2%} | {m['top_decile_recall']:.2%} |")
lines += [
"",
f"The observed event rate is {ml['prevalence']:.2%}. The predeclared descriptive criterion passes: AP rises and Brier falls versus the historical length rule. However, that rule transfers poorly across eras: it estimates {length['mean_prediction']:.1%} average risk on a test set with only {ml['prevalence']:.1%} events. Beating it does not establish a strong forecaster. The pooled rule is also outperformed, but ROC-AUC {ml['roc_auc']:.3f} remains near chance.",
"",
f"Paired component bootstrap, 500 saved-score resamples: AP difference versus the length rule has descriptive 95% interval [{ci['AP_difference_95pct'][0]:.4f}, {ci['AP_difference_95pct'][1]:.4f}], which includes zero; Brier difference interval [{ci['Brier_difference_95pct'][0]:.5f}, {ci['Brier_difference_95pct'][1]:.5f}]. This does not establish a population improvement or calibration guarantee.",
"",
f"**Additional post-result diagnostic, not a selected model:** always forecasting zero has Brier {zero_brier:.5f}, slightly lower than the model's {ml['brier']:.5f}. It cannot rank risk or find any events. This illustrates why a lower Brier against a drifting historical baseline alone is insufficient. Raw accuracy would also reward predicting no events everywhere.",
"",
"**Decision: retain the saved experimental model; do not promote it to the main resolver or claim reliable operational forecasts.** Better features and new independently frozen future tests are required. These final scores must not select a revised learner or threshold.",
"",
"## What makes the result difficult and interesting",
"",
"The event is rare, issuer identity is not security identity, source observations only locate quarterly bounds, and early missing venue/type fields select a different training population. Native-CIK component separation is conservative: one large family of fund/ticker connections is excluded from later partitions after its training appearance. Reservation rules also change over time. These issues explain why credible validation matters more than a high-looking accuracy number.",
"",
"A separately registered next experiment could add primary corporate-action text, distinguish exchange transfers from new-security issuance, record symbol reservations/releases and use richer original financial disclosures. It needs newly reserved evaluation groups and actual publication clocks. No such improvement has yet been measured.",
"",
"## Bankruptcy: a separate feasible extension",
"",
"The authors' public ECL metadata was downloaded and audited: 84,652 eligible annual-report records, 9,143 CIKs and 662 positive filing labels. It includes filing and bankruptcy dates but no text or financial predictors. A text-only/SEC-accounting pilot can avoid WRDS after collecting predictors and auditing label eligibility. Five positive filings occur on the event day; the published train/test overlaps 3,024 CIKs. These require explicit controls. No bankruptcy classifier has been trained. See [the detailed feasibility report](BANKRUPTCY_ML_FEASIBILITY.md).",
"",
"## Reproduction and preservation",
"",
"`python scripts/evaluate_reassignment_pilot.py --phase replay` verifies frozen source/code/cohort and saved score arithmetic without fitting or rescoring. `python scripts/report_reassignment_pilot.py` reproduces this report and chart from saved predictions. Preparation/fit refuse overwriting the registered experiment. The initial pre-fit preparation was archived separately before correcting a missing-CIK spell counter and clarifying repeated vacancy episodes; no real model had been fitted at that stage.",
"",
"Nineteen new focused tests cover causal-prefix features, competing risks, censoring, quarterly gaps, truncated rosters, raw spellings, split closure, label cutoffs and portable probabilities. " + test_sentence + "The XML evidence is at `data/validation/reassignment_pilot_tests.xml`. An independent raw-snapshot scan checks all 3,501 selected endpoints and 7,972 training intervals with zero mismatches. All 175 guarded files across the original release and earlier experiments remain hash-identical. This experiment does not rebuild or replace prior published results.",
"",
"Outputs: protocol/freeze, raw source audit, all episode statuses, training intervals, portable model, baselines, once-only saved forecasts and complete metrics under `data/experiments/reassignment_pilot_v1/`. Raw vendor rows and staged academic metadata have not been added to a public release or relicensed. AI-assisted research/code and independent automated checks are documented in the shared research journal.",
"",
"## Academic and primary sources",
"",
"- [Singer and Willett (1993), It's About Time](https://doi.org/10.3102/10769986018002155): discrete-time hazard methodology; adapted here, not a replication of ticker-reuse results.",
"- [Therneau, Crowson and Atkinson, Multi-state models and competing risks](https://cran.r-project.org/web/packages/survival/vignettes/compete.pdf): cumulative incidence and competing-event treatment.",
"- [Shumway (2001), Forecasting Bankruptcy More Accurately](https://doi.org/10.1086/209665): dynamic bankruptcy hazard foundation; no full accounting/market replication here.",
"- [SEC 2016 symbol-reservation amendment](https://www.sec.gov/files/rules/sro/nms/2016/34-77395.pdf): reservations, voluntary releases and reuse consent. Snapshot absence alone does not reveal legal availability; this historical amendment is not a complete current-rules audit.",
"- [Massive All Tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers) and [historical security-master limitations](https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master): native historical date-filtered reference fields, blank older fields and retrospective effective-dated records.",
"- [ECL paper](https://arxiv.org/html/2401.12652v1) and [author resources](https://github.com/henriarnoUG/ECL): separate bankruptcy-label starting point; complete numerical benchmark requires Compustat.",
"",
"## A short English explanation for class",
"",
"> Can a stock symbol have a predictable second life? I trained a model to estimate whether an absent symbol would return with a different issuer within two years. I tested it on later periods and separate issuer groups. It found seven of forty-nine events in its highest-ranked ten percent, so the prediction is still weak. The interesting part is learning why: rare events, corporate reorganizations, changing rules and incomplete history. My database makes those limits visible instead of hiding them.",
]
(ROOT / "docs/TICKER_REASSIGNMENT_ML_PILOT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps({"report": "docs/TICKER_REASSIGNMENT_ML_PILOT.md", "figure": str(figure.relative_to(ROOT)),
                  "saved_scores_only": True, "new_fits": 0, "new_predictions": 0,
                  "constant_training_features": constant, "additional_posthoc_zero_brier": zero_brier}))
