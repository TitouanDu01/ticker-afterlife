# Results

Generated: 2026-11-16T17:31:08+00:00

These are retrospective identity checks. They do not establish that historical identities were known at the time, and the small gold set is a smoke test, not an estimate of population accuracy.

## 16 November 2026: fresh small-ML and graph pilot

[Full experiment, protocol, exact metrics and figure](GRAPH_ML_PILOT_20261116.md).
On 815 newly eligible SEC literal-name nodes from 766 CIKs, all 331,705 pairs
contain only 57 weak same-CIK positives. The unchanged 11-feature logistic
matcher finds 21 positives and 1,984 false matches (precision 1.05%, recall
36.84%); the unchanged fuzzy rule finds 19 positives and 629 false matches
(precision 2.93%, recall 33.33%). Zero models were fitted or selected.

At the same 20-edge review budget, combined bridge/confidence withdrawal
reduces rule-implied false pairs 5,513 to 3,472 without losing true implied
pairs, versus 5,407 false pairs under confidence-only withdrawal. On the ML
graph it reduces 60,948 false implied pairs to 43,990 but loses 3 of 27 true
implied pairs; confidence-only retains all 27. Thus the **predeclared joint
graph criterion FAILS**. All queues find 20/20 source-disagreeing direct edges,
so error-discovery yield does not improve. These are source-derived name-family
labels, not primary legal/security truth or market-wide precision; only 41 CIKs
have multiple names. No canonical data/model was changed and all 385 frozen
artifacts remain unchanged. The earlier release checks and experiments below
retain their original scopes.

## 1. Gold cases: 18 / 18 correct

| ticker   | date       | status   | got                                       | correct   | why                                              |
|:---------|:-----------|:---------|:------------------------------------------|:----------|:-------------------------------------------------|
| S        | 2004-06-01 | ok       | SEARS ROEBUCK CO                          | True      | ticker reused three times                        |
| S        | 2010-06-01 | ok       | Sprint  Corporation                       | True      | ticker reused three times                        |
| S        | 2024-06-03 | ok       | SentinelOne, Inc.                         | True      | ticker reused three times                        |
| T        | 2004-06-01 | ok       | A T & T CORP (NEW)                        | True      | old AT&T before the SBC merger                   |
| T        | 2010-06-01 | ok       | AT&T INC.                                 | True      | SBC took the T ticker in 2005                    |
| GM       | 2008-06-02 | ok       | GENERAL MOTORS CORP                       | True      | old GM before bankruptcy                         |
| GM       | 2012-06-01 | ok       | General Motors Co                         | True      | new GM after the 2010 IPO                        |
| FB       | 2015-06-01 | ok       | Meta Platforms, Inc. Class A Common Stock | True      | FB became META in 2022                           |
| META     | 2023-06-01 | ok       | Meta Platforms, Inc.                      | True      | FB became META in 2022                           |
| DELL     | 2012-06-01 | ok       | DELL INC                                  | True      | Dell taken private in 2013                       |
| DELL     | 2019-06-03 | ok       | Dell Technologies Inc.                    | True      | Dell Technologies relisted 2018                  |
| GOOG     | 2012-06-01 | ok       | Google Inc.                               | True      | Google before Alphabet                           |
| GOOG     | 2017-06-01 | ok       | Alphabet Inc.                             | True      | Alphabet holding company from 2015               |
| KO       | 2010-06-01 | ok       | COCA COLA CO                              | True      | stable control case                              |
| XOM      | 2026-09-01 | ok       | ExxonMobil Holdings Corp                  | True      | holding-company reorganization in 2026 (new CIK) |
| TWTR     | 2016-06-01 | ok       | Twitter, Inc.                             | True      | delisted 2022 after acquisition                  |
| HPQ      | 2016-06-01 | ok       | HP INC                                    | True      | Hewlett-Packard split in 2015                    |
| X        | 2012-06-01 | ok       | United States Steel Corporation           | True      | single-letter ticker                             |

## 2. Name matching: research comparisons and original baseline

Versioned research representations are compared on identical frozen pairs and issuer splits within each experiment. Earlier experiments and the original baseline are retained for reproducibility. These models compare names; historical legal identity still requires dated evidence. Scores are not calibrated probabilities.

### Latest assessment: the false-match and recall tradeoff

Round five addresses the previous refit's false-match cost. It uses the same 38 name features, 444 legacy training pairs plus 600 new training units, 200 separate validation units and 200 locked test units. Known components and all cached aliases are separated and earlier evaluation cases and the entire primary reservation are excluded from the new cohorts.

Three fixed learners and 91 thresholds per learner were compared on validation only. Selected learner: **lr**, threshold **0.50**. The candidate was frozen without refitting on validation; only that candidate and the frozen adapted LR baseline were assessed once on the new test.

| method             |   pairs |   fp |   fn |   precision |   recall |      f1 |     auc |   average_precision |
|:-------------------|--------:|-----:|-----:|------------:|---------:|--------:|--------:|--------------------:|
| adapted_baseline   |     428 |   40 |  100 |     0.71429 |     0.5  | 0.58824 | 0.69362 |             0.73782 |
| selected_candidate |     428 |   27 |  104 |     0.78049 |     0.48 | 0.59443 | 0.72377 |             0.76459 |

Strict final criterion **not passed**: fewer false positives than the baseline on this same test, recall at least its recall and at least 0.59, with full coverage. Validation selection status: `infeasible_validation_constraints_descriptive_fallback`. No candidate is reselected after this result.

These are constructed SEC filer-name associations, not primary adjudications of legal or security identity. Sample precision does not estimate population precision. This empirical selection has no Neyman–Pearson error guarantee or automatic production promotion.

![Round-five false matches and recall](figures/round5_precision_comparison.png)

[Full round-five sources, methods and validation report](ROUND5_CONTINUATION_REVIEW.md). Replay: `python scripts/evaluate_ml_round5.py --phase replay`.

### Separate development-only refit: a second untouched cohort

The first locked test below exposed poor historical-rename performance. This motivated one separate candidate, keeping the same 38 lexical features and a fixed 0.5 threshold. A training-only scaler and L2 logistic regression (C=1, lbfgs, max_iter=2000, seed=0) use only 444 frozen weak-development pairs in 200 units. Original final, primary and secondary rows never enter this fit. There is no hyperparameter/feature search or revision after the fresh assessment.

| method                |   pairs |   connected_units |   errors |   error_rate |   precision |   recall |      f1 |     auc |   average_precision |
|:----------------------|--------:|------------------:|---------:|-------------:|------------:|---------:|--------:|--------:|--------------------:|
| raw_v2                |     433 |               200 |      148 |      0.3418  |     0.93333 |    0.28  | 0.43077 | 0.74217 |             0.75259 |
| lexical_v3            |     433 |               200 |      160 |      0.36952 |     0.93478 |    0.215 | 0.34959 | 0.71921 |             0.74318 |
| lexical_v3_weakdev_v1 |     433 |               200 |      125 |      0.28868 |     0.73292 |    0.59  | 0.65374 | 0.75427 |             0.77518 |

Fixed criterion **passed**: strictly fewer fresh errors than both frozen baselines and positive recall no lower than lexical_v3. Fresh companies exclude every prior weak development/test component and aliases plus the whole 512-component primary reservation. The candidate/model/code/cohort are frozen before a once-only new test. This is a follow-up hypothesis informed by the first result, not its original preregistration or a replacement of that failed assessment.

These are weak SEC filer-name associations and historically observed stock candidates. Same-publisher conventions, sampled prevalence and incomplete ultimate-parent genealogy remain limitations. Scores are uncalibrated and no population legal-identity accuracy or automatic production-model replacement is claimed. Per-kind confusion counts and paired connected-unit intervals are retained in the full separate experiment.

The gain comes with a material false-match regression: 3→43 false positives versus old lexical, despite 157→82 missed matches. Precision falls 0.9348→0.7329. This tradeoff must accompany the higher F1/recall; it is not a safer legal-identity decision.

![Fresh refit and its false-match cost](figures/round4_remediation_comparison.png)

[Full separate assessment](../data/experiments/round4_remediation/REPORT.md). Replay: `python scripts/evaluate_ml_remediation_round4.py --phase replay`.

### First new-filer locked test: primary adjudication and separate weak probe

This assessment uses companies outside every original 20,604-pair endpoint CIK and all cached exact-name/known legal-family alias components touching those companies. The two portable logistic models are frozen. Deterministic component partitions separate development from an encrypted final test; primary adjudication and the larger SEC-name weak probe use disjoint reserved components. The test was unsealed only after the development policy and model/protocol/cohort hashes were fixed. No classifier was refitted, and the original 13 inspected cases are not reused in these new cohorts.

The population consists of historically observed NYSE/Nasdaq stock-company candidates, not a newly verified current-listed universe. Primary cases additionally require filing/listing evidence. An initial current-only screen was insufficient and was amended before scoring. Known alias/family exclusion is incomplete ultimate-parent genealogy; source conventions and historical periods are not independently held out. The new case mix differs from the earlier benchmark, so old-versus-new F1 is not a paired improvement estimate.

Frozen-classifier results on the locked cohorts (primary and weak labels are not pooled):

| cohort   | method     |   pairs |   connected_units |   endpoint_filers |   forced_decision_errors |   forced_precision |   forced_recall |   forced_f1 |   forced_auc |   forced_average_precision |
|:---------|:-----------|--------:|------------------:|------------------:|-------------------------:|-------------------:|----------------:|------------:|-------------:|---------------------------:|
| primary  | raw_v2     |      10 |                 7 |                 8 |                        8 |             1      |         0.11111 |     0.2     |      0.66667 |                    0.96265 |
| primary  | lexical_v3 |      10 |                 7 |                 8 |                        9 |             0      |         0       |     0       |      0.88889 |                    0.98889 |
| weak     | raw_v2     |     429 |               200 |               429 |                      145 |             0.9661 |         0.285   |     0.44015 |      0.78188 |                    0.80511 |
| weak     | lexical_v3 |     429 |               200 |               429 |                      159 |             1      |         0.205   |     0.34025 |      0.77937 |                    0.80566 |

Development chose mode `retain_lexical_v3` with margin `None`. Strict selection requires at least ten connected development units and three units per label; otherwise the experiment is infeasible and retains lexical_v3 without evaluating a margin grid. Parent-linked secondary cases cannot rescue those counts. The finite candidate family accepts only agreeing frozen-model decisions above a minimum score margin, selected using primary development error and coverage floors on both development cohorts. If no candidate strictly improves primary-development accepted error while retaining 60% overall and 50% of each label, lexical_v3 is retained.

| cohort   |   pairs |   forced_decision_errors |   accepted_pairs |   accepted_errors |   rejected_pairs |   coverage |   accepted_error |   accepted_errors_per_all_pairs |   positive_coverage |   negative_coverage |   errors_or_unresolved |
|:---------|--------:|-------------------------:|-----------------:|------------------:|-----------------:|-----------:|-----------------:|--------------------------------:|--------------------:|--------------------:|-----------------------:|
| primary  |      10 |                        9 |               10 |                 9 |                0 |          1 |          0.9     |                         0.9     |                   1 |                   1 |                      9 |
| weak     |     429 |                      159 |              429 |               159 |                0 |          1 |          0.37063 |                         0.37063 |                   1 |                   1 |                    159 |

Predeclared locked-test confirmation assessment: **policy_experiment_infeasible_strict_development**. This assessment cannot change the frozen policy. Rejections are unresolved work, not correct answers; underlying forced predictions/F1 do not improve through abstention. Both classifiers share training pairs and nested features, so their agreement is correlated model behavior. Scores remain uncalibrated.

Primary cases are a small purposeful case-control sample. Report counts and connected-unit resampling intervals with that scope (no interval is estimated below ten units); final sampling balance is not assumed after source/family attrition. Zero observed errors or boundary-degenerate intervals do not establish zero deployment risk. Separate by-kind results, development selection, model/input fingerprints and intervals are in data/experiments/round4_unseen. The earlier experiments below reuse an inspected benchmark and are retained as historical research, separately from this new-company assessment.

Reproduce saved outputs with `python scripts/evaluate_ml_round4.py --phase replay`; replay verifies saved artifacts and never retunes or decrypts the final test again.

![First locked test; no abstention policy selected](figures/round4_first_unseen_test.png)

#### Secondary CIK/alias-novel cases with known later-parent links

These descriptive cases are not an economic-family cold-start test. Both their development and final rows were scored only after policy freeze and final authorization. They never enter strict selection, coverage floors, confirmation or the primary/weak totals above.

| method     |   pairs |   connected_units |   endpoint_filers |   positive_pairs |   negative_pairs |   forced_decision_errors |   forced_decision_error |
|:-----------|--------:|------------------:|------------------:|-----------------:|-----------------:|-------------------------:|------------------------:|
| raw_v2     |       7 |                 7 |                14 |                0 |                7 |                        0 |                       0 |
| lexical_v3 |       7 |                 7 |                14 |                0 |                7 |                        0 |                       0 |

Negative-only strata cannot estimate positive recall, matching F1 or AUC. Read their class counts and observed errors rather than interpreting a conventional F1 of zero.

### Prior adaptive benchmark experiment: lexical_v3 versus raw_v2

One predeclared block adds ten stateless comparisons: character bigram/trigram multiset Dice, token-multiplicity Dice/containment and core initialism comparisons. It adds no learned vocabulary, issuer/ticker identifiers or adjudication labels. The fixed learners, thresholds, 20,604 frozen pairs and 15 issuer-fold-pair splits are unchanged. Both endpoint issuers are excluded from training, and all 13 diagnostic pairs are globally excluded from every fit for both representations. Primary results use 20,591 non-diagnostic weak-label pairs.

This experiment uses the frozen prior pair population; the current ordinary benchmark differs.

| feature_set   | model    |     n |   errors |   precision |   recall |      f1 |     auc |   avg_precision |
|:--------------|:---------|------:|---------:|------------:|---------:|--------:|--------:|----------------:|
| raw_v2        | logistic | 20591 |      884 |     0.93145 |  0.96214 | 0.94655 | 0.9878  |         0.97561 |
| raw_v2        | boosting | 20591 |      647 |     0.95939 |  0.96116 | 0.96027 | 0.98839 |         0.96261 |
| lexical_v3    | logistic | 20591 |      776 |     0.94092 |  0.96521 | 0.95291 | 0.9888  |         0.97862 |
| lexical_v3    | boosting | 20591 |      608 |     0.96252 |  0.96275 | 0.96264 | 0.98859 |         0.95679 |

| scope           | model    |   pairs |   corrected_errors |   new_errors |   unchanged_wrong |   unchanged_correct |
|:----------------|:---------|--------:|-------------------:|-------------:|------------------:|--------------------:|
| primary_nonhard | logistic |   20591 |                150 |           42 |               734 |               19665 |
| primary_nonhard | boosting |   20591 |                 94 |           55 |               553 |               19889 |

The predeclared research criterion requires strictly higher primary F1 AND fewer primary errors. Logistic meets it: True; boosting: True. The portable logistic research model is data/release/name_model_lexical_v3.json, used with ticker_afterlife.research_lexical.predict. This leaves the production resolver and earlier research models unchanged.

Tradeoffs remain visible: boosting average precision decreases: 0.96261 → 0.95679. On the original 13 post-hoc rows, logistic errors change 6 → 5, while boosting errors change 3 → 4. These diagnostics were not used for selection. Fixed-margin coverage and class-specific rejection results are retained in round3_ml/risk_coverage.csv; no threshold or calibration procedure was fitted.

This is adaptive research on a benchmark inspected across multiple rounds, not a new independent generalization estimate. Scores are uncalibrated; issuer-disjoint does not mean corporate-family, time or source-disjoint. Name agreement cannot establish legal-filer or security-class identity, and overlapping training sets preclude naive independent-fold significance claims.

Academic grounding: [Christen (2006), q-gram/name comparisons](https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf) and [Cohen, Ravikumar and Fienberg (2003), character/token entity-name comparisons](https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf). This adapts generic comparison ideas; it does not replicate their datasets or corpus-weighted methods.

Reproduce with `python scripts/evaluate_ml_round3.py`. The registered design, per-kind metrics, held-out predictions, changed error rows, risk curves, strict portable model and standalone report are in data/experiments/round3_ml.

![Paired lexical comparison](../data/experiments/round3_ml/feature_comparison.png)

### Prior round-two research: raw-information improvement

The legacy normalization discards some original digits, legal-form, share-class and suffix information. A versioned extension adds 17 generic comparison features while retaining the same learners and fixed 0.5 thresholds. It contains no absolute company names, tickers or CIK values as features.

This is a frozen earlier pair population; it differs from the current benchmark. All 13 original same-ticker cases are excluded from EVERY training fit for BOTH the refitted baseline and the extension. Both endpoint issuers remain excluded from each test fold. The primary comparison contains 20,591 non-diagnostic weak-label pairs. Compare these paired results with each other; the original baseline below uses a different training design.

| feature_set   | model    |     n |   errors |   precision |   recall |      f1 |     auc |   avg_precision |
|:--------------|:---------|------:|---------:|------------:|---------:|--------:|--------:|----------------:|
| baseline      | logistic | 20591 |     1043 |     0.91865 |  0.95648 | 0.93719 | 0.98283 |         0.97062 |
| baseline      | boosting | 20591 |      932 |     0.93386 |  0.95292 | 0.9433  | 0.98398 |         0.95887 |
| raw_v2        | logistic | 20591 |      884 |     0.93145 |  0.96214 | 0.94655 | 0.9878  |         0.97561 |
| raw_v2        | boosting | 20591 |      647 |     0.95939 |  0.96116 | 0.96027 | 0.98839 |         0.96261 |

Original weak-label hard cases are post-hoc diagnostics, not independent adjudicated ground truth:

| feature_set   | model    |   n |   errors |   accuracy |
|:--------------|:---------|----:|---------:|-----------:|
| baseline      | logistic |  13 |        6 |    0.53846 |
| baseline      | boosting |  13 |        7 |    0.46154 |
| raw_v2        | logistic |  13 |        6 |    0.53846 |
| raw_v2        | boosting |  13 |        3 |    0.76923 |

These are descriptive paired improvements on sampled weak labels. Rows share issuers and the cross-validation fits share training observations, so no independent-fold significance test or deployment error guarantee is claimed. Newly adjudicated cases are not read by this experiment.

The portable logistic research artifact is data/release/name_model_raw_v2.json. It declares its feature set and version and works with ml.predict. The legacy name_model.json and production resolver heuristics are retained. The new scores remain uncalibrated.

Reproduce with `python scripts/evaluate_ml_round2.py`; verified cached predictions regenerate the figure and versioned research artifact. A fresh output directory fits the same declared protocol.

![Paired feature comparison](../data/experiments/round2_ml/feature_comparison.png)

### Original baseline benchmark (retained for reproducibility)

This is the original 11-feature representation and training rule: the 13 diagnostic pairs may enter training whenever their endpoint issuers are not held out. The paired research comparison above globally excludes those 13 from both representations' training, so its effect sizes must be calculated within that comparison.

Pairs: {'positive': 8135, 'random': 7500, 'near_same_first_word': 4957, 'hard_same_ticker': 13}

Issuer CIKs are partitioned into five folds. Each unordered fold pair defines a test split; training excludes the union of the two endpoint folds. Same-fold pairs hold out one fold. Every supplied pair is scored exactly once, including cross-fold negatives. This removes the previous within-fold-only scoring selection bias. Training fractions vary across splits and are reported rather than assumed equal. Thresholds are fixed before evaluation. The supplied pairs are deliberately sampled, so even complete scoring does not estimate deployment precision. Different CIKs provide weak negative labels and may include corporate reorganizations. The benchmark is an entity-resolution task, not a trading backtest.

Validation: 15 fitted splits; 20,605/20,605 pairs scored; input/scored positive share 39.48%/39.48%. Per-split pair and issuer counts are saved to data/release/name_model_validation.json.

|          |   precision |   recall |     f1 |    auc |   avg_precision |   threshold |   evaluated_pairs |   evaluation_share |   validation_splits |   min_train_pair_share |   max_train_pair_share |
|:---------|------------:|---------:|-------:|-------:|----------------:|------------:|------------------:|-------------------:|--------------------:|-----------------------:|-----------------------:|
| rule     |      0.8318 |   0.9782 | 0.8991 | 0.9425 |          0.8651 |         0.8 |             20605 |                  1 |                  15 |                 0.4435 |                 0.7116 |
| logistic |      0.9182 |   0.9556 | 0.9365 | 0.9825 |          0.9719 |         0.5 |             20605 |                  1 |                  15 |                 0.4435 |                 0.7116 |
| boosting |      0.9352 |   0.9523 | 0.9437 | 0.9857 |          0.9657 |         0.5 |             20605 |                  1 |                  15 |                 0.4435 |                 0.7116 |

Original baseline accuracy by pair type:

| kind                 |   acc_rule |   acc_logistic |   acc_boosting |    n |
|:---------------------|-----------:|---------------:|---------------:|-----:|
| hard_same_ticker     |     0.3077 |         0.4615 |         0.4615 |   13 |
| near_same_first_word |     0.6813 |         0.8713 |         0.8963 | 4957 |
| positive             |     0.9782 |         0.9556 |         0.9523 | 8135 |
| random               |     0.9973 |         0.9936 |         0.9979 | 7500 |

Retained original logistic model (threshold 0.50): data/release/name_model.json. The separate research artifact is data/release/name_model_raw_v2.json.

### Original baseline: abstention and review diagnostics

Seven margins were fixed before evaluation; no threshold was selected from these results. The acceptance rule is |model score - 0.5| >= margin. Coverage is the accepted share; error is disagreement with weak labels among accepted pairs. Zero accepted cases have undefined error. Class-specific coverage exposes rejection of almost all positive pairs even when the accepted error looks small. These are diagnostic curves, not calibrated risk guarantees.

| model    |   margin |   pairs |   accepted_pairs |   coverage |   errors |   accepted_error |   positive_coverage |   negative_coverage |
|:---------|---------:|--------:|-----------------:|-----------:|---------:|-----------------:|--------------------:|--------------------:|
| logistic |     0    |   20605 |            20605 |     1      |     1054 |           0.0512 |              1      |              1      |
| logistic |     0.3  |   20605 |            19167 |     0.9302 |      602 |           0.0314 |              0.9282 |              0.9315 |
| logistic |     0.45 |   20605 |            16347 |     0.7934 |      240 |           0.0147 |              0.7695 |              0.8089 |
| boosting |     0    |   20605 |            20605 |     1      |      925 |           0.0449 |              1      |              1      |
| boosting |     0.3  |   20605 |            19690 |     0.9556 |      596 |           0.0303 |              0.9419 |              0.9646 |
| boosting |     0.45 |   20605 |            18057 |     0.8763 |      326 |           0.0181 |              0.8103 |              0.9194 |

Per-kind and same-ticker curves remain available in the reproducible CSV artifacts. These curves belong to the original baseline training design described above, separately from the paired raw_v2 experiment.

High model scores do not establish a legal issuer or security transition. The review queue prioritizes same-ticker pairs, model disagreements and scores near the decision boundary without using label outcomes to rank cases. It does not relabel data or change production identity assignments.

![Held-out abstention diagnostics](figures/name_model_risk_coverage.png)

Reproducible artifacts: data/release/name_model_oof.parquet, name_model_risk_coverage.csv, name_model_review_queue.csv and name_model_selective.json. Selective-classification background: [El-Yaniv and Wiener (2010)](https://www.jmlr.org/papers/volume11/el-yaniv10a/el-yaniv10a.pdf), [Geifman and El-Yaniv (2019)](https://proceedings.mlr.press/v97/geifman19a.html). This implements fixed-margin diagnostics, not their learning algorithms or guarantees.

## 3. Vendor (Massive) CIK check

Each Massive (CIK, name) is compared with every SEC name of that CIK (current and former).

| cik_check               |   runs |
|:------------------------|-------:|
| corrected_by_dated_name |     45 |
| ok                      |  31678 |
| outside_lifetime        |     79 |
| relinked                |     71 |
| suspect                 |   2672 |
| unverified              |   1734 |
| verified_transition     |     79 |

Suspect share: 7.3% of checked runs.

Lowest-scoring examples:

|   vendor_cik | name                                                                                  | cik_check   |   n_runs |
|-------------:|:--------------------------------------------------------------------------------------|:------------|---------:|
|       887396 | El Paso Energy Capital Trust I                                                        | suspect     |        6 |
|      1506307 | El Paso Energy Capital Trust I                                                        | suspect     |        5 |
|      1506307 | Empire Petroleum Corporation                                                          | suspect     |        5 |
|       732712 | WARWICK VLY TEL CO                                                                    | suspect     |        4 |
|      1209466 | POWER SHARES ETF DYNAMIC OTC                                                          | suspect     |        3 |
|      1121439 | WEBMETHODS INC                                                                        | suspect     |        3 |
|      1876431 | PartnerRe Ltd. 4.875% Fixed Rate Non-Cumulative Redeemable Preferred Shares, Series J | suspect     |        3 |
|        32272 | LCC INTL INC CL-A                                                                     | suspect     |        3 |
|       727347 | RENAISSNC CAP GRWTH&INCM FDIII                                                        | suspect     |        3 |
|       886475 | ACCESS INTEGRATED TECHNOLOGIES INC                                                    | suspect     |        3 |
|       911421 | Prenetics Global Limited Class A Ordinary Share                                       | suspect     |        3 |
|      1418144 | Invesco Ultra Short Duration ETF                                                      | suspect     |        2 |
|      1209466 | POWERSHARES DYNAMIC MID CAP GRTH PORTFOLIO                                            | suspect     |        2 |
|      1209466 | POWERSHARES DYNAMIC MID CAP VALUE PORTFOLIO                                           | suspect     |        2 |
|      1452937 | Hull Tactical US ETF                                                                  | suspect     |        2 |

## 5. Outside reference checks

royelee: 35,288 (ticker, date, CIK) observations. Resolved to one issuer: 98.9%; CIK agrees when resolved: 97.8%.

By year (share resolved, share with the same CIK):

|   year |   resolved |   agree |
|-------:|-----------:|--------:|
|   2008 |      0.987 |   0.939 |
|   2009 |      0.985 |   0.939 |
|   2012 |      0.985 |   0.951 |
|   2013 |      0.984 |   0.951 |
|   2014 |      0.99  |   0.96  |
|   2015 |      0.988 |   0.965 |
|   2016 |      0.984 |   0.969 |
|   2017 |      0.99  |   0.968 |
|   2018 |      0.985 |   0.968 |
|   2019 |      0.988 |   0.973 |
|   2020 |      0.99  |   0.977 |
|   2021 |      0.994 |   0.985 |
|   2022 |      0.992 |   0.987 |
|   2023 |      0.992 |   0.986 |
|   2024 |      0.99  |   0.985 |
|   2025 |      0.992 |   0.985 |
|   2026 |      0.994 |   0.993 |

Quant-Lodge: 1,509 old -> new symbol pairs with CIK. Old ticker carries that CIK in the database: 85.4%; new ticker: 97.2%; both: 83.2%.

## 4. Ticker reuse

- tickers: 66,844
- used by 2+ different companies: 10,952
- same company, new CIK (reorganizations): 1,518

Highest collision risk:

| ticker   |   n_issuers |   n_companies |   n_segments | first_seen   | last_seen   | is_active   | reused   | cik_changed   |   boundary_gap_days |   conflict_days |   single_source_share |   single_source_family_share |   collision_risk_score |
|:---------|------------:|--------------:|-------------:|:-------------|:------------|:------------|:---------|:--------------|--------------------:|----------------:|----------------------:|-----------------------------:|-----------------------:|
| AAC      |           8 |             7 |            8 | 1988-10-19   | 2026-11-13  | True        | True     | True          |                4914 |               0 |                 0.625 |                        0.625 |                    100 |
| CCS      |           7 |             7 |            7 | 1988-10-19   | 2026-11-13  | True        | True     | False         |                4681 |               0 |                 0.857 |                        0.857 |                    100 |
| COOL     |           6 |             6 |            8 | 1987-06-01   | 2026-11-15  | True        | True     | False         |                3009 |            2179 |                 0.375 |                        0.5   |                    100 |
| STG      |           7 |             7 |            8 | 1976-01-02   | 2026-11-13  | True        | True     | False         |               10587 |              91 |                 0.875 |                        0.875 |                    100 |
| SG       |           6 |             6 |            9 | 1990-07-29   | 2026-11-13  | True        | True     | False         |                7260 |               0 |                 0.778 |                        0.778 |                    100 |
| INTR     |           7 |             7 |            7 | 1982-12-31   | 2026-11-13  | True        | True     | False         |               10985 |               1 |                 0.857 |                        0.857 |                    100 |
| EYE      |           6 |             6 |            6 | 1990-12-31   | 2026-11-13  | True        | True     | False         |                6158 |               0 |                 0.667 |                        0.667 |                    100 |
| AMRS     |           5 |             5 |            5 | 1984-02-03   | 2023-08-21  | False       | True     | False         |                6118 |             476 |                 0.8   |                        0.8   |                    100 |
| HOLD     |           6 |             6 |            7 | 1992-07-31   | 2026-11-15  | True        | True     | False         |                8256 |               1 |                 0.857 |                        0.857 |                    100 |
| DMC      |           6 |             6 |            6 | 1988-10-19   | 2026-11-13  | True        | True     | False         |                8171 |               0 |                 0.667 |                        0.667 |                    100 |
| APP      |           6 |             6 |            8 | 1988-10-19   | 2026-11-13  | True        | True     | False         |                6830 |               0 |                 0.875 |                        0.875 |                    100 |
| GRN      |           6 |             6 |            6 | 1982-05-10   | 2026-11-13  | True        | True     | False         |                3196 |             141 |                 0.833 |                        0.833 |                    100 |
| NETX     |           6 |             6 |            7 | 1987-01-23   | 2026-02-20  | False       | True     | False         |               11731 |             237 |                 1     |                        1     |                    100 |
| NEW      |           6 |             6 |           15 | 1988-10-19   | 2022-05-11  | False       | True     | False         |                9271 |               0 |                 0.933 |                        0.933 |                    100 |
| SMC      |           6 |             6 |            7 | 1991-01-01   | 2026-11-13  | True        | True     | False         |                7532 |               0 |                 0.857 |                        0.857 |                    100 |

## 6. Coverage (periods alive on July 1 of each year)

|   year |   tickers |   with_cik |
|-------:|----------:|-----------:|
|   1995 |     11408 |       7389 |
|   1996 |     11808 |       8692 |
|   1997 |     11925 |       8946 |
|   1998 |     12582 |       9453 |
|   1999 |     14311 |       9996 |
|   2000 |     12122 |       9949 |
|   2001 |     11939 |      10281 |
|   2002 |     11706 |      10327 |
|   2003 |     11184 |      10103 |
|   2004 |     11600 |      10515 |
|   2005 |      8976 |       8819 |
|   2006 |      8830 |       8650 |
|   2007 |      8887 |       8709 |
|   2008 |      8845 |       8651 |
|   2009 |      8174 |       8013 |
|   2010 |      8865 |       8582 |
|   2011 |      8810 |       8508 |
|   2012 |      8845 |       8512 |
|   2013 |      8727 |       8395 |
|   2014 |      8921 |       8566 |
|   2015 |      9041 |       8636 |
|   2016 |      8978 |       8535 |
|   2017 |      9022 |       8519 |
|   2018 |      9043 |       8559 |
|   2019 |      9255 |       8585 |
|   2020 |      9439 |       8689 |
|   2021 |     11008 |      10061 |
|   2022 |     12568 |      11282 |
|   2023 |     11673 |      10468 |
|   2024 |     11069 |       9599 |
|   2025 |     11628 |       9681 |
|   2026 |     15404 |      13052 |
