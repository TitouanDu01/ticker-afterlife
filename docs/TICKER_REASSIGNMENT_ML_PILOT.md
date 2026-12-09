# Ticker Afterlife: predicting a symbol's observed second life

15 November 2026. **A real retrospective ML pilot has now been run. Its predictive signal is weak; it remains a research prototype.**

On 1,883 resolved test episodes from 2020–2023, the fixed model ranks 7 of the 49 target events in its highest-scoring 189 episodes. That is 3.7% precision and 14.3% recall. Another 4 episodes are unresolved and are never counted as correct negatives.

![Saved test results](figures/reassignment_pilot_results.png)

## The question, usefulness and honest target

At the first observed absence of each vacancy spell, can a model anticipate whether the symbol's first return in the next eight quarterly rosters will carry a different vendor-reported CIK? The output is a cumulative risk curve after one, two, four and eight observations, approximately 3, 6, 12 and 24 months. It can inform a research review queue for historical financial-data joins. It does not select profitable investments.

This targets observed vendor assignment, not verified reuse by an unrelated company. A CIK change can be a related corporate reorganization. An absent symbol is not necessarily released, delisted or bankrupt. First return with the same CIK is a terminal competing outcome for that episode, even if a later second return changes CIK. Direct CIK changes without an absent quarter are outside the cohort.

## Data and independent partitions

The audit uses 93 nonempty raw date-specific Massive rosters from October 2003 to October 2026, totalling 841,142 observations. Three leading 2003 files are empty and excluded. Internal empty, short, suspiciously truncated and non-quarterly rosters cause a hard stop. These guards do not prove market completeness.

Origins require exact native uppercase symbols of one to five letters, a native CIK, prior XNYS/XNAS venue and type CS/OS/ADRC/ADRP/REIT. The protocol allows preferred ADRs; none occurs in the eligible departures. Actual selected training origins are all CS; validation has 531 CS/11 ADRC and test 1,775 CS/112 ADRC. ALL instruments remain in roster presence and return checks. Lowercase/punctuation are never silently canonicalized into another symbol.

| Partition / origin years | Episodes | Components | Different CIK | Same CIK | No return | Unknown first return |
|---|---:|---:|---:|---:|---:|---:|
| Train / 2004–2012 | 1,072 | 909 | 110 | 17 | 910 | 35 |
| Validation / 2015–2017 | 542 | 533 | 20 | 9 | 513 | 0 |
| Test / 2020–2023 | 1,887 | 1,750 | 49 | 27 | 1,807 | 4 |

Full-series native CIK/ticker connected components are reserved chronologically: later partitions exclude every component already reserved earlier, including unresolved episodes. This future graph only prevents evaluation overlap; it never enters features. Known illustrative and previously adjudicated diagnostic components are excluded. Separation applies within this new experiment, not a claim that its companies were never inspected anywhere in the project. Unknown parent/affiliate relationships may remain.

Training outcomes mature by end 2014, validation by end 2019, and test by end 2025, with gaps before subsequent prediction periods. No split or operating threshold was selected after predictions. The validation split is diagnostic only: no tuning, calibration or refit follows it.

## Fixed ML method

One unweighted, L2-regularized multinomial logistic hazard model (C=1, lbfgs, seed0) fits 7,972 observed training risk intervals. A train-only scaler transforms nine landmark features: symbol length, vowel/repetition shares, log prior presence, log continuous observed-owner spell, log prior CIK changes, last venue and ADR/REIT indicators. Eight quarter indicators describe forecast time. No names, CIK identifiers, return metadata, existing reuse flags, collision scores or resolver labels enter predictors.

Features come directly from raw prefixes, since compiled observation runs retain metadata from their last observation. Durations are observed-prefix quantities, not true company lifetimes. Missing-CIK observations break a continuous known-owner spell. The ADR/REIT indicators are constant in training and cannot supply learned ADR/REIT effects.

Each quarter has probabilities h_none, h_different and h_same. Starting from S=1, update F_different += S×h_different and S *= h_none. This preserves competing returns. Unknown first-return CIK censors before that interval; seven quarters without a return cannot become a two-year negative. Only known labels enter each horizon's metrics, using the same mask for every model. Complete-case evaluation may be biased if identity missingness is informative.

Baselines use fixed quarterly three-state training frequencies with 0.5 smoothing, pooled or split by symbol length 1–3/4–5. The portable JSON model matches estimator probabilities exactly on its training numerical parity check. Model and baselines were saved before validation/test scoring, and the final score batch ran once.

## Saved test results at eight quarters

| Method | Average precision ↑ | ROC-AUC ↑ | Brier ↓ | Mean estimated risk | Precision in top 10% | Recall in top 10% |
|---|---:|---:|---:|---:|---:|---:|
| Historical pooled rule | 0.0260 | 0.5000 | 0.03208 | 10.81% | 2.60% | 10.04% |
| Historical length rule | 0.0249 | 0.4757 | 0.08506 | 25.79% | 2.45% | 9.45% |
| Logistic competing-risk hazard | 0.0366 | 0.5198 | 0.02666 | 2.23% | 3.70% | 14.29% |

The observed event rate is 2.60%. The predeclared descriptive criterion passes: AP rises and Brier falls versus the historical length rule. However, that rule transfers poorly across eras: it estimates 25.8% average risk on a test set with only 2.6% events. Beating it does not establish a strong forecaster. The pooled rule is also outperformed, but ROC-AUC 0.520 remains near chance.

Paired component bootstrap, 500 saved-score resamples: AP difference versus the length rule has descriptive 95% interval [-0.0012, 0.0476], which includes zero; Brier difference interval [-0.06210, -0.05457]. This does not establish a population improvement or calibration guarantee.

**Additional post-result diagnostic, not a selected model:** always forecasting zero has Brier 0.02602, slightly lower than the model's 0.02666. It cannot rank risk or find any events. This illustrates why a lower Brier against a drifting historical baseline alone is insufficient. Raw accuracy would also reward predicting no events everywhere.

**Decision: retain the saved experimental model; do not promote it to the main resolver or claim reliable operational forecasts.** Better features and new independently frozen future tests are required. These final scores must not select a revised learner or threshold.

## What makes the result difficult and interesting

The event is rare, issuer identity is not security identity, source observations only locate quarterly bounds, and early missing venue/type fields select a different training population. Native-CIK component separation is conservative: one large family of fund/ticker connections is excluded from later partitions after its training appearance. Reservation rules also change over time. These issues explain why credible validation matters more than a high-looking accuracy number.

A separately registered next experiment could add primary corporate-action text, distinguish exchange transfers from new-security issuance, record symbol reservations/releases and use richer original financial disclosures. It needs newly reserved evaluation groups and actual publication clocks. No such improvement has yet been measured.

## Bankruptcy: a separate feasible extension

The authors' public ECL metadata was downloaded and audited: 84,652 eligible annual-report records, 9,143 CIKs and 662 positive filing labels. It includes filing and bankruptcy dates but no text or financial predictors. A text-only/SEC-accounting pilot can avoid WRDS after collecting predictors and auditing label eligibility. Five positive filings occur on the event day; the published train/test overlaps 3,024 CIKs. These require explicit controls. No bankruptcy classifier has been trained. See [the detailed feasibility report](BANKRUPTCY_ML_FEASIBILITY.md).

## Reproduction and preservation

`python scripts/evaluate_reassignment_pilot.py --phase replay` verifies frozen source/code/cohort and saved score arithmetic without fitting or rescoring. `python scripts/report_reassignment_pilot.py` reproduces this report and chart from saved predictions. Preparation/fit refuse overwriting the registered experiment. The initial pre-fit preparation was archived separately before correcting a missing-CIK spell counter and clarifying repeated vacancy episodes; no real model had been fitted at that stage.

Nineteen new focused tests cover causal-prefix features, competing risks, censoring, quarterly gaps, truncated rosters, raw spellings, split closure, label cutoffs and portable probabilities. The full suite passes 590 tests with 0 failures and 0 errors. The XML evidence is at `data/validation/reassignment_pilot_tests.xml`. An independent raw-snapshot scan checks all 3,501 selected endpoints and 7,972 training intervals with zero mismatches. All 175 guarded files across the original release and earlier experiments remain hash-identical. This experiment does not rebuild or replace prior published results.

Outputs: protocol/freeze, raw source audit, all episode statuses, training intervals, portable model, baselines, once-only saved forecasts and complete metrics under `data/experiments/reassignment_pilot_v1/`. Raw vendor rows and staged academic metadata have not been added to a public release or relicensed. AI-assisted research/code and independent automated checks are documented in the shared research journal.

## Academic and primary sources

- [Singer and Willett (1993), It's About Time](https://doi.org/10.3102/10769986018002155): discrete-time hazard methodology; adapted here, not a replication of ticker-reuse results.
- [Therneau, Crowson and Atkinson, Multi-state models and competing risks](https://cran.r-project.org/web/packages/survival/vignettes/compete.pdf): cumulative incidence and competing-event treatment.
- [Shumway (2001), Forecasting Bankruptcy More Accurately](https://doi.org/10.1086/209665): dynamic bankruptcy hazard foundation; no full accounting/market replication here.
- [SEC 2016 symbol-reservation amendment](https://www.sec.gov/files/rules/sro/nms/2016/34-77395.pdf): reservations, voluntary releases and reuse consent. Snapshot absence alone does not reveal legal availability; this historical amendment is not a complete current-rules audit.
- [Massive All Tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers) and [historical security-master limitations](https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master): native historical date-filtered reference fields, blank older fields and retrospective effective-dated records.
- [ECL paper](https://arxiv.org/html/2401.12652v1) and [author resources](https://github.com/henriarnoUG/ECL): separate bankruptcy-label starting point; complete numerical benchmark requires Compustat.

## A short English explanation for class

> Can a stock symbol have a predictable second life? I trained a model to estimate whether an absent symbol would return with a different issuer within two years. I tested it on later periods and separate issuer groups. It found seven of forty-nine events in its highest-ranked ten percent, so the prediction is still weak. The interesting part is learning why: rare events, corporate reorganizations, changing rules and incomplete history. My database makes those limits visible instead of hiding them.
