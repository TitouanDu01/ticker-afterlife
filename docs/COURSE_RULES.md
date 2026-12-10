# Course rules and how this project follows them

Source: course "Machine learning with R" (emlyon, G. Coqueret), Brightspace 400181, downloaded
2026-12-10 into `../course_materials/` (not in this repository: course material is not ours to
publish). Project specs, sessions 3 (data preparation) and 7 (validating and tuning) matter most.

## Project specifications (deliverables)

| Rule from the specs | Where it stands |
|---|---|
| An object reachable by URL (site, app, self-updating dataset, package) | Public repo, daily GitHub Actions update, GitHub Pages site, Python package |
| Topic must be financial | US stock identities, delistings, ticker reuse |
| Oral: 5 minutes, 3 slides, session 7 | To prepare |
| Report 1-3 pages: process, sample prompts, generative tools used, problems met and solutions, limitations, extensions; **sincere, human tone, not AI slop**; the most important part | To write by the user; `docs/DIFFICULTIES_LOG.md` keeps the raw material (problems, fixes, reflections) |
| Rule 1: mention when and how LLMs were used | Claude Code (this assistant) built most of the code; say it plainly in the report |
| Deadline | **25 December 2026** on Brightspace (object or URL + report) |

## Data preparation (session 3)

| Course rule | Applied in |
|---|---|
| Accounting date is not availability date; store publication time | XBRL facts kept only if *filed* on or before the decision day (`add_features.size_features`) |
| Investigate why data is missing; add a missingness indicator; compute feature age | `has_xbrl`, `finra_missing`, `*_missing` flags; `days_since_last_xbrl` = feature age |
| Do not impute before an asset exists | Size variables only from filings that exist; no back-filling |
| Outliers: winsorise with thresholds fitted on the training sample, keep raw data | `models_v3.Prep` clips at the 1 % / 99 % quantiles of the fitting sample only |
| Scaling fitted on training data, applied to later data | `models_v3.Prep` (Cox only; trees do not need it) |
| One-hot encode nominal variables | SIC division, holder kind |
| Label choice matters; compare with the constant-class baseline | Survival label (time to reuse, censored); no-skill C = 0.5 and length-only benchmark |
| Overlapping labels: purge | Training labels censored at the end of each sample (`models_v3.purged`) |
| **The universe is also data: survivorship, delistings, "ticker changes should not create a new economic asset"** | This is the whole database: permanent stock ID (TAID), dead stocks kept, ticker timeline |
| Measure dataset quality: completeness, duplicate rate, feature age, label balance | `results_v3.json -> data_quality`; `scripts/check_quality.py` for the database |

## Validating and tuning (session 7)

| Course rule | Applied in |
|---|---|
| Train / validation / test in time order; no ordinary k-fold on time data | Fit on years < split-3, validate on the 3 years before the split, test after the split |
| Hyperparameters chosen on validation, never on the test set | `models_v3.tune`; version 2 chose its "best" model on the test years: fixed in v3 |
| Logarithmic grids for penalties and learning rates; random search when few parameters matter | Cox alpha 0.01-100; random search for XGBoost; early stopping on validation |
| A stable region beats the exact optimum | Report the spread of validation scores across trials |
| Leakage through raw data: "could I have downloaded the number on the decision date?" | Landmark at release + 30 days; every variable dated at or before it |
| Always compare with a simple benchmark | No-skill, symbol length only, placebo with shuffled outcomes |
| Check performance across sub-periods | `test_by_period` (3-year blocks) |
| Repeated searches overfit validation; report the number of trials | `n_trials` per design and `total_trials` |
| Interpret importance with care (global only) | Group permutation importance on the test years, described, not used for selection |
