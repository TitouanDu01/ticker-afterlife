# Ticker Afterlife

[![The website: the ticker S was used by Sears, then by Sprint, and by SentinelOne today](docs/site.png)](https://titouandu01.github.io/ticker-afterlife/)

**Website: <https://titouandu01.github.io/ticker-afterlife/>**

A ticker is the short code of a stock. When a stock leaves the exchange or changes its ticker, the old ticker becomes free,
and another company or fund can take it. This is the afterlife of a ticker: `S` was Sears, then Sprint, and it is
SentinelOne today.

If you work with old stock data and match prices or news by ticker only, you mix these companies without noticing. And if you
start from a list of today's stocks, you miss all those that disappeared.

This project has two parts:

1. **The dataset.** It says who held each NYSE and NASDAQ ticker, and between which dates. I found no public table with this
   history, so I made one from more than twenty sources, and a program updates it every day. Each stock has a permanent ID,
   the TAID, which it keeps when its ticker changes.
2. **The machine learning.** The dataset shows when a ticker became free and when somebody took it again. A model learns
   from this, and ranks the tickers that are free today by the chance that a new company or fund takes them in the next
   three months.

In the test, from 2023 to mid-2026, about 14,000 tickers were free, and about 50 of them were taken in an average quarter. The
first 400 in the model's ranking contained 8 or 9 of these 50, against 5 or 6 for the best simple rule and 1 or 2 by luck.
The ranking can help a company that looks for a ticker: type its name on the website to see which free tickers fit it.
It is not a trading strategy, because a free ticker cannot be bought.

Course project by Simon Barouky (GitHub account TitouanDu01) for *Machine Learning for Finance* (G. Coqueret), emlyon
business school, finished in December 2026.

## Where to look

| To see | Open |
|---|---|
| The dataset, with its columns explained | [site/files](site/files#readme) |
| The machine learning: what I tried, with graphs | [experiments.ipynb](research/ticker_reuse/experiments.ipynb) |
| The machine learning code, in the order to run it | [research/ticker_reuse](research/ticker_reuse#readme) |
| The code that builds the dataset | [src/ticker_afterlife](src/ticker_afterlife), starting with `build.py` |
| The list of the permanent IDs, and the corrections | [data/reference](data/reference) |
| The daily update | [scripts](scripts), starting with `update_daily.py` |
| The numbers of the last update, and the weak points of the data | [docs/STATUS.md](docs/STATUS.md) |
| The code of the website | [site](site) |
| The tests, with known cases such as S, T, GM and FB | [tests](tests) |

## The dataset

<!-- counts:start -->
| | |
|---|---:|
| Stocks, dead or alive (one permanent ID each) | 26,605 |
| Stocks no longer listed | 21,306 (80%) |
| Ticker periods (one stock, one ticker, two dates) | 31,523 |
| Different tickers | 25,719 |
| Tickers held by at least two different stocks | 3,796 |
| Free tickers ranked by the model | 16,147 |
<!-- counts:end -->

The scope is common stocks and ADRs (the US-listed shares of foreign companies) on the NYSE or the NASDAQ.
Funds, warrants, units, preferred shares and notes are left out. A few stocks moved to the new Texas
Stock Exchange (TXSE) in 2026: they stay in the tables and count as listed. There are no prices.

There are three tables:

| Table | One row per | Main columns |
|---|---|---|
| `stock_periods` | stock and ticker, between two dates | TAID, ticker, name, SEC number (CIK), dates, exchange, why it ended |
| `stocks` | stock | TAID, all its tickers in order, first and last day, still listed or not |
| `ticker_timeline` | ticker and holder | first, second, third holder, days the ticker stayed free in between |

Three lines of `stock_periods`, the main table. The last date is empty when the stock is still listed:

| taid | ticker | issuer_name | valid_from | valid_to |
|---|---|---|---|---|
| TA0012236 | S | SEARS ROEBUCK CO | 1980-01-31 | 2005-03-24 |
| TA0000946 | S | Sprint Corporation | 2005-08-15 | 2020-03-31 |
| TA0006995 | S | SentinelOne, Inc. | 2021-06-30 | |

### How it is built

The sources are files of the SEC, of Nasdaq and of FINRA, old symbol lists, fact books and a few data vendors.

1. Each source is turned into lines of the same form: this ticker, this company, first day seen, last day seen.
2. When two sources give one ticker to two companies on the same days, the more reliable source wins (`build.py`).
3. The day of a change comes from the events the sources report: ticker changes, delistings, SEC form 25.
4. Old lists have no company number, only a name. They are linked by comparing the names (`matching.py`).
5. Each stock is followed through its ticker changes and gets its TAID (`permanent_id.py`).
6. The cases where the program was wrong are corrected in `data/reference`: about 1,500 lines, with the reason or the source.
7. The update stops when a date is impossible, a company is missing or two counts do not agree (`quality.py`).

In `stock_periods`, no ticker has two holders on the same day.

### How to use it

**On the site**: look up a ticker, list the stocks alive on a date, or check lines from your own file.

**As a csv**, in Python or R. `NA` is a real ticker (Nano Labs), so only empty cells should
be read as missing:

```python
import pandas as pd

url = "https://titouandu01.github.io/ticker-afterlife/files/stock_periods.csv.gz"
periods = pd.read_csv(url, dtype={"cik": str}, keep_default_na=False, na_values=[""])
```

```r
url <- "https://titouandu01.github.io/ticker-afterlife/files/stock_periods.csv.gz"
periods <- readr::read_csv(url, na = "")
```

These files change every day. `site/files` has a copy that changes on Mondays. The release on GitHub has the same tables, with the
saved state of the daily update, which you do not need.

**As a Python package**:

```bash
git clone https://github.com/TitouanDu01/ticker-afterlife
cd ticker-afterlife
pip install -e .
```

```python
import ticker_afterlife as ta

ta.resolve("S", "2004-06-01")["issuer_name"]    # 'SEARS ROEBUCK CO'
ta.resolve("S", "2024-06-03")["issuer_name"]    # 'SentinelOne, Inc.'
ta.history("S")                                 # one row per holder, with dates
ta.issuer(1326801)                              # the tickers of Meta (its SEC number): FB, then META
```

`audit` checks a price file. Here three rows of `S`, in 2004, 2010 and 2024, belong to three companies:

```python
import pandas as pd

prices = pd.DataFrame({"ticker": ["S", "S", "S"], "date": ["2004-06-01", "2010-06-01", "2024-06-03"]})
audited = ta.audit(prices)      # adds ta_issuer, ta_cik, ta_flag...
ta.audit_report(audited)        # S: 3 rows, mixed_issuers, 3 companies
```

The package reads the table published with the site. It holds NYSE and NASDAQ
stocks and ADRs, so a fund or an OTC ticker comes back as `unknown`.

## The machine learning

**The question.** Every 91 days, each free ticker gets one row: does a new holder take it within the next
three months? Since 2004 this gives 655,697 rows, and the answer is yes for only 2,607 of them (0.4%).
The rows cover more than the tables above: they also have the tickers given up by funds, units and notes, and
those of NYSE American, NYSE Arca and Cboe.

**The variables.**

- The ticker: its length, how common it is in English texts, whether it starts an English word, whether it looks like
  the tickers chosen lately.
- Its past: how long it has been free, who had it before, whether the old stock still trades over the counter.
- The names of the companies about to list. A company sends a first public report to the SEC weeks before its first
  trade. A second model has learned how a ticker is made from a name (Spring Valley Acquisition III gives SVAC, Builders
  FirstSource gives BLDR) and gives each free ticker a chance for each of these companies.
- Private companies that have raised money (SEC Form D) and whose name fits the ticker, and the unicorns
  listed on Wikipedia. The unicorns add almost nothing.

**The model.** Gradient-boosted trees (XGBoost). The variables, the technique and the settings were chosen on five
periods between 2013 and 2022, and the test starts in 2023. A training row is used only if its three months are over
before the next period starts.

### What I tried

Average AUC on the five periods before the test. AUC is how often a ticker that was taken is ranked above one that was not.
Here it is measured inside each quarter. The test further down takes all the quarters together.

| | AUC |
|---|---:|
| First version: the ticker and its past | 0.726 |
| With the names of the companies about to list | 0.757 |
| With the eight other ideas that passed, section 5 of the notebook (the final model) | 0.770 |
| Random forest, same variables | 0.768 |
| LightGBM, same variables | 0.763 |
| Neural network that reads the letters | 0.737 |
| Logistic regression, same variables | 0.732 |
| The final model when the answers are shuffled | 0.484 |

New information helped more than a more complicated model.
[The notebook](research/ticker_reuse/experiments.ipynb) goes through all of it, one question at a time.

### Scores that were too good

- One of my sources writes "delisted" only for the last owner of a ticker. So the reason for the end told the model that
  nobody took the ticker later. With this variable and four others of the same kind the AUC was 0.82, without them 0.72.
- In some SEC filings a company names the ticker it wants. They come about two weeks before the listing, so they give
  the answer. The model does not read them.
- The last price of the old company seemed to help. In fact the price was more often missing for the tickers that were
  taken later, and this was what the model used. There is no market price in the model.

### The test

From 2023 to mid-2026 the AUC is 0.76, against 0.65 for the best simple rule. The script is
[eval_by_quarter.py](research/ticker_reuse/eval_by_quarter.py), and it writes the scores to
[results_test.json](research/ticker_reuse/results_test.json).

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

## Limits

- Before the mid-1990s the history rests on old fact books, microfiche filings and symbol
  lists. It has gaps, and some dates are only the first or last time a source shows the ticker.
- From 2004 on, most dates are right within a few days, and some are off by months. Before 2004 a date can be
  wrong by a year or more. In a check against outside sources, 41 of 55 dates drawn at
  random, nearly all after 2003, were right within three days, and 52 within a hundred days (46 and 54 after the corrections).
- Stocks that were only on NYSE American or NYSE Arca are not in the tables. When a stock came from there to the NYSE or
  the NASDAQ (about 400 cases), its earlier days are in the period too, and `exchanges_since` gives the day of the move.
- At least 450 stocks are counted twice, because a NASDAQ ticker used for only a few weeks before 2004, such as ISRGD for ISRG,
  got its own ID.
- Many periods rest on one source, and the reason why a listing ended is often unknown.
- A new holder of a ticker is rare, so even a good ranking is wrong most of the time in its top 100.
- Earlier versions of the model had already been tested on the years after 2016, so the test is not perfectly
  clean. The training data stop on 14 November 2026 and this version was finished on 23 December: only the
  tickers taken after that day are a real forecast.
- The dates are reconstructed today. They do not prove what an investor knew on that day.

## Run it

```bash
pip install -e ".[dev,research]"      # add ,model to train the model and run the notebook
python -m pytest -q
```

The tests, the notebook, and the choice and the test of the model work in a fresh clone
([order of the scripts](research/ticker_reuse/README.md#running-order)). Building the history again also needs the
source files I collected. I am not allowed to share them, so they are stored encrypted for the daily job.

Two GitHub Actions run the public side:

- `daily-update.yml` is scheduled every day. It reads the new SEC and exchange files, rebuilds and
  checks the tables, scores the free tickers, then publishes. If one source is down, the run goes on with the others.
  If the stored data cannot be opened or a check fails, it stops and the site keeps its last version. It needs the
  secrets `STATE_PASSPHRASE` (to decrypt the stored state) and `SEC_USER_AGENT` (a name and an e-mail, which the SEC asks for).
- `publish-site.yml` puts the `site/` folder online each time it changes.

The programs that read the old lists and scans once, and my first two ideas (will a company leave the market, will it
change its ticker), are not part of the final version. They are in an [older version](https://github.com/TitouanDu01/ticker-afterlife/tree/40960c4c303d84eb98b8dc5fc7bddeef4258a694) of this repository.

## Sources and licence

SEC EDGAR, Nasdaq Trader, FINRA, the NYSE and NASDAQ fact books, NASD notices, archived symbol
lists, Wikipedia for the unicorns, and a few market-data vendors. The full list and
what each source allows are in [DATA_TERMS.md](DATA_TERMS.md).

The code is under the MIT licence. The data keep the terms of their publishers. The public
tables hold derived facts, such as the ticker, name, SEC number, FIGI code, dates and exchange.
