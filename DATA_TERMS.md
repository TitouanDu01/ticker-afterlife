# Data terms

The MIT licence in `LICENSE` covers the code only. The data come from the sources below, and
each source keeps its own terms.

**Public**: the code, the documentation, the three tables in `site/files/`, the site data
(`site/data.json`, `site/watchlist.json`, `site/free.json`, `site/duel.json`,
`site/experiments.json`), the TAID registry, and the model tables in
`research/`. When the daily job runs, it also attaches to the `data-latest` release the identity
table, the stock and ticker tables, a few small tables checked by hand and the quality report.
All of these hold derived facts: ticker, company name, SEC number (CIK), FIGI code, dates,
exchange, the reason why a listing ended, the names of the sources, and for the model the size
and industry stated in SEC filings.

**Not public**: the raw downloads (`data/raw/`, never committed) and the full internal state,
which holds CUSIP codes and vendor rows (among them the event table and the inventory of all
tickers seen). The state is stored encrypted only (`bootstrap/`, and
`state.tar.gz.enc` in the release).

In the last column, "check" means that I have not confirmed that the terms allow
redistribution. Anyone who reuses the tables commercially should look at these sources first.

## Sources of the ticker history

| Source | What is kept | Terms | Status |
|---|---|---|---|
| SEC EDGAR: ticker files, company submissions, daily indexes, Forms 25 and 15, prospectuses, full-text search, microfiche filings of 1974-1992 | tickers, CIKs, names, dates | US government work, public domain | free to republish |
| SEC fails-to-deliver files | tickers, names, dates; CUSIPs are not published | US government work, public domain | free to republish, except CUSIPs |
| EDGAR-CORPUS (Loukas et al. 2021), 10-K texts of 1993-2003 | ticker named in the report | CC BY 4.0 | free with attribution |
| Nasdaq Trader symbol files, daily lists and Reg SHO lists, nasdaq.com pages | tickers, names, dates | Nasdaq website terms | check |
| FINRA daily list, OTC files and short-volume files, NASD Notices to Members | tickers, names, dates | FINRA website terms | check |
| NYSE directory pages and corporate-action pages | tickers, names, dates | NYSE website terms | check; the raw evidence table is not published |
| NYSE and NASDAQ fact books, Forbes 500s lists, S&P Stockpak (scans on archive.org) | tickers, names, dates | old printed books; archive.org terms | facts only |
| Bank and Quotation Record 1928-1985 (FRASER, Federal Reserve Bank of St. Louis) | names, months | FRASER terms | check |
| Symbol lists of 1987-2003 (BBS, Usenet, CD-ROMs, Wayback Machine pages) | tickers, names, list dates | various, mostly unstated | facts only |
| Symbol lists of January 2008 (Carnegie Mellon, A. Pavlo) | tickers, names | unstated | check |
| US-Stock-Symbols (rreichel3, GitHub) | tickers, names, dates | no licence in the repository | check |
| US Markets TimeMachine (supermodo, GitHub) | archived copies of the SEC and Nasdaq files | custom licence file | check |
| IPO list of Jay Ritter, University of Florida | offer dates, tickers, names | academic data | cite Jay Ritter |
| OpenFIGI | FIGI, last ticker | OpenFIGI terms | check; cite OpenFIGI |
| Options Clearing Corporation memos | ticker changes, dates; CUSIPs are not published | OCC website terms | check |
| Wikidata | listings, dates | CC0 | free to republish |
| S&P 500, Dow Jones and Nasdaq-100 member lists (GitHub: fja05680, lawcal, unliftedq, jmccarrell) | tickers, dates | MIT | free with attribution |
| Wikipedia, tables of index changes | tickers, dates | CC BY-SA 4.0 | free with attribution, same licence |
| S&P 500 classroom file (WRDS) | names, membership dates | WRDS terms | check; not published |

## Market-data vendors

They are used to cross-check dates and names, and Massive also supplies many of the periods.

| Source | What is kept | Terms | Status |
|---|---|---|---|
| Massive (formerly Polygon) | tickers, CIKs, names, dates | vendor licence | check |
| Tiingo, list of supported tickers | first and last price dates | vendor terms | check |
| Alpaca | ticker changes; old prices for one test, not published | vendor terms | check |
| Kibot, instrument lists | tickers, names, status | vendor terms | check |
| EODData, symbol-change page | ticker changes, dates | vendor terms | check |
| CSI, stock fact sheets | tickers, names, status | vendor terms | check |
| Alpha Vantage, listing status | tickers, names, status | vendor terms | check |

CUSIP codes are licensed by CUSIP Global Services. `scripts/export_public.py` drops every column
that holds one before a table becomes public. Exception: a few CUSIPs quoted from public filings and OCC memos
(Gold Resource and Goldgroup, Hertz, Google, and two examples in the tests) are in
`data/reference/security_lifecycle.json`, `scripts/plot_security_history.py` and the tests.

## Sources of the reuse model

| Source | What is kept | Terms | Status |
|---|---|---|---|
| SEC Form D data sets | company name, date, industry, amount sold | US government work, public domain | free to republish |
| SEC XBRL company facts | size of the previous holder | US government work, public domain | free to republish |
| Wikipedia, [List of unicorn startup companies](https://en.wikipedia.org/wiki/List_of_unicorn_startup_companies) and its [page history](https://en.wikipedia.org/w/index.php?title=List_of_unicorn_startup_companies&action=history) | company name, valuation, date of the version | CC BY-SA 4.0 | free with attribution, same licence |
| wordfreq (Robyn Speer), word frequencies | one frequency per ticker | Apache for the code, CC BY-SA 4.0 for the word data | free with attribution, same licence |

The Wikipedia rows are in `research/ticker_reuse/unicorns.parquet` and in the unicorn list of
`site/watchlist.json`. They were changed: only the current table of each version is kept, one
version per quarter. These rows stay under CC BY-SA 4.0.

No data from FactSet, Capital IQ, Orbis or the Bloomberg terminal is in this repository.
