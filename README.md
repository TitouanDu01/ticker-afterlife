# Ticker Afterlife

A stock ticker is not a company. `S` was Sears, then Sprint, then SentinelOne.
If you join prices, news or fundamentals on the ticker alone, you end up mixing
different companies without noticing.

This project rebuilds who held each NYSE and NASDAQ ticker, and when, from public
filings and old exchange lists. Each stock gets an ID that never changes. Stocks
that died are kept. On top of that there is a small model that ranks the free
tickers most likely to be picked up again in the next three months.

Site: <https://titouandu01.github.io/ticker-afterlife/>

Course project for *Machine Learning with R* at emlyon business school (2026),
by Simon Barouky.

## Use it from Python

```python
import ticker_afterlife as ta

ta.resolve("S", "2004-06-01")   # {'status': 'ok', 'issuer_name': 'SEARS ROEBUCK CO', 'cik': '319256', ...}
ta.history("S")                 # every company that held S, with dates
ta.issuer(1326801)              # Meta's tickers: FB, then META
audited = ta.audit(prices, ticker_col="ticker", date_col="date")
ta.audit_report(audited)        # tickers whose rows mix two companies
```

`resolve` and `audit` read the identity table published with the `data-latest`
release. The site has the same data without code: look up a ticker, build a
list of stocks alive on a date, or check your own file.

## What is in the data

Common stocks and ADRs listed on the NYSE or the NASDAQ, including delisted and
renamed ones. Funds, warrants, units and OTC symbols are kept in the full table
with a `scope` label, because a ticker reused by one of them still breaks a join.

| File | One row per |
|---|---|
| `stocks` | stock, with its permanent ID |
| `stock_periods` | ticker held by one company between two dates |
| `ticker_timeline` | ticker and all the companies that held it |
| `identity` | ticker x company period, every kind of security, with sources and confidence |
| `events` | name change, symbol change, delisting, Form 25 / 15 |

Coverage is solid from the mid-1990s. Before that it rests on old fact books,
microfiche filings and symbol lists, so it is thinner. Current counts are in
[docs/STATUS.md](docs/STATUS.md).

## Where the history comes from

SEC EDGAR (ticker files, company submissions, Form 25 and 15, former names),
Nasdaq Trader symbol files and daily lists, the FINRA daily list, NASD notices
of 1983-1996, NYSE and NASDAQ fact books, SEC microfiche filings of 1974-1992,
archived symbol lists from the late 1980s and 1990s, and a few market-data
vendors for cross-checks. About half of the periods rest on a single source.
See [DATA_TERMS.md](DATA_TERMS.md) for what each source allows.

## The reuse model

Question: when a ticker is free, will a new company take it within three months?

- One row per free ticker per check date, labels taken only from what happened
  after that date.
- Features: the letters themselves (length, word or not), how long the ticker
  has been free, and who held it before. On purpose the model does **not** read
  SEC filings in which a company announces the symbol it wants: that would be
  reading the answer.
- I also tested two dated lists of big private companies: the Wikipedia list
  of unicorns as it stood at each quarter end since 2016, and SEC Form D
  filings. A free ticker that fits a unicorn's name is taken 2.4 times more
  often, but neither list improved the model on validation, so the final model
  leaves them out.
- Fit before 2021, choose on 2021-2022, test on 2023 to mid-2026.

On the test years the model has an AUC of 0.82. In a typical quarter its top
100 holds 4.6 of the tickers really taken (picking at random gives 0.4). Code in
`research/ticker_reuse/` (`models_unicorn.py`, `eval_by_quarter.py`,
`predict_now.py`); a survival analysis in R is in `reuse_analysis.R`.

## Daily update

`.github/workflows/daily-update.yml` runs once a day: restore the data, run the
tests, fetch the new SEC and exchange files, rebuild, check, publish the
release, then score the free tickers again and publish the site. If a check
fails, nothing is published.

Setup for a fork: add the secrets `STATE_PASSPHRASE` (the data state is stored
encrypted because it contains vendor rows) and `SEC_USER_AGENT` (`Name email`,
the SEC asks for a contact), then set Pages to deploy from GitHub Actions.

## Run it locally

```bash
pip install -e ".[dev,research]"
python -m pytest -q
python scripts/update_daily.py          # needs config.local.json with sec_user_agent
python scripts/build_site.py
```

## Layout

| Path | What it does |
|---|---|
| `src/ticker_afterlife/` | the package: `build.py` rebuilds identities, `api.py` has resolve / history / audit, `sources/` has one module per publisher |
| `scripts/` | daily job, one-off historical collections (`backfill_*`), release and site builders |
| `research/` | the reuse model and two smaller pilots (delisting, ticker change) |
| `site/` | the website, a single HTML page plus its data |
| `tests/` | regression tests |

## Licence

Code under MIT. The data keep each publisher's terms; the public tables hold
derived facts only (ticker, name, CIK, dates, exchange).
