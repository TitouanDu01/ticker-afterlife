# Before a backtest: which historical company links deserve verification?

15 November 2026. **Completed source-heldout experiment, with a proposed issuer and an explicit review status.**

The ML model improves the registered descriptive comparison. On 293 real held-out rows, source-CIK agreement is **81.2% for ML versus 79.5% for the development-selected deterministic rule**. The fixed 20-case audit queues contain 20 ML source disagreements and 20 rule source disagreements. These are comparisons to a withheld vendor association, not independently verified legal errors.

![Saved final comparison](figures/contextual_issuer_pilot_results.png)

## Concrete input and output

Input: ticker, date, company name and market from a user's financial CSV. The prototype retrieves candidate SEC registrants and ranks them. Output: proposed issuer/CIK, supporting source references, candidate type, date gap, ranking score and a status of REVIEW or SOURCE_SUPPORTED. The latter means only that the frozen empirical policy passed; it is not verified security identity or a guarantee that a backtest is safe.

Demonstration files come from the once-only saved final predictions. They are local research artifacts, not a public redistribution of the vendor input:

- `data/experiments/contextual_issuer_pilot_v1/demo_input.csv`: actual test input fields, no reference CIK supplied to the model.
- `data/experiments/contextual_issuer_pilot_v1/annotated_financial_rows.csv`: proposed issuers, supporting evidence and statuses.
- `data/experiments/contextual_issuer_pilot_v1/assignment_audit_top20.csv`: fixed 20-case assignment audit with reference-source disagreements visible.

For a separate user CSV: `python scripts/audit_company_links.py --input my_stocks.csv --output reviewed.csv`. The helper preserves the original input and verifies model/catalogue artifact hashes. It uses this study's restricted fresh SEC catalogue, so it is a research prototype rather than a replacement production resolver. A name-only registry hypothesis always requires review.

## Source separation and candidate retrieval

Queries are actual raw Massive/Polygon historical CS/ADRC observations on XNYS/XNAS with native CIKs, bare uppercase symbols and their actual observed name/venue. One lowest-SHA row per issuer and era (2003–09,2010–16,2017–21,2022–26) limits repeated snapshots. Current/later metadata from compiled run envelopes is not substituted into earlier rows.

The entire Massive publisher family is absent from candidate names, date history and model features. Legitimate query fields and exclusion/group metadata are the only uses. SEC current/former names originate from the SEC bulk submissions archive. An independent audit compared16 profile CIKs and16 former-name CIKs (25 distinct) directly with the original ZIP, with zero mismatches. This is a bounded field-parity check, not full certification of the catalogue.

The independent catalogue contains 38,722 fresh SEC CIKs and 53,033 alias rows before catalogue duplicate normalization. It deliberately excludes previously evaluated/reviewed families, rather than using their names as training negatives. These registry entries include filers without stock attestations. They are hypotheses, not all verified listed firms. The catalogue contains fewer ticker associations because quarantined archived SEC maps, EDGAR-FTS owner heuristics and name-inferred OpenFIGI/fiche/RegSHO identifiers are excluded.

Candidates are the union of independently attested exact-ticker CIKs and at most five distinct CIKs among the ten best registry-alias WRatio hits above 55. Retrieval never sees the reference CIK. Before that name fallback, exact-ticker retrieval covers only 241 of 1,527 sampled rows. The right issuer is never forcibly inserted. Query/candidate generation failures remain denominator failures.

Actual SEC snapshot date sets are retained; gaps inside a first/last envelope never become exact observations. An Item5 claim has only a soft report-year interval and is regex-extracted from a filer document. Neither that year nor SEC first/last filing is an exact ticker lifetime. Current/former registry names are retrospective aliases. This is a reconstruction experiment using available 2026 metadata, not an investor-information backtest.

## Freshness, groups and pre-fit corrections

Known earlier name-study families/aliases, all consumed ticker-reassignment components and reviewed examples are excluded through a cached CIK/alias closure. Target families are then hash-partitioned 60/20/20 using exact aliases and known family links. All eras of a target remain together.

A whole TRAIN query is purged if any candidate belongs to a reserved DEV/TEST target family. A whole DEV query is purged if any candidate belongs to a TEST target family. Individual difficult negative candidates are never dropped. TEST rows are retained even when the correct CIK is absent. Distractors can recur across evaluation queries, so the claim is unseen target families, not that every candidate is unseen everywhere or that ultimate-parent relationships are exhaustive.

| Partition | Real queries | Target CIKs | Target families | Candidate pairs | Correct CIK available |
|---|---:|---:|---:|---:|---:|
| train | 911 | 498 | 496 | 4629 | 79.3% |
| validation | 291 | 161 | 161 | 1469 | 82.8% |
| test | 293 | 167 | 166 | 1487 | 81.2% |
| purged_train | 26 | 14 | 14 | 130 | 57.7% |
| purged_validation | 6 | 5 | 5 | 33 | 83.3% |

The first preparation completed before fitting. A review found that one observation-count feature counted grouped records rather than actual snapshot observations. Its original artifacts/executed code are preserved. A documented pre-fit cache correction changes 77 values in that one feature, with every other feature, candidate, label, query and split unchanged. Sources and original preparation hashes are verified; the new freeze precedes the one real fit. `symbols.py` and the correction recipe are included in frozen code hashes. No outcome score motivated this correction.

## Fixed learner and registered comparators

One train-only scaled logistic candidate scorer uses 38 stateless lexical features and 10 relational context features. The model has C=1, lbfgs, seed 0, no resampling and one fit. Each real query's candidate rows have total sample weight one. CIKs, ticker identities, family identifiers, reference labels and earlier model predictions are not explanatory features. The portable JSON implementation matches the estimator's probabilities numerically; its outputs remain uncalibrated association-ranking scores.

The deterministic comparator uses the same candidates and query rows: maximum alias WRatio, soft date proximity and a fixed small venue adjustment. Five predeclared name/time weights are compared on DEV only; top1 agreement, then MRR, then smaller time weight break ties. The selected time weight is 0.0. Therefore the chosen rule is the name-and-venue comparator in this run. This is the best rule in the registered five-point grid, not the best possible deterministic matcher. An exact-normalized-alias/full-string rule was not separately registered; the result cannot establish superiority over all stronger lexical rules. No ablation isolates a benefit from dates rather than lexical representation.

The review policy searches 126 fixed DEV score/margin settings. It requires at least 50 accepted queries, 25 target groups and 99% empirical source agreement; otherwise it accepts none. Unsupported registry-only candidates always need review. Separately, the fixed 20-case audit queue ranks ALL assigned rows by low score/margin, including any source-supported rows. That assignment audit is distinct from the routed REVIEW status. Neither uncertainty nor source disagreement is a gold legal-error label.

## Once-only final results

| Method | Correct source assignments | All-query agreement | Wrong assignments | Unassigned | Source disagreements in20 audits | Source-supported rows | Disagreements among supported |
|---|---:|---:|---:|---:|---:|---:|---:|
| DEV-selected rule | 233 / 293 | 79.52% | 60 | 0 | 20 / 20 | 0 | 0 |
| Contextual ML | 238 / 293 | 81.23% | 55 | 0 | 20 / 20 | 37 | 0 |

The paired all-query agreement difference is +1.71 percentage points. A 500-resample target-family bootstrap gives descriptive 95% interval [0.35, 3.30] points. This is descriptive inference on the selected retrospective sample, not a population or legal-accuracy guarantee.

Candidate coverage is 81.23%: the reference CIK is absent for 55 test rows. Conditional ML agreement when that candidate exists is 100.00%; this secondary number must not replace all-query agreement. Missing candidates are a major remaining limitation. Source mismatches can also be errors in the vendor reference, not necessarily errors by the proposed resolver.

The ML 20-case audit contains 20 source disagreements, versus a random sample's expected 3.75 among the ML-assigned rows. The rule's queue finds 20. Report both: a useful audit queue does not by itself establish ML superiority. After those audits, 35 ML source mismatches and 40 rule source mismatches remain outside the queue. An audit is not proof a human can resolve every disagreement.

The policy labels 37 rows source-supported (12.6% coverage), with 0 observed reference disagreements. Remaining 256 rows receive REVIEW. Even zero observed disagreements in a small set does not establish zero future error. Scores and statuses are not security-identity probabilities or operational clearance.

## Why this fits the project better than predicting reuse

This experiment acts directly on the historical rows a financial researcher wants to join before training or backtesting. It returns a proposed issuer and an inspectable queue. It is therefore closer to Ticker Afterlife's practical purpose than estimating a ticker's next owner.

The earlier reuse model and this task have different outcomes, classes and data. Its ROC-AUC.520 or 7/49 events among 189 priorities cannot be numerically compared to issuer-assignment accuracy. The relevant test here is the same-query comparison with the registered deterministic matching rule. Neither task demonstrates improved investment returns. A new primary-adjudicated benchmark is still necessary before claiming real legal/security errors prevented.

## Post-result diagnostic examples and scope limit

Saved predictions change five disagreements into reference-source agreements, without any reverse changes: APA/2017-04-03, TMTC/2023-10-02, FNBG/2017-07-03, IGTA/2023-04-03 and NXJ/2015-04-02. These are descriptive examples from the consumed final, not extra independent tests. For example, the WRatio rule links the short name Apache to Apache Junction Landfill Corp, while the learned scorer proposes APACHE CORP. This reveals a lexical partial-match/tie weakness in the registered rule, not proof that ML or time features are necessary to solve that case.

The mechanically selected vendor-CS/ADRC cohort is not an independently certified operating-company universe. NXJ is a fund example retained exactly as sampled. Its [2015 SEC report](https://www.sec.gov/Archives/edgar/data/1087786/000089180415000434/nxj.htm) and [filing index](https://www.sec.gov/Archives/edgar/data/1087786/0000891804-15-000434-index.htm) identify the New Jersey Dividend Advantage municipal fund under CIK 1087786. This post-result primary check does not certify all 293 rows or exact security continuity, and it does not change a label, scope filter or score. Vendor type fields need independent scope validation in a separately registered future study.

## Reproduction and checks

`python scripts/evaluate_contextual_pilot.py --phase replay` verifies frozen inputs and saved arithmetic without fitting or rescoring. The four phases refuse to overwrite an earlier fit or final batch. `python scripts/report_contextual_pilot.py` reproduces reports/graphs/CSV views from saved scores. The earlier release and all guarded prior experiments remain unchanged.

Seventeen new focused tests cover label-blind retrieval/features, publisher separation, actual date sets, candidate misses, former names, query retention, empirical abstention, portable scores and the CSV helper. Full suite: 607 tests, 0 failures, 0 errors.

Independent source and construction audits check all 7,748 pair labels, 38,743 CIK component assignments, every split/purge, the 77 count corrections, and 20 sampled retrieval/features against 436 native observations and 20 raw query rows, with zero mismatches. Records are in `data/validation/contextual_*audit*.json`; full suite evidence is in `data/validation/contextual_pilot_tests.xml`. No previous final cohort is rescored or used to tune this study. No slides were changed as part of this model test.

## Academic grounding

- [Li et al. (2011), Linking Temporal Records](https://www.vldb.org/pvldb/vol4/p956-li.pdf): temporal value evolution motivates soft date context; its global clustering/decay model is not reproduced here.
- [Ding et al., JEL](https://arxiv.org/abs/2411.02695): financial company entity linking at JPMorgan Chase; this is a simpler candidate-ranking experiment, not its enterprise system or dataset.
- [Peeters, Der and Bizer (2024), WDC Products](https://www.openproceedings.org/2024/conf/edbt/paper-14.pdf): unseen-entity evaluation and label quality motivate grouped controls; their product benchmark is a different domain.
- [Meduri et al. (2020), Active Learning in Entity Matching](https://arxiv.org/abs/2003.13114): label acquisition and model-quality objectives differ from detecting existing errors under a fixed audit budget. No active-learning gain is claimed.

## Short English classroom explanation

> Before a backtest, my model checks which company a historical row probably refers to. It uses the ticker, date, name and market, then shows the proposed issuer and its evidence. I compare it with a registered matching rule on held-out target company groups, using a different publisher for the reference. The scores measure agreement with that source, so ambiguous cases still need verification. This makes machine learning part of checking the dataset before another model uses it.

