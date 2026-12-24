# Which free ticker is taken again?

This is the machine learning part of Ticker Afterlife. When a stock leaves the exchange or changes its ticker, the old
ticker becomes free. The model ranks the free tickers by the chance that a new company or fund takes them in the next
three months. Each free ticker gets one row every 91 days, and the answer is yes or no.

**Start with [experiments.ipynb](experiments.ipynb): it shows the results of steps 4 to 11 with graphs, one question at a time.**

Steps 1 to 8 prepare the data. Steps 9 to 12 choose, test and train the final model. Its scores are in `results_test.json` and in
the [main README](../../README.md#the-test). The `models_*.py` files are earlier models. Three of them are still steps 4 to 6: the
final model needs the rows of the first two, and the test compares it with the third.

## Running order

From the root of the repository, after `pip install -e ".[dev,research,model]"`. Paths are
relative to this folder unless they start with `data/` or `site/`.

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `make_dataset.py` | `data/release/identity.parquet` and `finra_traded_runs.parquet`, the exchange lists of `data/runs/` | `releases.parquet`: one row per ticker set free since 2004 |
| 2 | `add_features.py` | `releases.parquet`, tables of `data/release/`, SEC `companyfacts.zip` | `releases_plus.parquet`: adds the letters, the previous holder and its size |
| 3 | `add_trading_features.py` | `releases_plus.parquet`, `data/release/finra_traded_runs.parquet` | `releases_plus.parquet`: adds the days on which the ticker still traded, used to clean the target |
| 4 | `models_dynamic.py` | `releases_plus.parquet`, `symbol_claims*.parquet`, `data/release/finra_traded_runs.parquet`, the exchange lists of `data/runs/` | `dynamic_rows.parquet` (the quarterly rows), `results_dynamic.json` |
| 5 | `models_private.py` | `dynamic_rows.parquet`, `releases_plus.parquet`, `form_d.parquet`, SEC list of registrants | `private_fit_rows.parquet`, `results_private.json` |
| 6 | `models_unicorn.py` | the same rows, `unicorns.parquet` | `results_unicorn.json`: the version before the experiments, with its choice on 2021-2022 |
| 7 | `adoption_features.py` | the same rows, tables of `data/release/`, SEC list of registrants | `adoption_rows.parquet`: letters chosen lately, English words, words of the moment, trading over the counter |
| 8 | `matchmaker.py` | the same rows, SEC list of registrants, `fund_series.parquet`, `data/release/identity.parquet` | `match_rows.parquet`: free tickers that the names of the newcomers can give, `results_match.json`, `data/raw/match_pairs.parquet` (not in git) |
| 9 | `experiments.py` | the files of steps 4 to 8 | `results_experiments.json`: every idea and every technique on five periods before 2023, `experiments_oof.parquet` (30 MB, not in git): their scores row by row |
| 10 | `checks.py`, then `checks.py names` (full tables) | the same, and the two files of step 9 | `results_checks.json` (settings, curves, shuffled answers, seeds), `choice.json`: variables and settings of the final model |
| 11 | `eval_by_quarter.py` | `choice.json`, `results_unicorn.json`, the same rows | `results_test.json`: scores from 2023, simple rules to compare with, intervals; `site/duel.json`: pairs of tickers for the game on the site |
| 12 | `predict_now.py` | `choice.json`, the same rows | `watch/`: the final model (three boosters), the model that reads names, the list of free tickers and every time a ticker was free |
| 13 | `summary_for_site.py` | results of steps 8 to 11, `data/raw/match_pairs.parquet` | `site/experiments.json`: the panel "What was tried"; `examples_match.json`: the examples of the notebook, so run the notebook after this step |
| 14 | `../../scripts/build_watchlist.py` | `watch/`, `results_test.json`, `unicorns.parquet`, tables of `data/release/`, `data/runs/` and `data/public/` | `site/watchlist.json` (the first 400), `site/free.json` (all of them) |

In a clone, the notebook runs with the files of this folder. So do steps 9 to 11, when step 9 is run before step 10 (the checks on the
names need the full tables: without them their saved results stay in the file). The other steps need the
full tables, which are not public. Step 2 also reads the SEC bulk file `companyfacts.zip` (1.3 GB): put it
in `data/raw/`, or give its path in the environment variable `COMPANYFACTS`. Step 5 makes
`private_fit_rows.parquet` again when step 4 is newer; delete it by hand if `form_d.parquet` has changed.
With an NVIDIA card, `XGB_DEVICE=cuda` makes steps 8 to 10 about four times faster; the scores move by about 0.001.
Of these steps, only step 14 runs every day. It uses `live.py`, which computes the same variables on any day.

`results_dynamic.json` (11 December), `results_private.json` (17 December) and `results_unicorn.json` (23 December, before the
last corrections) are the results of steps 4, 5 and 6 at that time, on older versions of the tables. The final comparison is in `results_experiments.json` and `results_test.json`.
The first two, and `results_v2.json` and `results_v3.json`, still had the variables that knew the future
([scores that were too good](../../README.md#scores-that-were-too-good)), so their scores are too high.

## Collected inputs

| Script | Source | Writes |
|---|---|---|
| `collect_symbol_claims.py` | SEC full-text search: filings that name a ticker | `symbol_claims.parquet`, `symbol_claims_8k.parquet`, `symbol_claims_fund.parquet` |
| `collect_form_d.py` | SEC Form D data sets: private companies raising money | `form_d.parquet`, or `watch/form_d.parquet` in the daily job |
| `collect_newcomers.py` | SEC quarterly index: companies with a first public report | `watch/newcomers.parquet`, in the daily job |
| `collect_fund_series.py` | SEC yearly lists of funds | `data/raw/fund_series.parquet` (not in git) |
| `collect_unicorns.py` | the Wikipedia list of unicorns, one version per quarter | `unicorns.parquet` |
| `add_demand_features.py` | SEC `submissions.zip`, read from `data/raw/` or from the path in `SUBMISSIONS` | `data/raw/sec_registrants.parquet` (not in git): the SEC list of registrants, with the day of the first public report and the name on that day. Steps 5, 7, 8, 10 and 12 read it, so run this script after step 3. `watch/registrants.parquet` is a smaller copy. Also `demand_features.parquet`, used by `models_v3.py` only |
| `add_price_features.py` | Alpaca: last prices of the previous holder | `price_features.parquet` (not in git) |

The price is not in the final model. `price_test.py` shows why: the gain came from the missing prices, so it was a leak.
Its scores are in `results_price.json`. It does not run in a clone, because the prices of Alpaca cannot be published.

The industry code and the state of incorporation are the values the SEC gives today: it keeps no
history of them. About 40 of the 19,000 releases carry the name the company took after its release.

One gap stays in the dates. The source has its first complete list of NYSE Arca on 2 July 2009, and nobody knows when
the products of that list took their tickers. The 81 releases that they ended are left out, so the rows before mid-2009
have about one reuse in six missing. These years are only used for training.

On 24 December 2026 the first days of 90 stocks were corrected (Halliburton started in 1994 instead of 1980, because an old
list writes HALIBURTON), about 20 missing companies were added and 36 companies that had two numbers got one. The models
were trained before that. Only 205 of the 18,908 releases have a ticker with a corrected line, so they were not trained again.

`failed.json` (what failed) is written by hand and read by step 13.

The filings that name a ticker are kept only as a point of comparison. The final model does not
read them.

## Shared code

- `models_v3.py`: preparation of the variables, used by every later step. Run alone, it fits the
  earlier survival models and writes `results_v3.json`.
- `models_v2.py`: the groups of variables, used by `models_v3.py`. Run alone, it writes `results_v2.json`.
- `reasons.py`: the weight of each group of variables in a score, used by steps 10, 11 and 14.
- `private_fit.py` and `unicorn_fit.py`: which private companies have a name that fits a ticker on a given day.

## Survival analysis

[survival/reuse_analysis.R](survival/reuse_analysis.R) was the first version of the question: how long does a ticker stay
free? It draws Kaplan-Meier curves on all the tickers, then it fits a Cox model and a random survival forest on the tickers
freed before 2016 and tests them on the later ones. The C-index on the later ones is 0.67 for both. It was 0.71 and 0.72
with `ticker_change`, the column that knew the future.

It reads `releases.csv` (the tickers freed since 2004, extract of November 2026) and writes `results_R.csv`,
`cox_hazard_ratios.csv` and `figures/`. It runs in this folder in a few minutes with `Rscript survival/reuse_analysis.R`
(packages survival, randomForestSRC and ggplot2).

[survival/models.py](survival/models.py) is the same idea in Python, on the final table `releases.parquet`: C-index 0.66 for the Cox model, 0.68 for the
forest, and 0.51 when the answers are shuffled. It writes `results.json`.

Both scripts also learn from what happened from 2016 on to the tickers freed before 2016: this is more than half of the
reuses in their training rows. When the answers are cut on 1 January 2016, the Cox model gets 0.65 in R and 0.62 in Python, and the forest
0.67 in both. The models by quarter do not have this problem: a row is used only if its three months are over before the test.
