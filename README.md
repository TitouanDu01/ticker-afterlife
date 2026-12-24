# Ticker Afterlife

A stock ticker is not a company. `S` was Sears, then Sprint, and it is SentinelOne today.
If you join prices, news or accounts on the ticker alone, you mix these companies
without noticing, and the dead ones disappear.

This project does two things:

1. It rebuilds who held each NYSE and NASDAQ ticker, and between which dates. Each stock
   gets a permanent ID, the TAID, which it keeps when its ticker changes. Stocks that were
   delisted stay in the data.
2. It ranks the tickers that are free today by the chance that a new company or fund takes
   them in the next three months.

Site: <https://titouandu01.github.io/ticker-afterlife/>

Course project by Simon Barouky for *Machine Learning for Finance* (G. Coqueret), emlyon
business school, December 2026.

## An example

```python
import ticker_afterlife as ta

ta.resolve("S", "2004-06-01")["issuer_name"]    # 'SEARS ROEBUCK CO'
ta.resolve("S", "2024-06-03")["issuer_name"]    # 'SentinelOne, Inc.'
ta.history("S")                                 # one row per holder, with dates
ta.issuer(1326801)                              # the tickers of Meta (its SEC number): FB, then META
```

Take a price file with three rows for `S`, in 2004, 2010 and 2024. `audit` finds the
company behind each row and flags the series:

```python
import pandas as pd

prices = pd.DataFrame({"ticker": ["S", "S", "S"], "date": ["2004-06-01", "2010-06-01", "2024-06-03"]})
audited = ta.audit(prices)      # adds ta_issuer, ta_cik, ta_flag...
ta.audit_report(audited)        # S: 3 rows, mixed_issuers, 3 companies
```

## What is in the data

<!-- counts:start -->
| | |
|---|---:|
| Stocks, dead or alive (one permanent ID each) | 26,650 |
| Stocks no longer listed | 21,351 (80%) |
| Ticker periods (one stock, one ticker, two dates) | 31,519 |
| Different tickers | 25,715 |
| Tickers held by at least two different stocks | 3,825 |
| Free tickers ranked by the model | 16,147 |
<!-- counts:end -->

The scope is common stocks and ADRs (the US-listed shares of foreign companies) on the NYSE or the NASDAQ.
Funds, warrants, units, preferred shares and notes are left out. A few stocks moved to the new Texas
Stock Exchange (TXSE) in 2026: they stay in the tables and count as listed.
[docs/STATUS.md](docs/STATUS.md) shows where the data are thin.

| Table | One row per | Main columns |
|---|---|---|
| `stock_periods` | stock and ticker, between two dates | TAID, ticker, name, SEC number (CIK), dates, exchange, why it ended |
| `stocks` | stock | TAID, all its tickers in order, first and last day, still listed or not |
| `ticker_timeline` | ticker and holder | first, second, third holder, days the ticker stayed free in between |

## How to use it

**On the site**: look up a ticker, list the stocks alive on a date, check lines from your own file, or type
the name of a company to see which free tickers fit it.

**As a csv**, in Python or R. `NA` is a real ticker (Nano Labs), so only empty cells should
be read as missing:

```python
url = "https://titouandu01.github.io/ticker-afterlife/files/stock_periods.csv.gz"
periods = pd.read_csv(url, dtype={"cik": str}, keep_default_na=False, na_values=[""])
```

```r
url <- "https://titouandu01.github.io/ticker-afterlife/files/stock_periods.csv.gz"
periods <- readr::read_csv(url, na = "")
```

**As a Python package**:

```bash
git clone https://github.com/TitouanDu01/ticker-afterlife
cd ticker-afterlife
pip install -e .
```

The functions above read the table published with the site. It holds NYSE and NASDAQ
stocks and ADRs, so a fund or an OTC ticker comes back as `unknown`.

## How the model works

Every quarter, each free ticker is one row. The question for that row is whether a new
holder takes the ticker within the next three months.

- Inputs: the letters (length, how common they are in English texts, whether they start an English word), whether
  they look like the tickers chosen lately, how long the ticker has been free, whether the old stock still trades
  over the counter, and what is known about the previous holder.
- The names of the companies about to list. A company sends a first public report to the SEC weeks before its first
  trade. A second model has learned how a ticker is made from a name (Spring Valley Acquisition III gives SVAC, Builders
  FirstSource gives BLDR) and gives each free ticker a chance for each of these companies.
- Left out on purpose: SEC filings in which a company names the ticker it wants. They come
  about two weeks before the listing, so they give the answer away.
- Private companies that have raised money (SEC Form D) and whose name fits the ticker, and the unicorns
  listed on Wikipedia. The unicorns add almost nothing.
- Model: gradient-boosted trees (XGBoost). The variables, the technique and the settings were chosen on five periods between
  2013 and 2022, and the test starts in 2023. A training row is used only if its three months are over before the next period starts.

[The notebook](research/ticker_reuse/experiments.ipynb) shows everything that was tried, with graphs: what helped, what did not, and why.

<!-- model:start -->
| | AUC (95% interval) | Average precision | Taken in the first 100 | Taken in the first 400 |
|---|---:|---:|---:|---:|
| **This model** | 0.76 (0.75 to 0.78) | 0.014 | 3.0 | 8.5 |
| Shortest tickers first | 0.59 | 0.005 | 1.3 | 3.3 |
| Most common in English texts first | 0.65 | 0.008 | 1.4 | 5.6 |
| Freed most recently first | 0.48 | 0.003 | 0.1 | 0.5 |
| Logistic regression, same variables | 0.74 | 0.013 | 2.9 | 6.8 |
| Random order | 0.50 | 0.004 | 0.4 | 1.5 |

Test: 2023-01-01 to 2026-06-30. 198,695 rows, of which 748 were followed by a new holder within three months. Taken in the first 100: tickers really taken among the 100 ranked first, average per quarter. AUC: how often a ticker that was taken is ranked above one that was not (0.50 is a coin flip). Average precision: high when the tickers really taken are near the top of the list.
<!-- model:end -->

Since 2023 about half of the tickers taken went to an ETF or another fund. They count as taken, like
those that went to a company.

The code is in [research/ticker_reuse](research/ticker_reuse), with the order in which to
run it. The R script `reuse_analysis.R` is a survival analysis of the same question in R.

## Limits

- Before the mid-1990s the history rests on old fact books, microfiche filings and symbol
  lists. It has gaps, and some dates are only the first or last time a source shows the ticker.
- From 2004 on, most dates are right within a few days, and some are off by months. Before 2004 a date can be
  wrong by a year or more. The site gives the result of a random check.
- Stocks of NYSE American and NYSE Arca are not in the tables.
- Many periods rest on one source, and the reason why a listing ended is often unknown.
- A new holder of a ticker is rare, so even a good ranking is wrong most of the time in its top 100.
- Earlier versions of the model had already been tested on the years after 2016, so the test is not perfectly
  clean. The training data stop on 14 November 2026 and this version was finished on 23 December: only the
  tickers taken after that day are a real forecast.
- The dates are reconstructed today. They do not prove what an investor knew on that day.

## Run it

```bash
pip install -e ".[dev,research]"      # add ,model to train the reuse model
python -m pytest -q
python scripts/write_status.py        # docs/STATUS.md and the figures of this page
```

These commands work in a fresh clone, and so do the experiments, the choice and the test of the model (see
[research/ticker_reuse](research/ticker_reuse)). Rebuilding the history (`scripts/update_daily.py`) and
scoring the free tickers again (`scripts/build_watchlist.py`) also need the full tables and the
collected source files, which cannot be redistributed. They are stored encrypted for the daily job.

Two GitHub Actions run the public side:

- `publish-site.yml` puts the `site/` folder online each time it changes.
- `daily-update.yml` is scheduled every day. It reads the new SEC and exchange files, rebuilds and
  checks the tables, scores the free tickers, then publishes. If one source is down, the run goes on with the others. If the stored
  data cannot be opened or a check fails, it stops and the site keeps its last version. It needs the secrets `STATE_PASSPHRASE` (to decrypt the stored state) and
  `SEC_USER_AGENT` (a name and an e-mail, which the SEC asks for).

## Folders

| Folder | Content |
|---|---|
| `src/ticker_afterlife/` | the package: `build.py` rebuilds the periods, `permanent_id.py` gives the TAID, `api.py` holds the functions above, `sources/` has one module per publisher |
| `scripts/` | daily update, site and table builders, and the one-off collections (`backfill_*`) |
| `research/` | the reuse model, and two smaller pilots (delisting, ticker change) |
| `data/reference/` | the TAID registry and the lists of corrections (more than 800), each with its reason or its source |
| `site/` | the website and the three tables |
| `tests/` | the tests, including known cases such as S, T, GM and FB |
| `presentation/` | slides of the session 7 presentation (November 2026). They show the plan at that date; the final model is described above |

## Sources and licence

SEC EDGAR, Nasdaq Trader, FINRA, the NYSE and NASDAQ fact books, NASD notices, archived symbol
lists, Wikipedia for the unicorns, and a few market-data vendors. The full list and
what each source allows are in [DATA_TERMS.md](DATA_TERMS.md).

The code is under the MIT licence. The data keep the terms of their publishers. The public
tables hold derived facts, such as the ticker, name, SEC number, FIGI code, dates and exchange.
