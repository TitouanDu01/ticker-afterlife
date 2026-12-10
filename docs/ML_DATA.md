# Machine-learning tables (NYSE + NASDAQ stocks)

Built every day by `scripts/build_ml_export.py`, attached to the `data-latest` release, and
browsable in the site (`site/index.html`).

## The permanent ID: TAID

`TA0004818` is one stock, for its whole life. It follows the stock through ticker changes
(FB -> META) and holding-company reorganizations (Google -> Alphabet, same GOOG line), and it
is never given to another company (Sears, Sprint and SentinelOne all used `S`: three TAIDs).
Two share classes of one company (GOOG, GOOGL) are two stocks. The numbers are kept in
`data/reference/taid_registry.csv`, which is in git: a rebuild reuses them, and only new stocks
get new numbers. This plays the role of CRSP's PERMNO, for free.

Limit: a stock known only by name before EDGAR (issuer id `NAME:...`) can get a new TAID if a
later rebuild links it to a CIK.

## Tables (data/public/ml/, parquet and csv.gz)

| table | one row per | main columns |
|---|---|---|
| `stocks` | stock (TAID) | tickers in order, first/last exchange, listed_from, listed_to, is_active, end_reason, n_ticker_changes, years_listed |
| `stock_periods` | (TAID, ticker) period | valid_from, valid_to, ended_because, prev/next ticker of the same stock, ticker_holder_no, ticker_free_days_before, ticker_taken_again_on |
| `ticker_timeline` | (ticker, holder) | the n-th stock to use the symbol, its dates, days the symbol stayed free before it |

`ended_because`: `active`, `ticker_change`, `delisted`, `delisted_voluntary`, `deregistered`,
`listing_gap_same_ticker` (same stock, same ticker, comes back later), `ended_reason_unknown`
(the period ends but no source says why: often a merger).

**Warning: `ended_because` is written with hindsight.** The vendor marks only the *last*
holder of a symbol as `delisted`; when another company later takes the symbol, the earlier
period usually stays `ended_reason_unknown`. So `delisted` almost means "nobody took this
symbol afterwards" (2004-2026: 4 reuses out of 12,191 such periods). Use it as an outcome
label, never as a feature for anything that happens after the period's end. The same holds
for any variable that describes how a record was dated rather than the company itself
(found while testing the ticker-reuse model, `docs/DIFFICULTIES_LOG.md`, 2026-12-10).

## How to use them without survivorship bias

1. Choose the window and exchanges. Keep every stock listed **at any time** in the window,
   not only today's stocks (site: "Listed at any time in the window").
2. Join your price rows on `(ticker, date)` inside `[valid_from, valid_to]` to get the TAID.
3. Group, lag and split by TAID, never by ticker: a ticker can mean another company later.
4. The last day of a stock and `ended_because` give the delisting event (a label for
   delisting or survival models).

The site's "Check my list" does steps 2-3 for pasted `ticker, date` lines and warns when the
ticker later went to another company, when the stock changed ticker, or when it died.

## Coverage

Good from 2004 (dated daily files); thinner before: about 2,100 stocks tracked in 1985 and
4,200 in 1990, starting dates of old stocks are often the first list that shows them.
