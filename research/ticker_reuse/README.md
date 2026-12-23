# Which free ticker is taken again?

One row per free ticker and quarter. Target: a new holder takes the ticker within the next
three months. The scores are in the [main README](../../README.md).

## Running order

From the root of the repository, after `pip install -e ".[dev,research,model]"`. Paths are
relative to this folder unless they start with `data/` or `site/`.

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `make_dataset.py` | `data/release/identity.parquet` | `releases.parquet`: one row per ticker set free since 2004 |
| 2 | `add_features.py` | `releases.parquet`, tables of `data/release/`, SEC `companyfacts.zip` | `releases_plus.parquet`: adds the letters, the previous holder and its size |
| 3 | `add_trading_features.py` | `releases_plus.parquet`, `data/release/finra_traded_runs.parquet` | `releases_plus.parquet`: adds the days on which the ticker still traded, used to clean the target |
| 4 | `models_dynamic.py` | `releases_plus.parquet`, `symbol_claims*.parquet`, `data/release/finra_traded_runs.parquet` | `dynamic_rows.parquet` (the quarterly rows), `results_dynamic.json` |
| 5 | `models_private.py` | `dynamic_rows.parquet`, `releases_plus.parquet`, `form_d.parquet` | `private_fit_rows.parquet`, `results_private.json` |
| 6 | `models_unicorn.py` | the same rows, `unicorns.parquet` | `results_unicorn.json`: the version before the experiments, with its choice on 2021-2022 |
| 7 | `adoption_features.py` | the same rows, tables of `data/release/`, SEC list of registrants | `adoption_rows.parquet`: letters chosen lately, English words, words of the moment, trading over the counter |
| 8 | `matchmaker.py` | the same rows, SEC list of registrants, `fund_series.parquet` | `match_rows.parquet`: free tickers that the names of the newcomers can give, `results_match.json` |
| 9 | `experiments.py` | the files of steps 4 to 8 | `results_experiments.json`: every idea and every technique on five periods before 2023 |
| 10 | `checks.py`, then `checks.py names` (full tables) | the same | `results_checks.json` (settings, curves, shuffled answers, seeds), `choice.json`: variables and settings of the final model |
| 11 | `eval_by_quarter.py` | `choice.json`, the same rows | `results_test.json`: scores from 2023, simple rules to compare with, intervals; `site/duel.json`: pairs of tickers for the game on the site |
| 12 | `predict_now.py` | `choice.json`, the same rows | `watch/`: the final model (three boosters), the model that reads names, the list of free tickers and every time a ticker was free |
| 13 | `summary_for_site.py` | results of steps 8 to 11 | `site/experiments.json`: the panel "What was tried"; `examples_match.json`: the examples of the notebook, so run the notebook after this step |
| 14 | `../../scripts/build_watchlist.py` | `watch/`, `results_test.json`, `unicorns.parquet`, tables of `data/release/` | `site/watchlist.json` (the first 400), `site/free.json` (all of them) |

**[experiments.ipynb](experiments.ipynb) shows the results of steps 4 to 11 with graphs, one question at a time. Start there.**

In a clone, the notebook and steps 9 to 11 run with the files of this folder (in step 10, the checks on the
names need the full tables: without them their saved results stay in the file). The other steps need the
full tables, which are not public. Step 2 also reads the SEC bulk file `companyfacts.zip` (1.3 GB): put it
in `data/raw/`, or give its path in the environment variable `COMPANYFACTS`. Step 5 makes
`private_fit_rows.parquet` again when step 4 is newer; delete it by hand if `form_d.parquet` has changed.
With an NVIDIA card, `XGB_DEVICE=cuda` makes steps 8 to 10 about four times faster; the scores move by about 0.001.
Step 14 is the only one that runs every day. It uses `live.py`, which computes the same variables on any day.

`results_dynamic.json` (11 December), `results_private.json` (17 December) and `results_unicorn.json` (23 December, before the
last corrections) are the results of steps 4, 5 and 6 at that time, on older versions of the tables. The final comparison is in `results_experiments.json` and `results_test.json`.

## Collected inputs

| Script | Source | Writes |
|---|---|---|
| `collect_symbol_claims.py` | SEC full-text search: filings that name a ticker | `symbol_claims.parquet`, `symbol_claims_8k.parquet`, `symbol_claims_fund.parquet` |
| `collect_form_d.py` | SEC Form D data sets: private companies raising money | `form_d.parquet`, or `watch/form_d.parquet` in the daily job |
| `collect_newcomers.py` | SEC daily index: companies with a first public report | `watch/newcomers.parquet`, in the daily job |
| `collect_fund_series.py` | SEC yearly lists of funds | `data/raw/fund_series.parquet` (not in git) |
| `collect_unicorns.py` | the Wikipedia list of unicorns, one version per quarter | `unicorns.parquet` |
| `add_demand_features.py` | SEC `submissions.zip`: new companies whose name fits the ticker | `demand_features.parquet`, used by `models_v3.py` only. The zip is read from `data/raw/`, or from the path in `SUBMISSIONS` |
| `add_price_features.py` | Alpaca: last prices of the previous holder | `price_features.parquet` (not in git) |

The industry code and the state of incorporation are the values the SEC gives today: it keeps no
history of them. About 40 of the 19,000 releases carry the name the company took after its release.

One gap stays in the dates. The source has its first complete list of NYSE Arca on 2 July 2009, and nobody knows when
the products of that list took their tickers. The 81 releases that they ended are left out, so the rows before mid-2009
have about one reuse in six missing. These years are only used for training.

The filings that name a ticker are kept only as a point of comparison. The final model does not
read them.

## Shared code

- `models_v3.py`: preparation of the variables, used by every later step. Run alone, it fits the
  earlier survival models and writes `results_v3.json`.
- `models_v2.py`: the groups of variables, used by `models_v3.py`. Run alone, it writes `results_v2.json`.
- `reasons.py`: the weight of each group of variables in a score, used by steps 11 and 14.
- `private_fit.py` and `unicorn_fit.py`: which private companies have a name that fits a ticker on a given day.

## Survival analysis

`models.py` (Python) and `reuse_analysis.R` (R) were the first version of the question: how long
does a ticker stay free? Both draw Kaplan-Meier curves on all the tickers, then fit a Cox model and a random survival
forest on tickers freed before 2016 and test them on later ones. `models.py` reads `releases.parquet` and writes
`results.json`. `reuse_analysis.R` reads `releases.csv` and writes `results_R.csv`,
`cox_hazard_ratios.csv` and `figures/`. `releases.csv` is the extract of November 2026 that these R
results come from; it is older than `releases.parquet`.
