# Third deep continuation — primary evidence and measured ML improvement

Generated: 2026-11-14T15:22:37+00:00

GORO's successor first NYSE American session is now adjudicated as **20 July 2026**, distinct from its **17 July legal merger**. New primary historical claims expand the database, and one registered lexical feature block improves the paired research benchmark. Contrary evidence, negative model results and missing publication clocks remain visible.

## Rebuilt release

| table               |   before |   after |   change |
|:--------------------|---------:|--------:|---------:|
| identity            |    70873 |   70873 |        0 |
| tickers             |    56089 |   56089 |        0 |
| events              |   353661 |  353913 |      252 |
| historical_evidence |   385713 |  387374 |     1661 |
| universe            |    95003 |   95218 |      215 |

The acquisition adds **1,661 primary-source claims** and **215 previously unevidenced symbols** against the frozen 95,003-symbol baseline. These are symbols and claims across multiple security types, not company counts or complete US coverage.

The event export separately refreshes 252 records from the existing change_pages input, updated before the core freeze. New discovery claims create no automatic boundary events.

## Resolving GORO with the right records

A signed July 17 NYSE American certificate approves Goldgroup's listing/registration. The named exchange action pair then identifies Goldgroup's GORO New Listing and Gold Resource's GORO suspension before the July 20 open. The exchange's own execution file records **572,162 GORO venue shares** on July 20. It contains no CIK or CUSIP: issuer attribution comes from the named action pair, certificate and Form 8-A, rather than the ticker alone.

[Signed exchange certificate](https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf), [named exchange action records](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100), [actual execution file](https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt).

The succession filing's contrary listing-eligibility paragraph remains cached unchanged. Direct exchange records adjudicate the first session; no explanation or issuer correction of that paragraph was found. API update timestamps are not verified publication times, and the exact first-print time is unknown. [Full documentary adjudication](ROUND3_GORO_ADJUDICATION.md).

![GORO date meanings](figures/round3_goro_clocks.png)

The main issuer resolver follows its existing **legal end-of-day** contract, so its successor period now begins July 17 instead of the former July 27 snapshot boundary. That does not assert Goldgroup traded as GORO on July 17. The separate security layer represents the after-close share conversion, July 20 trading start, old suspension and later July 31 administrative removal. Old Gold Resource survives as a subsidiary; conversion is not corporate dissolution. Bounded old/new sessions retain blank trade-level CUSIPs despite separately dated class disclosures. No weekend ticker-gap claim is invented.

## Historical expansion and acquisition limits

Twenty new NASD notices were acquired; 19 yield **1,352 claims / 1,225 symbols** and one policy-only notice is rejected. The new batch has 582 reported NMS entries, 449 NMS-status deletions, 294 change-role claims, 24 pending claims and three scheduled additions. It contributes all **215 new discovery symbols**. Original fixed-width, ambiguous-symbol and wrapped-row quarantines remain. NMS deletion is not exchange delisting; publication, announced action and actual execution are different clocks.

The separate NYSE sample contributes **309 claims / 295 already-evidenced symbols**. Six pages return 465 rows; 156 are quarantined: 153 ambiguous or complex symbols and three occurrences of an unrelated undated MYND record. The 2020 sample deliberately stops at 300 returned rows of 410 server-reported rows. The June 2009 query has zero accepted facts, not evidence of no actions. NYSE update timestamps stay separate from unknown original publication dates. None of these new document facts supplies guessed CIKs, identity votes, automatic boundary events or ML labels. [Source review](SOURCE_REVIEW.md).

![Bounded primary-source expansion](figures/round3_source_expansion.png)

## One predeclared ML extension

Ten stateless symmetric character/token multiset and initialism comparisons extend raw_v2. The same learners, fixed 0.5 thresholds, frozen 20,604 pairs and 15 issuer-disjoint splits are used. All 13 inspected diagnostic rows are excluded from every training fit; the primary comparison contains 20,591 weak-label pairs. This is adaptive reuse of an inspected benchmark, not a new independent generalization estimate.

| feature_set   | model    |     n |   errors |   precision |   recall |      f1 |   avg_precision |
|:--------------|:---------|------:|---------:|------------:|---------:|--------:|----------------:|
| raw_v2        | logistic | 20591 |      884 |     0.93145 |  0.96214 | 0.94655 |         0.97561 |
| raw_v2        | boosting | 20591 |      647 |     0.95939 |  0.96116 | 0.96027 |         0.96261 |
| lexical_v3    | logistic | 20591 |      776 |     0.94092 |  0.96521 | 0.95291 |         0.97862 |
| lexical_v3    | boosting | 20591 |      608 |     0.96252 |  0.96275 | 0.96264 |         0.95679 |

Logistic corrects 150 previous errors while introducing 42; boosting corrects 94 and introduces 55. Both meet the fixed research criterion of higher primary F1 and fewer errors. The portable logistic artifact is `data/release/name_model_lexical_v3.json`, with strict inference through `ticker_afterlife.research_lexical.predict(model, a, b)`. Production resolver rules are unchanged; primary documentary facts correct GORO.

**Negative results matter:** boosting average precision falls 0.96261→0.95679, and its 13-row post-hoc diagnostic disagreements rise 3→4. Logistic's very-high-margin accepted error improves slightly with lower coverage, including lower positive-class coverage. Scores remain uncalibrated; no universal improvement or deployment guarantee is claimed.

| feature_set   | model    |   n |   errors |
|:--------------|:---------|----:|---------:|
| raw_v2        | logistic |  13 |        6 |
| raw_v2        | boosting |  13 |        3 |
| lexical_v3    | logistic |  13 |        5 |
| lexical_v3    | boosting |  13 |        4 |

![Paired lexical experiment](../data/experiments/round3_ml/feature_comparison.png)

[Christen (2006)](https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf) and [Cohen, Ravikumar and Fienberg (2003)](https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf) motivate character/token name comparisons. This adapts a generic feature block; it does not replicate their datasets or corpus-weighted algorithms. [Full current results](RESULTS.md).

## Validation and reproduction

- Full suite: **472 passed**, 0 failures, 0 errors, 0 skips.
- Release audit: **0 invariant errors**; 140,324 warning occurrences retained in [data quality](DATA_QUALITY.md).
- Documentary validator checks 27 GORO source hashes, two named exchange actions and four venue-execution records. Source validators reproduce accepted NASD/NYSE rows and quarantine boundaries.
- Scalar/bulk GORO legal queries agree, July 20/21 security probes pass, and the previous HTZ exclusion remains enforced. 300 deterministic interval probes are rerun.
- A code wheel installs offline outside the checkout. The resolve, security_history, assess_security and audit_security entry points and GORO's new episode pass. Uncalibrated lexical model scores match the checkout within 1e-12 when only release data are restored.
- Dated pipeline logs retain failed steps, source-input fingerprints and a successful core checkpoint for reports-only retries. Prior releases/reports and the [append-only journal](RESEARCH_JOURNAL.md) remain available.

Reproduce from the verified caches:

```powershell
python scripts/run_research_pipeline.py --phase all
python scripts/summarize_round3.py
```

The pipeline performs no source download or external publication. Source acquisition and raw-cache validation remain separate, documented commands. A failed report can be retried with `--phase reports` after a successful unchanged core checkpoint.
