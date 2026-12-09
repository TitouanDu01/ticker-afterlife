# Second deep continuation — Ticker Afterlife

This is the second milestone's historical report. Its unresolved GORO finding
is superseded by [the third-round exchange adjudication](ROUND3_GORO_ADJUDICATION.md).
Current results are in [the third continuation](ROUND3_CONTINUATION_REVIEW.md).

Generated: 2026-11-14T12:59:07+00:00

The continuation adds historical document evidence, corrects seven legal-issuer handoffs, enforces a documented Hertz ticker gap, and improves a versioned research name matcher. The new document facts and adjudication labels are kept outside ML training. The paired experiment also excludes the 13 original diagnostic rows from every fit; the original baseline retains its earlier training design.

## Rebuilt database

| table               |   before |   after |   change |
|:--------------------|---------:|--------:|---------:|
| identity            |    70874 |   70873 |       -1 |
| tickers             |    56089 |   56089 |        0 |
| events              |   353103 |  353661 |      558 |
| historical_evidence |   375718 |  385713 |     9995 |
| universe            |    94705 |   95003 |      298 |

The new documents add **298 previously unevidenced symbols** against the frozen 94,705-symbol baseline. Counts include multiple security types and weaker evidence; they do not measure market completeness, new companies or confirmed delistings. Event changes refresh pre-existing stored inputs; the newly acquired documents add no boundary events.

## Historical acquisition

The integrated evidence contains **9,995 claims covering 9,844 symbols**: 9,600 simple-symbol rows in a 7 April 1997 mailing-list inventory and 395 primary NASD claims from six notices published in 1984, 1989 and 1993. Seven publication days span 29 May 1984 to 7 April 1997. 381 claims preserve a separate announced/reported action date; pending actions retain an unknown date. 167 spaced class/warrant fields and three unrelated routing tables remain quarantined.

Publication, observation and action dates stay distinct. NMS-status deletion does not mean exchange delisting. The new sources contribute neither CIKs nor identity votes, corporate-action events or ML truth labels. Redistributability is not established merely by public access. [Source review and primary links](SOURCE_REVIEW.md).

## Reuse adjudication and identity corrections

The 13 inspected weak-negative examples reduce to eight distinct legal-issuer transactions. Seven safe dates are integrated using predecessor and successor primary filings. These are legal end-of-day identities, not independently verified first trading sessions.

| ticker   | baseline   | rebuilt    | legal_effective_date   |
|:---------|:-----------|:-----------|:-----------------------|
| CBAT     | 2026-07-02 | 2026-06-23 | 2026-06-23             |
| DMRC     | 2026-05-20 | 2026-05-15 | 2026-05-15             |
| NVRI     | 2026-06-03 | 2026-06-01 | 2026-06-01             |
| REAX     | 2026-08-31 | 2026-08-24 | 2026-08-24             |
| UROY     | 2026-08-04 | 2026-07-27 | 2026-07-27             |
| XOM      | 2026-07-09 | 2026-07-01 | 2026-07-01             |
| XPRO     | 2026-07-15 | 2026-07-13 | 2026-07-13             |

![Seven legal handoff corrections](figures/round2_legal_handoffs.png)

**GORO remains unresolved at the trading boundary.** The July 17 legal merger is documented, but its succession filing, contemporaneous ticker branding and later retrospective listing statement disagree. No automatic transition or ticker gap is forced. Its stored 2026-07-24 / 2026-07-27 snapshot boundary is not verified adjudication. [Document packet and conflict](ROUND2_REUSE_ADJUDICATION.md).

The HTZ/CIK 1657853 exclusion, 30 October 2020 through 8 November 2021, now constrains the main identity reconstruction as well as the separate security layer. Exact and possible windows are clipped after CIK enrichment. Both scalar and batch queries abstain inside the gap, while other owners and alternative tickers remain unaffected. An earlier-cutoff edge found in review was corrected so the splitter cannot create a successor after its cutoff.

| ticker   | date       | baseline_status   | rebuilt_status   | security_status       |
|:---------|:-----------|:------------------|:-----------------|:----------------------|
| HTZ      | 2020-10-29 | ok                | ok               | transition_day        |
| HTZ      | 2020-10-30 | ok                | unknown          | transition_day        |
| HTZ      | 2021-04-01 | ok                | unknown          | documented_symbol_gap |
| HTZ      | 2021-11-08 | ok                | unknown          | transition_day        |
| HTZ      | 2021-11-09 | ok                | ok               | transition_day        |

## Measured ML improvement

One registered block of 17 raw-name comparison features retains original numeric, legal-form, class and suffix information. The same learners, fixed thresholds, frozen pairs and 15 issuer-disjoint splits compare both representations. All 13 inspected diagnostic rows are excluded from every training fit for both. The primary comparison has 20,591 pairs.

| feature_set   | model    |     n |   errors |   precision |   recall |      f1 |   avg_precision |
|:--------------|:---------|------:|---------:|------------:|---------:|--------:|----------------:|
| baseline      | logistic | 20591 |     1043 |     0.91865 |  0.95648 | 0.93719 |         0.97062 |
| baseline      | boosting | 20591 |      932 |     0.93386 |  0.95292 | 0.9433  |         0.95887 |
| raw_v2        | logistic | 20591 |      884 |     0.93145 |  0.96214 | 0.94655 |         0.97561 |
| raw_v2        | boosting | 20591 |      647 |     0.95939 |  0.96116 | 0.96027 |         0.96261 |

Boosting corrects 409 previous errors while introducing 124; logistic corrects 269 and introduces 110. Thus neither extension improves every pair. The versioned portable logistic research model is `data/release/name_model_raw_v2.json`; the production resolver keeps its existing rules. Scores remain uncalibrated. The 13 post-hoc cases are diagnostic, never an independent holdout or a basis for threshold selection.

![Same-pair feature comparison](../data/experiments/round2_ml/feature_comparison.png)

Cached OOF results are checked against pair values, labels, folds, feature schema, excluded training counts and hashes. The original fitting implementation is preserved; a validation-only amendment verifies unchanged training definitions. Saved-model inference rejects malformed schemas, array dimensions, nonfinite parameters and invalid scales. [Full evaluation and academic sources](RESULTS.md).

## Validation and reproducibility

- Full suite: **439 passed**, 0 failures, 0 errors, 0 skips.
- Rebuilt release gate: **0 invariant errors**, 140,322 warning occurrences. Warnings remain visible in [data quality](DATA_QUALITY.md).
- Adjudication validator verifies all 40 raw-document/snapshot hashes and eight short primary excerpts.
- Seven legal handoffs, both Hertz resolver paths and the frozen baseline hashes pass integration assertions.
- Independent review reproduces all 9,995 source facts, checks all 12 raw-file hashes and 214 explicit raw action-date cells, and runs 300 multi-gap interval probes.
- Offline wheel build/install and all four public issuer/security API entry points pass outside the checkout; SHA-256 `269273c2d91fb1549b185f19aa5361d9fa34ae1ae199021a3612304aef8400e9`.
- [Structured research journal](RESEARCH_JOURNAL.md) retains previous results, failed access and corrective decisions.

Reproduce from the existing cached inputs:

```powershell
$env:TICKER_AFTERLIFE_PROGRESS='1'
python scripts/build_release.py
python scripts/build_security.py
python scripts/build_universe.py
python scripts/check_quality.py
python scripts/evaluate_ml_round2.py
python scripts/evaluate.py
python scripts/evaluate_delistings.py
python scripts/plot_security_history.py
python scripts/source_diagnostics.py
python scripts/write_status.py
python scripts/validate_round2_reuse_adjudication.py
python scripts/check_identity_gap_intervals.py
python -m pytest -q --junitxml=data/validation/round2_pytest.xml
python scripts/check_wheel_portability.py --output data/validation/round2/wheel_portability.json
python scripts/summarize_round2.py
```

The acquisition and experiment caches are required for these exact comparisons. A full core rebuild is deliberately separate from document downloading. None of these results establishes a complete security master, information available in real time, or independent legal-identity accuracy.
