# Fourth deep continuation: new companies, primary history and honest uncertainty

Generated: 2026-11-14T18:15:10+00:00

A first unseen-filer test exposed weak historical-rename performance and an undersized strict primary sample. A separate development-only refit is assessed on another untouched cohort, while preserving the first results. Primary sources, weak labels, sampling units and family limitations remain distinct.

## A development-only refit on a second untouched test

The single fixed candidate uses the same 38 lexical features, training-only standardization and L2 logistic regression (C=1, lbfgs, max_iter=2000, seed=0), fit only to 444 weak-development pairs in 200 connected units. The threshold stays 0.5; no hyperparameter or feature grid is tried. The hypothesis was informed by the first test, so this is a separate follow-up experiment with a new frozen assessment, not a revision of that test.

Fresh assessment: **433 pairs / 200 connected units / 433 endpoint filers**. It excludes all prior weak development/test components and known aliases plus the complete 512-component primary reservation. No new source downloads are involved; labels are cached SEC current/former-name associations, not independently adjudicated legal truth.

| method                |   pairs |   errors |   error_rate |   precision |   recall |      f1 |     auc |   average_precision |
|:----------------------|--------:|---------:|-------------:|------------:|---------:|--------:|--------:|--------------------:|
| raw_v2                |     433 |      148 |      0.3418  |     0.93333 |    0.28  | 0.43077 | 0.74217 |             0.75259 |
| lexical_v3            |     433 |      160 |      0.36952 |     0.93478 |    0.215 | 0.34959 | 0.71921 |             0.74318 |
| lexical_v3_weakdev_v1 |     433 |      125 |      0.28868 |     0.73292 |    0.59  | 0.65374 | 0.75427 |             0.77518 |

Fixed research criterion: strictly fewer errors than both frozen baselines, with positive recall no lower than lexical_v3. Result: **passed**. This descriptive criterion is not a population risk guarantee; all metric tradeoffs and paired-unit intervals remain in the full experiment report. The code, candidate and new cohort were frozen before its once-only unseal. No further candidate is searched after this result, and production issuer rules are not automatically replaced.

**The tradeoff matters:** versus frozen lexical, total errors fall 160→125 and missed matches 157→82, but false matches rise 3→43. Precision falls 93.48%→73.29% while recall rises 21.50%→59.00%. This is a measured weak-label research gain, not a safer legal-identity decision or a universal model improvement. The distinct versioned artifact is `data/release/name_model_lexical_v3_weakdev_v1.json`, with strict inference through `ticker_afterlife.research_remediation.predict`.

![Development-only candidate and false-match cost](figures/round4_remediation_comparison.png)

[Full separate remediation assessment](../data/experiments/round4_remediation/REPORT.md).

## First locked assessment: failures and feasibility limits

Final confirmation: **policy experiment infeasible strict development**. This is a descriptive check on selected historical companies, not a population guarantee.

Exact cohorts, with pairs, connected sampling units and endpoint filers distinguished:

| partition   | cohort                  |   pairs |   connected_units |   endpoint_filers |   positive_pairs |   negative_pairs |
|:------------|:------------------------|--------:|------------------:|------------------:|-----------------:|-----------------:|
| development | primary                 |       7 |                 7 |                 8 |                6 |                1 |
| development | weak                    |     444 |               200 |               444 |              200 |              244 |
| final_test  | primary                 |      10 |                 7 |                 8 |                9 |                1 |
| final_test  | weak                    |     429 |               200 |               429 |              200 |              229 |
| development | secondary_parent_linked |      10 |                10 |                16 |                4 |                6 |
| final_test  | secondary_parent_linked |       7 |                 7 |                14 |                0 |                7 |

| cohort   | method     |   pairs |   connected_units |   endpoint_filers |   forced_decision_errors |   forced_precision |   forced_recall |   forced_f1 |   forced_auc |   forced_average_precision |
|:---------|:-----------|--------:|------------------:|------------------:|-------------------------:|-------------------:|----------------:|------------:|-------------:|---------------------------:|
| primary  | raw_v2     |      10 |                 7 |                 8 |                        8 |             1      |         0.11111 |     0.2     |      0.66667 |                    0.96265 |
| primary  | lexical_v3 |      10 |                 7 |                 8 |                        9 |             0      |         0       |     0       |      0.88889 |                    0.98889 |
| weak     | raw_v2     |     429 |               200 |               429 |                      145 |             0.9661 |         0.285   |     0.44015 |      0.78188 |                    0.80511 |
| weak     | lexical_v3 |     429 |               200 |               429 |                      159 |             1      |         0.205   |     0.34025 |      0.77937 |                    0.80566 |

The tiny primary test has nine positive pairs and one negative. Its high average precision describes ranking under that selected class mix; it does not rescue the nine errors at the fixed threshold or establish accurate legal decisions.

The original 15,817 benchmark CIKs, cached exact/sorted-core aliases and known legal-successor components are excluded. Development, locked-test, primary and weak samples use disjoint reserved components. Primary cases require actual common-equity exchange-listing evidence plus filer-name identity evidence. Metadata-only weak cases have not all received the same manual stock verification. Neither the publisher nor the time period is independent of all earlier source collection, and complete ultimate-parent separation has not been established.

Strict-primary feasibility is itself a result: before any scores, the minimum development sample was fixed at ten connected units, including at least three positive and three negative units. If source/family exclusions leave fewer, policy selection is declared infeasible and lexical_v3 is retained without searching the margin grid. Zero rows mean unavailable evaluation, not zero errors. Broader parent-linked historical examples, when retained, are descriptive secondary results and cannot rescue this criterion.

## First-study review policy: infeasible

The sole proposed review rule would accept a pair only when raw_v2 and lexical_v3 agree and both are sufficiently far from 0.5. Its grid, objective and coverage floors were fixed before scores, but no abstention rule was selected because strict development was undersized. Both models share training and nested features, so agreement is correlated and scores remain uncalibrated. No classifier was refitted in this first study.

Frozen development decision:

```json
{
  "mode": "retain_lexical_v3",
  "margin": null,
  "development_criterion_passed": false,
  "selection_status": "infeasible_strict_primary_development",
  "reason": "Strict primary development lacks the prespecified ten connected units and/or three units of each label; no margin grid was evaluated and secondary cases were not substituted"
}
```

Retained baseline on the first locked test:

| cohort   |   pairs |   connected_units |   accepted_pairs |   accepted_errors |   coverage |   accepted_error |   accepted_errors_per_all_pairs |   positive_coverage |   negative_coverage |   errors_or_unresolved |
|:---------|--------:|------------------:|-----------------:|------------------:|-----------:|-----------------:|--------------------------------:|--------------------:|--------------------:|-----------------------:|
| primary  |      10 |                 7 |               10 |                 9 |          1 |          0.9     |                         0.9     |                   1 |                   1 |                      9 |
| weak     |     429 |               200 |              429 |               159 |          1 |          0.37063 |                         0.37063 |                   1 |                   1 |                    159 |

Accepted error counts only decided pairs. Rejected pairs remain unresolved; they are included in errors_or_unresolved. Abstention does not improve the underlying classifier's forced-decision F1. A development gain that fails the locked coverage/error checks is reported as unconfirmed without revising the policy. Connected-unit resampling keeps multiple aliases together; 1,000 bootstrap draws describe eligible selected cohorts, with small-sample and zero-event limitations. Intervals are omitted below ten units. Purposeful unit sampling does not imply population pair prevalence or precision.

Results by predeclared case type:

| cohort   | kind                       |   pairs |   forced_decision_errors |   accepted_pairs |   accepted_errors |   rejected_pairs |
|:---------|:---------------------------|--------:|-------------------------:|-----------------:|------------------:|-----------------:|
| primary  | primary_distinct_filer     |       1 |                        0 |                1 |                 0 |                0 |
| primary  | primary_same_filer         |       9 |                        9 |                9 |                 9 |                0 |
| weak     | hash_random_distinct_filer |     200 |                        0 |              200 |                 0 |                0 |
| weak     | near_first_core_token      |      29 |                        0 |               29 |                 0 |                0 |
| weak     | same_cik_former_name       |     200 |                      159 |              200 |               159 |                0 |

Post-test illustrations: up to three lexical forced-classifier errors, one per affected connected unit in frozen primary row order. Policy action shows whether each error remains decided or is deferred. These are descriptive examples, not new training data or a basis for policy revision. Registrant identity is documented in the primary-cohort evidence bundle; a score alone cannot establish the name history.

| a                   | b                     | documented_label   |   p_raw_v2 |   p_lexical_v3 | policy_action   |
|:--------------------|:----------------------|:-------------------|-----------:|---------------:|:----------------|
| TEXAS MICRO INC     | SEQUOIA SYSTEMS INC   | same registrant    |    0.01312 |        0.00291 | decided         |
| Parabel Inc.        | PetroAlgae Inc.       | same registrant    |    0.07154 |        0.03151 | decided         |
| PRESERVER GROUP INC | MOTOR CLUB OF AMERICA | same registrant    |    0.0008  |        0.00219 | decided         |

- TEXAS MICRO INC / SEQUOIA SYSTEMS INC: [SEC registry](https://data.sec.gov/submissions/CIK0000724621.json); [Filed name history, 1998-09-14](https://www.sec.gov/Archives/edgar/data/724621/0000899243-98-001768.txt).
- Parabel Inc. / PetroAlgae Inc.: [SEC registry](https://data.sec.gov/submissions/CIK0000927472.json); [Filed name history, 2013-04-01](https://www.sec.gov/Archives/edgar/data/927472/000143774913003802/parabel_10k-123112.htm).
- PRESERVER GROUP INC / MOTOR CLUB OF AMERICA: [SEC registry](https://data.sec.gov/submissions/CIK0000068480.json); [Filed name history, 2002-03-15](https://www.sec.gov/Archives/edgar/data/68480/000110465902000719/0001104659-02-000719.txt).

## Exploratory diagnosis: a different name-pair task

Positive pairs with no shared retained core token rise from **1.75%** in the old benchmark to **63.50%** in known weak development; median Jaccard overlap changes from 1.00 to 0.00. Old positives are mainly cross-source same-filer descriptions; new positives are current/former filer-name associations. The negative sampling mix changes too. This does not imply all old positives were cosmetic, prove why accuracy fell, or establish a population effect.

The bounded comparison was performed after the first test using only the old frozen pairs and known development data. It uses unchanged normalization and a simple token-set Jaccard formula, with no model calls, new vocabulary, tuning or fresh-test access. It did not change the fixed refit's features or criterion.

![Exploratory name-overlap composition](figures/round4_training_domain_shift.png)

[Diagnostic formulas, source recipes, exclusions and input hashes](ROUND4_TRAINING_DOMAIN_SHIFT.md).

## Broader historical examples: descriptive secondary results

These source-covered filer/name cases are outside the original benchmark CIKs and known aliases, but confirmed or unresolved later parent links prevent a strict novel-family claim. Both secondary partitions are first scored after the decision is frozen. They never enter policy selection, coverage floors, feasibility or final confirmation. Their sample cannot replace missing strict cases.

| cohort                  | method     |   pairs |   connected_units |   endpoint_filers |   positive_pairs |   negative_pairs |   forced_decision_errors |   forced_decision_error |
|:------------------------|:-----------|--------:|------------------:|------------------:|-----------------:|-----------------:|-------------------------:|------------------------:|
| secondary_parent_linked | raw_v2     |       7 |                 7 |                14 |                0 |                7 |                        0 |                       0 |
| secondary_parent_linked | lexical_v3 |       7 |                 7 |                14 |                0 |                7 |                        0 |                       0 |

A negative-only secondary test can count false matches among those negatives; it cannot estimate positive-class recall, positive F1 or ROC-AUC. Conditional class composition is shown above rather than hidden behind an overall score.

![First unseen test, without a selected abstention policy](figures/round4_first_unseen_test.png)

[Full unseen-company report and per-kind diagnostics](../data/experiments/round4_unseen/REPORT.md). The repeatedly inspected earlier benchmark remains archived in [round three](ROUND3_CONTINUATION_REVIEW.md); its results are adaptive research comparisons.

## More primary historical evidence

| table               |   before |   after |   change |
|:--------------------|---------:|--------:|---------:|
| identity            |    70873 |   70873 |        0 |
| tickers             |    56089 |   56089 |        0 |
| events              |   353913 |  354032 |      119 |
| historical_evidence |   387374 |  388751 |     1377 |
| universe            |    95218 |   95427 |      209 |

This continuation adds **1,377 primary-source claims**: **1,319 NASD claims** from **20 additional notices**, plus **58 new NYSE action UUIDs**. It contributes **209 new discovery symbols** against the frozen 95,218-symbol baseline. Claims and symbols include multiple security types and are not counts of operating companies.

The combined historical-document input now contains 12,666 claims: 3,066 primary NASD notice claims and 9,600 weaker 1997 mailing-inventory claims. The exchange input contains 367 accepted UUID claims across bounded samples. All 410 server-reported rows of the October–November 2020 query were obtained; 238 pass strict attribution and symbol checks, while 172 remain quarantined. A terminal API page does not prove complete historical coverage. The unrelated null-date June 2009 row supplies no accepted fact.

![Primary historical expansion](figures/round4_source_expansion.png)

Notice 87-80 has a publisher-asserted 30 December 1987 publication date but describes scheduled additions on 1 December. The two prospective claims are preserved and explicitly flagged as chronology warnings; neither date is silently rewritten. Reported NMS status, pending status, publication, scheduled action and actual exchange trading remain separate facts. These feeds introduce no guessed CIKs, identity votes, automatic ticker boundaries or model labels.

The existing event feed separately changes by 119 rows versus the baseline; this is not attributed to the new discovery claims. GORO's previously resolved 17 July legal effect / 20 July first NYSE American session and the documented HTZ non-use interval continue to pass. [GORO documentary adjudication](ROUND3_GORO_ADJUDICATION.md), [primary sources and commands](SOURCE_REVIEW.md).

New primary-notice catalog (publication dates are publisher-asserted; symbols overlap across notices):

| primary_notice                                                | published_date   |   accepted_claims |   distinct_symbols |
|:--------------------------------------------------------------|:-----------------|------------------:|-------------------:|
| [85-76](https://www.finra.org/rules-guidance/notices/85-76)   | 1985-11-12       |                35 |                 34 |
| [85-78](https://www.finra.org/rules-guidance/notices/85-78)   | 1985-11-25       |                44 |                 43 |
| [85-83](https://www.finra.org/rules-guidance/notices/85-83)   | 1985-12-10       |                33 |                 33 |
| [85-88](https://www.finra.org/rules-guidance/notices/85-88)   | 1985-12-31       |                62 |                 59 |
| [86-75](https://www.finra.org/rules-guidance/notices/86-75)   | 1986-10-30       |                67 |                 65 |
| [86-78](https://www.finra.org/rules-guidance/notices/86-78)   | 1986-11-13       |                72 |                 70 |
| [86-84](https://www.finra.org/rules-guidance/notices/86-84)   | 1986-11-26       |                27 |                 27 |
| [86-86](https://www.finra.org/rules-guidance/notices/86-86)   | 1986-12-15       |                33 |                 33 |
| [87-74](https://www.finra.org/rules-guidance/notices/87-74)   | 1987-11-12       |                42 |                 39 |
| [87-81](https://www.finra.org/rules-guidance/notices/87-81)   | 1987-12-09       |                26 |                 23 |
| [87-80](https://www.finra.org/rules-guidance/notices/87-80)   | 1987-12-30       |                31 |                 28 |
| [87-86](https://www.finra.org/rules-guidance/notices/87-86)   | 1987-12-30       |                61 |                 53 |
| [88-71](https://www.finra.org/rules-guidance/notices/88-71)   | 1988-09-01       |               102 |                 95 |
| [88-79](https://www.finra.org/rules-guidance/notices/88-79)   | 1988-10-01       |                73 |                 69 |
| [88-94](https://www.finra.org/rules-guidance/notices/88-94)   | 1988-11-01       |               120 |                113 |
| [88-102](https://www.finra.org/rules-guidance/notices/88-102) | 1988-12-01       |               101 |                 93 |
| [94-77](https://www.finra.org/rules-guidance/notices/94-77)   | 1994-09-01       |               110 |                102 |
| [94-87](https://www.finra.org/rules-guidance/notices/94-87)   | 1994-10-01       |                92 |                 90 |
| [94-91](https://www.finra.org/rules-guidance/notices/94-91)   | 1994-11-01       |               101 |                 96 |
| [94-100](https://www.finra.org/rules-guidance/notices/94-100) | 1994-12-01       |                87 |                 82 |

## Academic basis and replication limits

[Peeters, Der and Bizer, WDC Products (EDBT 2024)](https://arxiv.org/abs/2301.09521) motivates evaluating generalization to unseen entities separately from familiar entities. This project adapts that evaluation concern to issuer names; it does not reproduce their product dataset, matchers or reported performance.

[El-Yaniv and Wiener (JMLR 2010)](https://jmlr.org/papers/v11/el-yaniv10a.html) formalizes the risk/coverage tradeoff in selective classification. Our fixed agreement-margin gate is a practical experiment, not their noise-free algorithm or its guarantees. [Liang, Peng and Sun (TMLR 2024)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12470254/) studies selective classification under distribution shifts; its deep-model results are not evidence that this name matcher is robust. The historical-domain shift and both class coverages remain visible here.

## Reproduction and validation

Full suite: **527 passed**, 0 failures, 0 errors, 0 skips. Release audit: **0 invariant errors**, **140,326 warning occurrences** retained. Existing unknown dates and unconfirmed events are not relabelled as verified.

The pipeline rebuilds from cached sources, verifies input fingerprints, repeats temporal probes and tests an offline wheel installation outside the checkout. Installed lexical scores and the frozen research policy agree with the checkout on synthetic names; packaging never rescores real locked-test rows. The frozen decision, source/model/cohort hashes and once-only test-unseal markers are retained. Routine replay verifies saved predictions; it never fits, retunes or decrypts the test again.

```powershell
python scripts/run_research_pipeline.py --research-round 4 --phase all
python scripts/summarize_round4.py
```

Source acquisition and primary adjudication are separate recorded procedures. The above replay needs the completed saved evaluation and unchanged caches. New final-test experiments require fresh companies and a new protocol. [Append-only research journal](RESEARCH_JOURNAL.md).
