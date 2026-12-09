# Ticker Afterlife — fifth continuation

Generated from verified saved outputs on 2026-11-14T20:21:22+00:00. No fitting, selection, prediction or test decryption occurs during report regeneration.

## Main result

The fixed criterion is not confirmed for adoption; the result is retained without post-test revision. On the SAME fresh test, false matches change **40 → 27**, missed matches **100 → 104**, and recall **50.0% → 48.0%**. Both methods decide every pair. Precision changes 71.4% → 78.0%.

![Paired errors and recall](figures/round5_precision_comparison.png)

| method                  |   fp |   fn |   precision |   recall |       f1 |      auc |   average_precision |
|:------------------------|-----:|-----:|------------:|---------:|---------:|---------:|--------------------:|
| Frozen adapted LR       |   40 |  100 |    0.714286 |     0.5  | 0.588235 | 0.693618 |            0.737817 |
| Predeclared LR fallback |   27 |  104 |    0.780488 |     0.48 | 0.594427 | 0.723772 |            0.76459  |

The predeclared final conditions are separate; all must pass:

| condition                          | passed   |
|:-----------------------------------|:---------|
| Strictly fewer false matches       | True     |
| Recall at least same-test baseline | False    |
| Recall at least 0.59               | False    |
| Both methods decide every pair     | True     |

The previous 433-pair assessment remains unchanged: adapting the old model improved recall to 0.59 but produced 43 false matches. That finding motivated this follow-up. Counts from different test cohorts are not a paired performance comparison. The [round-four report](ROUND4_CONTINUATION_REVIEW.md) also retains the failed earlier primary and weak-company tests.

## Sources and database preservation

Added **1,827** attributed publication claims from **14** additional accepted notices. Published historical evidence grows **388,751 → 390,578**. The new claims contain **116** symbols absent from the frozen 95,427-symbol discovery inventory. All prior published rows and all 12,666 prior document-input rows retain their literal fields and multiplicity under the stated unknown-value policy.

![Historical evidence expansion](figures/round5_source_expansion.png)

These are original NASD notices hosted by FINRA. Publication, action and retrieval clocks remain separate. Index timestamps are cross-checked against article publication/notice numbering; conflicting dates stay quarantined. A capitalization-only heading fix recovers valid notices without relaxing the notice-number boundary. No CIK, legal-identity vote, ticker lifetime or ML label is inferred from these additions.

One additions-date column in notice 96-21 mixes numeric date ordering: 82 publication/name/ticker claims are retained with blank action dates and `quarantined_numeric_date_order`. Original date strings remain in row-level quarantine and raw HTML. Five malformed dates stay excluded. Three 1994 notice-numbered documents reached through a 1995 index conflict with their asserted dates and are rejected. Nothing is silently flipped or interpreted as a genuine prospective schedule.

| document_id   | published_date   |   claims | primary_source                                                      |
|:--------------|:-----------------|---------:|:--------------------------------------------------------------------|
| nasd_95-108   | 1995-12-01       |      161 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-108) |
| nasd_95-18    | 1995-03-01       |       97 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-18)  |
| nasd_95-31    | 1995-04-01       |       96 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-31)  |
| nasd_95-40    | 1995-05-01       |      107 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-40)  |
| nasd_95-52    | 1995-06-01       |      104 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-52)  |
| nasd_95-57    | 1995-07-01       |      133 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-57)  |
| nasd_95-71    | 1995-08-01       |      161 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-71)  |
| nasd_95-78    | 1995-09-01       |      110 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-78)  |
| nasd_95-92    | 1995-10-01       |      102 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-92)  |
| nasd_95-99    | 1995-11-01       |      155 | [FINRA notice](https://www.finra.org/rules-guidance/notices/95-99)  |
| nasd_96-06    | 1996-01-01       |      189 | [FINRA notice](https://www.finra.org/rules-guidance/notices/96-06)  |
| nasd_96-12    | 1996-02-01       |      119 | [FINRA notice](https://www.finra.org/rules-guidance/notices/96-12)  |
| nasd_96-21    | 1996-03-01       |      149 | [FINRA notice](https://www.finra.org/rules-guidance/notices/96-21)  |
| nasd_96-30    | 1996-04-01       |      144 | [FINRA notice](https://www.finra.org/rules-guidance/notices/96-30)  |

Raw pages, receipts, rejected candidates and offline preservation checks are retained in `data/raw/continuation/2026-11-14-round5-historical/`. The old NYSE sample is preserved; this round does not acquire new NYSE actions. Exact row preservation establishes stored consistency, not completeness or historical truth.

The derived event table separately changes by **+26** rows versus the frozen release. The `change_pages` input already differed from the last round-four checkpoint when round five began, and stayed unchanged through this rebuild. This is a pre-existing feed refresh, not an effect of the new NASD claims. Its current bytes and comparison are preserved under `data/raw/continuation/2026-11-14-round5-root/preexisting_input_refresh/`.

## Training, validation and unseen companies

| partition   |   rows |   units |   companies |   positive_pairs |   negative_pairs |
|:------------|-------:|--------:|------------:|-----------------:|-----------------:|
| training    |   1317 |     600 |        1317 |              600 |              717 |
| validation  |    424 |     200 |         424 |              200 |              224 |
| locked_test |    428 |     200 |         428 |              200 |              228 |

Training additionally reuses only the original **444** weak-development pairs: **1761** total pairs in **800** training units. New training and validation come from one deterministic unused original development stream (first 600 and next 200 units); test uses 200 sampling units from the unused original locked partition, spanning 428 endpoint CIKs/known components. Every endpoint stays in its partition. One current/former-name positive and one hash-random distinct-filer negative are created per unit, plus an available same-first-token control.

All earlier weak development/test components, the previous fresh remediation cohort, the original benchmark exclusion closure, the entire 512-component primary reservation and all cached alias keys are excluded from NEW cohorts. Training/validation/test ownership is checked by role and unit; a shared unit string cannot bypass partition separation. The frozen input/output hashes and canonical encrypted test digest are verified before and after release. The private key was persisted outside the workspace before encryption.

Labels mean cached SEC filer-name association, not unchanged legal business or security identity. A distinct CIK control is not a complete adjudication of ultimate corporate family. Source/publisher and time independence are not established. These purposeful samples do not estimate market class prevalence.

## Fixed model family and validation-only choice

All models use the same 38 lexical_v3 name features. Identifier, CIK, component and alias-exclusion metadata never become features. LR uses a training-only StandardScaler, L2 C=1, lbfgs, max_iter=2000 and seed 0. Gradient boosting fixes 150 estimators, rate 0.05, depth 2, minimum leaf 25. Extra trees fixes 300 estimators, depth 8, minimum leaf 10, all features, no bootstrap. Remaining parameters and numerical environment are frozen in the protocol.

Exactly 91 thresholds (0.05 to 0.95 by 0.01) per learner are evaluated on validation. Eligibility requires recall ≥ max(0.65, baseline validation recall + 0.02) = **0.650** and fewer validation FP than baseline. Choose minimum FP, then higher recall, LR/GB/ET order, then higher threshold. There were **0** eligible points. Selected **lr**, threshold **0.50**; status `infeasible_validation_constraints_descriptive_fallback`. No refit uses validation. An infeasible choice has a predeclared LR/0.5 descriptive fallback, never an adoption claim.

![Validation-only operating frontier](figures/round5_validation_frontier.png)

The failure is not solely the conservative 0.65 development buffer: across the fixed three learners, the highest validation recall with fewer FP than baseline is 0.575, below even the absolute 0.59 final floor. At recall ≥0.65, minimum FP is 53 for LR, 56 for boosting and 58 for extra trees, versus baseline 39. These are descriptive saved-grid observations, not a relaxed rule or a new selection.

The three model files, choice, threshold, protocol, code, environment and cohort were frozen before root's hash-bound once-only release authorization. Only the chosen candidate and frozen adapted baseline were scored on the test. Other new learners were not tried on final data. Replay checks saved scores and arithmetic; it never predicts real final rows again.

## Error types and uncertainty

| kind                       | method             |   pairs |   fp |   fn |   tp |   tn |
|:---------------------------|:-------------------|--------:|-----:|-----:|-----:|-----:|
| same_cik_former_name       | adapted_baseline   |     200 |    0 |  100 |  100 |    0 |
| same_cik_former_name       | selected_candidate |     200 |    0 |  104 |   96 |    0 |
| hash_random_distinct_filer | adapted_baseline   |     200 |   38 |    0 |    0 |  162 |
| hash_random_distinct_filer | selected_candidate |     200 |   21 |    0 |    0 |  179 |
| near_first_core_token      | adapted_baseline   |      28 |    2 |    0 |    0 |   26 |
| near_first_core_token      | selected_candidate |      28 |    6 |    0 |    0 |   22 |

The aggregate FP reduction hides a weaker hard-control result: hash-random negative FP falls 38→21, while shared-first-token negative FP rises 2→6. Missed current/former-name associations rise 100→104. The total FP gain therefore does not establish better resolution of similarly named companies.

| effect_candidate_minus_baseline   |      point |      lower |     upper |
|:----------------------------------|-----------:|-----------:|----------:|
| fp_count_difference               | -13        | -23        | -3.975    |
| fpr_difference                    |  -0.057018 |  -0.101438 | -0.016586 |
| recall_difference                 |  -0.02     |  -0.06     |  0.02     |
| error_rate_difference             |  -0.021028 |  -0.047962 |  0.00462  |

Intervals are descriptive paired connected-unit percentile bootstraps (1,000 resamples, seed 20261115). Positive/negative pairs belonging to one unit move together. They describe this chosen weak-label sample and do not establish a population guarantee, calibrated confidence, or legal-identity safety. The recall interval includes zero; that does not establish noninferiority or convert the failed observed recall-preservation requirement into a pass.

## Academic method context

[Tong, Feng and Li (Science Advances, 2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623/) motivates making unequal error costs explicit. Its NP umbrella algorithm is **not implemented here**: our empirical validation constraint does not inherit its finite-sample population type-I-error guarantee. The controlled goal is to reduce observed false matches while retaining observed recall.

[Saito and Rehmsmeier (PLOS ONE, 2015)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) motivates showing precision–recall alongside ROC summaries in imbalanced settings. We retain confusion counts, prevalence, ROC-AUC and AP rather than treating a single metric as sufficient. Sample precision depends on the pair construction and cannot be transported directly to all candidate issuer matches.

## Reproduction and release checks

Full suite: **571 passed**, zero failures/errors/skips. Release quality: **0 errors, 140,408 warnings**. The warnings remain visible in [DATA_QUALITY](DATA_QUALITY.md). Primary-source, previous fresh-cohort, new-cohort and historical-preservation validators pass. Installed-wheel inference matches checkout scores and decisions on synthetic names; packaging does not rescore real final rows.

```text
python scripts/run_research_pipeline.py --research-round 5 --phase all
python scripts/summarize_round5.py
```

Routine reproduction replays the completed frozen round-four/five candidates without retraining/reselection or locked-test decryption. The original baseline diagnostics still run their existing deterministic fits. This summary generator itself performs no fits or predictions. Logs and current release fingerprints: `data/validation/round5/latest_reports_run.json` (or `latest_all_run.json` for combined runs); scorer artifacts: `data/experiments/round5_precision/`; cohort source validation: `precision_cohort_validation.json` in the selected run directory.

Wheel SHA256: `cf782c399d2aa114e95a73026eb4bb4215bf823e98561359cb7b7094941f21e1`. Selected model SHA256: `1b7e062baf2e983497b14f4a855a571765078a334e46407fcaf80ee454f9b925`. No automatic production issuer-rule replacement follows this research result.

All prior models and reports are preserved. The main remaining gaps are primary-adjudicated unseen rename/reuse examples, independently sourced controls, ultimate-parent genealogy, realistic candidate-generation prevalence, and a future fully frozen external source/time test.
