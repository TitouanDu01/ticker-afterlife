# The dataset

Who held each NYSE and NASDAQ ticker, and between which dates. Three csv tables (compressed with gzip, no prices), made by
[build_ml_export.py](../../scripts/build_ml_export.py). They can also be downloaded and searched on the
[site](https://titouandu01.github.io/ticker-afterlife/). The files of this folder change on Mondays, those on the site every
day, so the counts of the main page can differ a little from the ones here.

| File | One row per |
|---|---|
| `stock_periods.csv.gz` | period: one stock, one ticker, two dates. This is the main table |
| `stocks.csv.gz` | stock, for its whole life |
| `ticker_timeline.csv.gz` | ticker and holder: who had the ticker first, second, third |

For example, these are the three holders of `S` in `stock_periods`, with 5 of the 25 columns:

| taid | ticker | issuer_name | valid_from | valid_to |
|---|---|---|---|---|
| TA0012236 | S | SEARS ROEBUCK CO | 1980-01-31 | 2005-03-24 |
| TA0000946 | S | Sprint Corporation | 2005-08-15 | 2020-03-31 |
| TA0006995 | S | SentinelOne, Inc. | 2021-06-30 | |

`NA` is a real ticker (Nano Labs), so only empty cells should be read as missing:

```python
import pandas as pd

periods = pd.read_csv("stock_periods.csv.gz", dtype={"cik": str}, keep_default_na=False, na_values=[""])
```

```r
periods <- readr::read_csv("stock_periods.csv.gz", na = "")
```

## The permanent ID: TAID

`TA0004819` is one stock, for its whole life. It follows the stock when the ticker changes (FB, then META) and when
the company gets a new parent company (Google, then Alphabet). It is never given to another company: Sears, Sprint and
SentinelOne all used `S`, and they have three TAIDs. Two share classes of one company are two stocks: this one is the class A of
Google, GOOG until April 2014 and GOOGL since, and the class C that took GOOG has its own number.

The numbers are kept in [taid_registry.csv](../../data/reference/taid_registry.csv). When the tables are built again,
the old stocks keep their number and only new stocks get a new one. This plays the role of the PERMNO of CRSP, for free.

## Columns of `stock_periods`

| Column | Meaning |
|---|---|
| `taid` | the permanent ID of the stock |
| `ticker` | the ticker during this period |
| `line_seq` | 1 for the first period of the stock, 2 for the second, and so on |
| `prev_ticker_same_stock`, `next_ticker_same_stock` | the ticker of the stock in the period before and after |
| `cik` | the number of the company at the SEC, empty when it is not known |
| `issuer_id` | the CIK. When there is none, a code made from the name or from the FIGI code |
| `issuer_name` | the name of the company |
| `exchange_group` | the exchange at the end of the period: NYSE, NASDAQ or TXSE (Texas, since 2026). For the exchange on an earlier day, use the next two columns |
| `exchanges`, `exchanges_since` | all the exchanges in order (`NYSE American>NYSE`) and the first day on each (`1998-04-14>2005-01-03`). When a stock came from NYSE American or NYSE Arca (about 400 periods), its days there are inside the period |
| `security_class` | `common_stock` or `adr` |
| `class_basis` | how the type is known: given by a source, read in the name, inferred... |
| `valid_from`, `valid_to` | first and last day of the period. `valid_to` is empty when the stock is still listed |
| `is_active` | True when the stock is still listed under this ticker |
| `ended_because` | why the period ended, see below |
| `exchange_changed` | True when the exchange is not the one of the period before |
| `ticker_holder_no` | 2 when this stock is the second one to use the ticker, and so on |
| `ticker_free_days_before` | days between the last day of the holder before and the first day of this one |
| `ticker_taken_again_on` | the day another stock took the ticker, empty if nobody did |
| `confidence` | from 0 to 1. It is higher when more sources show the period, and lower when they do not agree. With one source it is about 0.5, with three or more nearly always above 0.9 |
| `n_sources` | the number of sources |
| `start_date_basis`, `boundary_basis` | where the dates come from |

`stocks` has the same information for each stock: all its `tickers` in order, `listed_from`, `listed_to`, the first and
the last exchange, the number of ticker changes, the reason for the end and the years listed. Its column `delisted` is
true for every stock that is no longer listed, whatever the reason. `ticker_timeline` has the holders of each ticker in
order, with `held_from`, `held_to` and `free_days_before`.

To know which stocks were listed on a day, use `stock_periods`: the dates of the two other tables also cover the days between
two periods of a stock.

## Why a period ended

| `ended_because` | Meaning |
|---|---|
| `active` | still listed |
| `ticker_change` | the stock changed its ticker. When there is no next ticker, a source reported a change or a merger and the stock could not be followed |
| `delisted`, `delisted_voluntary`, `deregistered` | it left the exchange. This covers takeovers as well as failures |
| `moved_to_otc` | it went on trading over the counter |
| `moved_to_other_exchange` | it went to an exchange outside the tables, such as NYSE American |
| `listing_gap_same_ticker` | the same stock comes back later with the same ticker |
| `new_sec_number` | same stock and same ticker, but the company got a new number at the SEC |
| `ended_reason_unknown` | no source says why. It is often a merger |

**Do not use `ended_because` to predict something that happens later.** One of my sources writes `delisted` only for the last
holder of a ticker. When another company takes the ticker, the period before usually becomes `ended_reason_unknown`. Among the periods that
end after 2003, the ticker was used again in 1% of the `delisted` cases and in 44% of the `ended_reason_unknown` ones.
So this column knows a part of the future. I found it while testing the model.

## What counts as a stock

Common stocks and ADRs of the NYSE and the NASDAQ, with the listed lending companies (BDCs) and
the listed partnerships. Out: warrants, units, rights, preferred shares, notes, notes that follow an
index, when-issued lines and closed-end funds. A fund is recognised by its name, or because it sends
the SEC the reports of a fund and never the annual report of a company
([registered_funds.csv](../../data/reference/registered_funds.csv)). Bonds listed under the plain name of their company, and codes of
brokers printed in the NASDAQ notices, are in [not_stocks.csv](../../data/reference/not_stocks.csv).

NASDAQ also added a letter for a few weeks: E for a late report, Q for a bankruptcy, D after a
reverse split, C for a conditional listing. These tickers really traded, so they have their own short
periods. Most of them, nearly all before 2004, also have their own TAID, because the sources show both tickers on
the same days: ISRG and ISRGD (July 2003) are two numbers. So at least 450 stocks are counted twice.

## How to use it without survivorship bias

1. Choose the years and the exchanges. Keep every stock listed **at any time** in these years, not only the stocks of today.
2. Join your prices on the ticker and the date, inside `valid_from` and `valid_to`, to get the TAID.
3. Group, lag and split by TAID, never by ticker: a ticker can mean another company later.
4. The last day of a stock is its exit date. For a survival model, use all the exits together.

"Check your data" on the site does step 2 for lines that you paste. It warns you when the ticker later went to
another company, when the stock changed its ticker, or when it left the market.

## What is missing

The tables are good from 2004 on (lists every three months until August 2009, then dated daily files) and thinner before.

- The first day of an old stock is often the first list that shows it.
- A stock that left the NYSE or the NASDAQ and came back under the same ticker often has one period
  only, so the time spent elsewhere is counted.
- A stock of the years before 2003 that no source places on an exchange is left out.
- Between 2003 and 2009 the exchange is known from quarterly lists. A move to or from the
  over-the-counter market can be dated up to three months late.
- A stock known only by its name, before the SEC files went online, can get a new TAID if I later find its SEC number.
- Old lists and scans have reading mistakes: one list writes HALIBURTON, and on a scan HAL was read as HAI. On 24 December 2026
  I corrected 90 first days and 47 names, took out 15 stocks that never existed and 8 warrants, and added about 20
  missing companies. There are surely other mistakes before October 2003.

The sources, and what each of them allows, are in [DATA_TERMS.md](../../DATA_TERMS.md).
