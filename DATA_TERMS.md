# Data terms

The MIT licence in `LICENSE` covers the code only. The data come from the sources below,
and each keeps its publisher's terms. The project stores derived facts (ticker, company
name, CIK, dates, exchange), not copies of the source files. The repository is public
(owner's decision, 2026-12-09). What is public: the code, the documentation, and the
CUSIP-free derived tables attached to the `data-latest` release (`data/public/`). What is not:
raw source files (never committed) and the workflow's full internal state, which is stored
only encrypted (`state.tar.gz.enc`, `bootstrap/`, key in the `STATE_PASSPHRASE` secret).
Sources marked "check" have terms that were not cleared for redistribution; the public
tables hold derived facts only (ticker, name, CIK, dates, exchange), no copied files.

| Source | What is kept | Terms | Status |
|---|---|---|---|
| SEC EDGAR (daily files, submissions, Form 25, name history, microfiche filings) | tickers, CIKs, names, dates | US government work, public domain | free to republish |
| Nasdaq Trader files and Daily Lists, nasdaq.com pages | tickers, names, dates | Nasdaq website terms | check |
| FINRA daily list, OTC files, NASD Notices to Members | tickers, names, dates | FINRA website terms | check |
| NYSE directory pages, NYSE CorpAx API, NYSE short-volume files | tickers, names, dates | NYSE website terms | check; `nyse_action_evidence.parquet` is not published |
| NYSE and NASDAQ Fact Books (archive.org scans) | tickers, names, year-end or event dates | old printed books; archive.org terms | facts only |
| Symbol lists of 1987-2003 (BBS, Usenet, software data files, Wayback pages) | tickers, names, list dates | various, mostly unstated | facts only; raw files stay local |
| Ritter IPO list | offer dates, tickers, names | academic data, free for research | cite Jay Ritter |
| Massive (vendor API) | tickers, CIKs, dates | vendor licence | check before any public release |
| OpenFIGI | FIGI, last ticker | Bloomberg OpenFIGI terms (FIGIs are open) | free with attribution |
| Wikidata | events | CC0 | free to republish |
| Tiingo, Alpaca | events | vendor terms | check |
| CUSIP identifiers (FTD files, OCC memos, issuer filings) | CUSIP codes | licensed by CUSIP Global Services | removed from public copies |

`scripts/export_public.py` writes the files attached to a release into `data/public/` and
drops every column or JSON key that holds a CUSIP. `state.tar.gz.enc`, the workflow's own
memory, holds the full files and is published only encrypted.
Raw downloads stay in the git-ignored `data/raw/`.

Licences of FactSet, Capital IQ, Orbis and Bloomberg forbid automated extraction and
redistribution. None of their data is in this repository.
