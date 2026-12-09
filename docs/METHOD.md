# Method

## The problem

A ticker is not a company identifier. `S` was Sears Roebuck (to 2005), Sprint
(2005-2020) and SentinelOne (2021-). A dataset joined on ticker alone silently
mixes companies. Ticker Afterlife rebuilds, for every US ticker, which issuer
used it on which dates, and how sure we are.

## Sources and current access

| Source | Gives | Issuer id | History | Access |
|---|---|---|---|---|
| SEC `company_tickers_exchange.json` | ticker, CIK, name, exchange | CIK | daily, from 2026-05-15 via TimeMachine, live after | sec.gov, User-Agent with contact email |
| SEC `company_tickers.json` / `ticker.txt` via Wayback Machine | ticker, CIK | CIK | weekly-ish from 2017 / 2019 | web.archive.org |
| SEC bulk `submissions.zip` | issuer profiles, former names with dates, Form 25 / 15 filings | CIK | full EDGAR history | local copy (refresh by hand) |
| SEC daily form index | new Form 25-NSE / 25 / 15 filings | CIK | daily | sec.gov |
| Massive (ex-Polygon) reference tickers, `date=` snapshots | ticker, CIK, FIGI, name as of a date; delisting dates | CIK / FIGI | cached quarterly from 2003; current API entitlement varies | free Basic: two years of reference history; deeper history needs eligible plan |
| Nasdaq Trader `nasdaqtraded.txt` | every symbol traded in the Nasdaq system (NYSE, Amex, Arca, Cboe incl.), name, listing exchange | none | daily from 2026-05-15 + sparse Wayback copies from 2008 | public |
| Nasdaq symbol-change history | old -> new symbol, effective date | none | last ~12 months, accumulated daily | public |
| FINRA OTC Daily List | symbol / name changes, deletions, exchange-to-OTC moves | none | API from ~2019; text archives 2010-2018 (yearly zips 2010-14, daily DL_ files 2014-18) | API credential required per current documentation; text archives are a separate public path |
| Tiingo `supported_tickers.zip` | vendor price-coverage start/end, exchange; retired symbols included | none | some coverage starts in the 1960s; not listing dates | public file, no key |
| Alpaca corporate actions | symbol changes with CUSIP | CUSIP | from 2018 | free keys (optional secret) |
| Wikidata | NYSE / Nasdaq / NYSE American listings with ticker, start / end, CIK | CIK (2,667 of 4,207) | crowd-sourced, coarse dates (often Jan 1) | public SPARQL |
| rreichel3/US-Stock-Symbols (GitHub) | NASDAQ / NYSE / AMEX lists with names | none | daily since 2021-01 (sampled weekly), live after | public |
| SEC EDGAR full-text search | owner of a ticker quoted as "NYSE: XYZ" in 8-K filings | CIK | 2001-2003 (3+ letter tickers, >= 2 hits, >= 40 % share) | efts.sec.gov |
| Nasdaq FTP closing-cross files | daily symbol lists with names | none | Dec 2004 - Nov 2006 (631 days) | ftp.nasdaqtrader.com |
| CMU 2008 symbol list | 17,963 symbols with names | none | one date, Jan 2008 | public |
| Jay Ritter IPO list | IPO date, ticker, CRSP PERMNO, CUSIP | PERMNO | 1975-2025 (16,030 IPOs) | evidence table only |
| WRDS classroom S&P 500 history | PERMNO, ticker, index dates | PERMNO | back to 1925 | evidence table only |
| FRASER Bank & Quotation Record | monthly price tables by exchange, names only (no tickers) | none | 1928-1985 | PDF -> rows, evidence only |
| OpenFIGI filter (Bloomberg) | last ticker, name, FIGI of US equities incl. delisted; no dates | CIK linked by name | undated; placed in the CIK's last filing year | api.openfigi.com keyless, weight 0.25 |
| Nasdaq.com InfoQuotes symbol lists (Wayback) | name, ticker, market cap per exchange (Nasdaq, NYSE, AMEX, OTC BB) | CIK linked by name | 2000-2003, ~quarterly | web.archive.org, weight 0.5 |
| fja05680/sp500 (GitHub, MIT) | S&P 500 membership spans by ticker | none | 1996- | evidence table only |
| CSI public stock factsheets | vendor-local IDs, names, raw symbols and active/inactive claims | CSI ID, not CIK | vendor series endpoints only | collected three legacy exchange buckets; undated evidence only |
| OCC information memos | explicitly stated underlying-equity symbol transitions with effective/publication dates | CUSIP when stated | two bounded verified document examples | no option-only inference; no CIK guessing |
| Kibot public rosters | names, raw symbols, instrument type and vendor archive starts | none | undated inventory, including vendor-delisted flags | collected; equities filtered; evidence only |
| SEC fails-to-deliver | dated ticker, name, CUSIP and positive fails balance | CUSIP | 2004 onward; sparse observations | collector ready; live download not completed in this audit |
| Alpha Vantage LISTING_STATUS | ticker, name, exchange, IPO/delist provider claims | none | optional date snapshots from 2010 | collector ready; personal free key required |

Looked at and not used: stockanalysis.com yearly actions pages (from 1998, but the
free JSON returns only 50 rows per year); paid sources (CRSP, Norgate, Sharadar,
EODHD, Zacks ZHDM); Reddit (blocked from this machine, and threads point to the
same paid vendors). No free source found gives full ticker -> company identity before
~2004 with a company identifier. 2001-2003 is covered partly by SEC full-text
search; before that the release has ticker lifetimes (Tiingo), Wikidata
listings, Ritter IPOs and WRDS S&P 500 PERMNOs in `historical_evidence`, and
the FRASER tables (company names by exchange and month, 1928-1985).
Reference sets used only for checking, never in the build: royelee
(ticker, date, CIK) observations and Quant-Lodge symbol changes; see RESULTS.md.

## Pipeline

Source assessments in `data/state/source_assessments.json` can quarantine a
source from identity votes and ML label construction. Its original runs remain
available as disputed evidence with claimed CIKs separate from confirmed CIKs.
The cached 2017-2018 SEC directory is currently quarantined for stale Google and
Hertz mappings. Government/archival origin is not proof of temporal correctness.

Primary issuer transitions in `data/reference/verified_issuer_transitions.csv`
are explicitly scoped to a ticker and documented old/new CIKs. Corporate effective
dates override filing-window heuristics for those pairs, with source provenance.
They are not automatically first trading dates, and do not establish continuity
through later security cancellations/reissues.

1. **Snapshots -> runs.** Each source snapshot is a list of (ticker, issuer id, name).
   Consecutive snapshots with the same key are stored as one run
   `[first_seen, last_seen]` (`runs.py`). A key that disappears and comes back
   starts a new run, so gaps stay visible.
2. **Vote.** For each ticker, the timeline is cut at every run boundary. Each
   piece goes to the issuer with the largest total source weight. Pieces with two
   claimants count as conflict days.
3. **Merge.** Consecutive pieces of one issuer join. An unobserved gap between
   pieces of the same issuer is bridged and counted as inferred days. A gap
   between two different issuers becomes the uncertainty window:
   the old user ends somewhere in `[valid_to, valid_to_max]`, the new one starts
   somewhere in `[valid_from_min, valid_from]`.
4. **Pin with events.** An event inside the window fixes the date: a symbol change
   out of / into the ticker (Nasdaq, FINRA), a Massive delisting date, or a SEC
   Form 25 (effective 10 days after filing, Rule 12d2-2(d)). `end_reason` records it.
5. **Name-only sources.** Nasdaq directory runs attach to the overlapping issuer of
   the same ticker when the names agree (`matching.py`). Agreements add the source;
   disagreements are counted (`name_source_conflicts`) and are the candidate cases
   for the ML matcher.

## Checks added after the 2026-11-12 review

- **One ticker spelling.** Sources write classes and preferreds differently (SEC `BRK-B`,
  `ABR-PD`; Massive `BRK.B`, `ABRpD`; Nasdaq `ABR$D`). Every ticker is mapped to one form
  (`symbols.canonical`: `BRK.B`, `ABR.PRD`, `AAC.U`, `AAC.WS`, `XYZ.RT`) before anything is
  joined, and the API accepts any spelling.
- **CIK filing-coverage heuristic.** Vendor runs outside a window from first observed
  filing minus 90 days to last observed filing plus two years are split and may be
  relinked by name. This is a heuristic, not legal entity lifetime or an exact
  reorganization date: CIKs do not expire, and public filing coverage can be incomplete.
  Affected output periods carry `identity_quality_flags=cik_lifetime_heuristic`,
  `boundary_basis=filing_coverage_heuristic`, and confidence capped at 0.60.
  This rule still needs replacement by verified corporate-action evidence.
- **Missing CIKs filled by name.** Periods with no CIK from any source (not ETFs) get the
  unique SEC CIK whose name matches and whose lifetime covers the period
  (`cik_source = name_match`).
- **Company-level forms.** A Form 25 / 15 filed by a CIK only pins a ticker that CIK used
  alone in the year before (one fund of a trust must not close the trust's other funds).
- **Censored backfills.** A period that ends only because a backfill source stops (Massive
  history ends at its last quarterly date) stays open when today's Nasdaq directory still
  lists the ticker under a matching name.
- **Bounded inference.** A same-issuer gap longer than 2 years is not bridged; listing events
  more than 400 days before the first observation do not widen `valid_from_min`.
  Pending future-effective events do not close a currently observed period today.
- **Date semantics.** Tiingo endpoints are coverage facts, never listing/delisting pins.
  FINRA uses effective dates; legacy announcement-only records are unconfirmed until
  refreshed. Malformed dates are quarantined. Coarse dates do not become exact pins.
- **Source dependence.** SEC archive mirrors, Massive history/daily and Nasdaq/RR
  directories count as publisher families for voting and confidence. `n_sources`
  retains origin-file counts; `n_source_families` gives the collapsed count.

## Output tables (`data/release/`)

`identity` - one row per ticker x issuer period:
`ticker, segment, issuer_id, cik, figi, issuer_name, names_seen, exchange, sec_type,
valid_from, valid_to (empty = still active), valid_from_min, valid_to_max, is_active,
end_reason, next_ticker, sources, n_sources, n_obs, conflict_days, inferred_days,
confidence, name_source_hits, name_source_conflicts`.

`tickers` - one row per ticker: `n_issuers, n_segments, first_seen, last_seen,
is_active, reused, boundary_gap_days, conflict_days, single_source_share,
collision_risk_score`.

`events` - every dated event from every source.

`fraser_listings` - Bank & Quotation Record 1928-1985: archival OCR name evidence
printed in at least 3 distinct issue months, after conservative noise filtering.
Full-name matches are retained only as `candidate_*` identifiers; canonical CIKs
remain blank. The month envelope establishes no continuity, listing dates,
exchange verification or ticker mapping. `fraser_quality.json` records filtering.

`changes.csv` - what each daily run detected (new periods, closed periods).

## Index membership (`index_membership.parquet`)

Which security was in which index on which date. Built by `scripts/build_indexes.py`
from files cached in `data/raw/indexes/`; read with `api.index_members(index, day)`.
One row per (index, source, ticker, span); sources are kept side by side, not merged.

| Index | Source (licence) | Reach | What it is |
|---|---|---|---|
| sp500 | fja05680/sp500 (MIT) | 1996-01-02 on | dated rosters of tickers; 487 names on the first day, so 1996-2000 is incomplete |
| sp500 | lawcal/sp500-components-history (MIT) | additions back to 1957, reliable from 2007-03 | ticker, CIK, date added, date removed (`*` = approximate) |
| sp500 | WRDS classroom table | 1925-12-31 to 2022-12-30 | PERMNO spans; about 450 of 500 members, stops in 2022 (`end_basis=source_ends`) |
| sp500, ndx, sp400, sp600 | Wikipedia (CC BY-SA 4.0) | change tables from 1976 / 2007 / 2012 / 2019 | today's list rolled back through the dated add/remove table |
| ndx | jmccarrell/n100tickers (MIT) | 2007-01-01 on | 1 January roster + dated changes; replay matches every later 1 January roster |
| djia | Wikipedia (CC BY-SA 4.0) | 1884-07-03 on | full roster at each change, company names only; a rename starts a new span |
| djia | unliftedq/index-constitution (MIT) | partial | ticker spans, used to put tickers on the Wikipedia names |

`start_basis=left_censored` means the member was already in at the source's first date:
`start_date` is then that first date, not the true entry. `issuer_id` comes from the
identity table (same ticker, period overlapping the span the longest, source CIK
preferred); it is empty where the identity table has no period (most spans before 2001).
`index_membership_quality.json` holds the counts and the cross-source agreement.

Not covered yet: Russell 1000/2000/3000 (annual membership PDFs exist on the Wayback
Machine for 2000, 2003-07, 2009-18, 2020-22), S&P 100, Dow Transportation and Utility
averages, S&P 500 members missing from the WRDS table before 1996. iShares holdings
files would give monthly rosters from 2006-09 but their terms forbid automated copying,
so they are not collected.

## Collision Risk Score (0-100)

    raw   = 1.0 x (issuers - 1)
          + 0.5 x min(boundary gap years, 4)
          + 1.0 x min(conflict years + share of single-source periods, 2)
    score = 100 x (1 - exp(-raw))

0 = one issuer, well observed. A reused ticker starts at 63; three users with
fuzzy boundaries passes 90. The weights are a transparent prior, not fitted; the
ML part of the project tests whether the score predicts real join errors.

## Confidence (per period)

`0.45 + 0.2 x (publisher families - 1) + 0.08 x log10(observations + 1)`, capped to [0.05, 1],
times the share of days without a competing claim; capped at 0.60 for filing-window splits
and at 0.30 for undated OpenFIGI periods. Heuristic, documented so it can
be replaced by a calibrated model.

## How far back ticker history can go (and why)

CRSP, the academic reference, rebuilt its pre-1972 history from printed sources
(Commercial and Financial Chronicle, the Bank and Quotation Record, Moody's / S&P
dividend books, the New York Times), not from an exchange file. Its own documentation
(CRSPAccess data descriptions) says NYSE tickers before July 1962 are blank and some
1970s-1980s Nasdaq ticker histories are missing or out of order. So before the 1960s no
source, paid or free, has a complete ticker history: the identity unit is the company
name. This project follows the same route for 1928-1985 with the FRASER Bank and
Quotation Record (names by exchange and month, `fraser_listings`). The Yale NYSE
1815-1925 firm list (671 firms, names and sectors, no tickers) is kept in data/raw for
reference. OpenFIGI's filter endpoint adds the last ticker and name of about 111,000 US
common stocks Bloomberg knows, delisted included, without dates (`ref_openfigi_us_equity`).
The filter pages through at most 15,000 results per query, so large types are split by
`stateCode`; securities without a state code cannot be reached that way (67,057 of the
111,120 common stocks were retrieved, 19,235 of them with placeholder tickers like 7777666D).

OpenFIGI last tickers enter the identity build as source `openfigi_last`
(`scripts/compile_openfigi_last.py`, weight 0.25). A name is linked to a CIK only when
its normalized form equals a current or former SEC name held by exactly one CIK
(fuzzy matches were removed after the 2026-11-13 audit: 10 of 11 sampled were a
different company). The claim is placed in the last year the CIK filed under that
name. `build.trim_undated_claims` then (a) drops it when the ticker already has a
dated claim for the same CIK, so an undated row can never move a dated boundary,
(b) drops it when another issuer has dated evidence for the ticker in the window, and
(c) when the CIK has a dated listing history under other tickers, moves it to the 365
days after that history ends (a bankruptcy Q symbol follows the delisting; it does not
belong in the last filing year). Periods made only of these rows carry
`identity_quality_flags=undated_last_ticker`, confidence capped at 0.30, and
`api.resolve` returns them as `uncertain`: the company is likely right, the dates
are a placement, not an observation.

## Trading-day evidence: Reg SHO lists and FINRA short volume

Two public files show that a symbol existed on given days.

- `regsho_evidence.parquet` (`scripts/backfill_regsho.py`): Nasdaq Reg SHO threshold
  lists, one per trading day since 2005-01-07, with ticker and company name. A stock is
  listed only on days with large delivery failures, so the days are sparse.
- `finra_traded_runs.parquet` (`scripts/backfill_finra_shvol.py`): FINRA daily short-sale
  volume files since 2009-08-03 for exchange-listed and OTC symbols, reduced to runs of
  days per ticker. No name and no identifier. A run starting on 2009-08-03 is
  left-censored.

They enter the build in three ways.

1. `scripts/compile_regsho.py` turns each Reg SHO row into a dated claim (source
   `regsho`, weight 0.5) when the printed name equals an SEC name held by one CIK
   around those days.
2. `build.correct_vendor_ciks`: a vendor CIK is replaced by the Reg SHO CIK when the
   two overlap on a ticker, the names agree, and no SEC source backs the vendor CIK.
   The claim is marked `cik_check=corrected_by_dated_name`.
3. `build.date_from_observed`: an undated OpenFIGI last ticker seen in these files
   within 90 days of its placed window takes the observed days (source
   `openfigi_last_observed`, flag `last_ticker_observed_dates`, basis
   `trading_days_finra_regsho`, confidence capped at 0.50). A Reg SHO claim is widened
   to the cluster of days the ticker traded. Observed days never cross a dated claim of
   another issuer or leave the CIK's filing lifetime. Sightings more than 180 days
   apart are separate clusters.

Limit: the days are observed, the company is still a name match. A ticker reused by an
issuer the database does not know, inside one cluster, would be dated wrongly.

## 10-K Item 5 symbols, 1993-2003 (`tenk_item5`)

`scripts/backfill_tenk_symbols.py` reads EDGAR-CORPUS (Loukas et al. 2021, Zenodo record
5528490, CC BY 4.0), which holds every 10-K split by item, one zip per year. In Item 5
the filer states under which symbol its stock trades: 49,194 mentions from 9,438 CIKs
(`tenk_symbol_mentions.parquet`, with the sentence). `scripts/compile_tenk.py` keeps
39,313 claims (source `tenk_item5`, weight 0.6, family `sec`): it drops sentences that
also name a former symbol, symbols stated by two CIKs in the same year (a subsidiary
quoting its parent) and CIKs absent from the SEC issuer table.

The issuer is exact, the date is not: the corpus gives a report year, so each claim
covers that calendar year. Periods known only from this source carry
`identity_quality_flags=report_year_dates` and `boundary_basis=tenk_report_year`;
their boundaries are 1 January and 31 December, not events. About a third of 10-Ks
state a symbol, so a company can have missing years (MSFT: 1995, then 2001 onward).
`build.drop_contradicted_search_claims` removes a full-text-search owner (`edgar_fts`)
when a 10-K of another CIK states the ticker over the same days.

Effect: periods starting before 2003-10-02 went from 4,375 to 14,151; S&P 500
membership spans resolved to an issuer from 82.6 % to 89.2 % (fja05680) and from about
51 % to 58.8 % (WRDS list from 1925).

## Scope: stocks on the NYSE or the NASDAQ (`scope.py`)

The project is about stocks listed on the NYSE or the NASDAQ. Every identity period gets
three columns:

- `security_class`: common_stock, adr, fund, warrant, right, unit, preferred or unknown.
  It comes from the source's security type; a symbol stated in a 10-K Item 5 is the
  registrant's common stock; otherwise a few words in the name (ETF, warrants, units).
- `exchange_group`: NYSE, NASDAQ, NYSE American, NYSE Arca, Cboe, OTC, regional, other or
  empty. Source spellings (XNAS, Nasdaq, NASDAQ) are merged. For 10-K claims the exchange
  is the one named closest before the symbol in the sentence; for Reg SHO claims it is the
  market category of the list (Q, G, S = NASDAQ; U = OTC).
- `scope`: `nyse_nasdaq_stock` (common stock or ADR on NYSE or NASDAQ), `other_security`,
  `other_venue`, or `unknown` (class or exchange not known).

`nyse_nasdaq_stocks.parquet` / `.csv.gz` hold the in-scope periods only. The other rows
stay in `identity`: a ticker reused by a fund or an OTC shell still mixes companies for
anyone who joins on tickers. Limit: the exchange is the last one a source gave for the
period, so a company that moved from NASDAQ to NYSE inside one period shows NYSE only.

## Start dates before 1993

EDGAR starts in 1993, so the first observed day of an old ticker is not its first trading
day. Five sources move the first known period of a ticker back. All require the same
ticker and a matching company name (`build._same_company`), never touch a start that is
documented by a verified transition, and count the added days as inferred.

1. `build.start_from_ipo`: the Ritter IPO list (1975 onwards) gives the offer date. Flag
   `start_from_ipo_date`. If the first period is a 10-K report-year claim (1 January) and
   the IPO falls in that year, the start moves forward to the IPO date.
2. `build.start_from_directory`: NASDAQ Fact Books, year-ends 1982-1992
   (`scripts/backfill_nasdaq_factbook.py`, OCR text from the Internet Archive). The start
   moves back to the earliest year-end that printed the ticker with a matching name. Flag
   `start_from_directory_sighting`; the true first day is still unknown (left-censored).
3. The same function also reads the SEC filings on microfiche (next section): the start
   moves back to the earliest report that gave the ticker for a matching company. Flag
   `start_from_sec_fiche`.
4. Public symbol lists of 1990-1996 (section below): the start moves back to the earliest
   list that printed the ticker with a matching name. Flag `start_from_symbol_list`.
5. The NYSE's own directory of November 2000 (section below) prints each company's
   original listing date. Flag `start_from_nyse_listing_date`.

The function walks back in time from the first known day and keeps the earliest match.
It stops at a symbol list that prints another company on the ticker: nothing older than
that list is used. When the period has no exchange, it takes the exchange of the
matching sighting nearest to the known period.

Limits. A ticker given up and taken back by the same company between the early date and
the first observation would not be seen. The Fact Books also print market-maker
identifiers that look like symbols, so a Fact Book row is used only to extend a company
already known. The 1985 book is missing and the 1986 and 1989 scans are mostly unreadable.

## SEC filings on microfiche, 1974-1992 (`sec_fiche`)

The Internet Archive holds scans of pre-EDGAR filings (collection
`securities-exchange-commission`): Disclosure Inc. fiche for 1973-1980 (company names
starting with C only), a few SEC films, and Q-Data "SEC File" fiche for 1982-1992.
`scripts/backfill_sec_fiche.py` reads the OCR text of each fiche dated up to 1992 and
keeps facts only (the list of documents, each cover page, the sentences around the word
"symbol"); the scans and full texts are not stored. `scripts/compile_sec_fiche.py` turns
them into `sec_fiche_symbols.parquet`: company, date, ticker, exchange, and the sentence.

How a row is read.

- Disclosure header: the typed line `Exch: NYSE/DBD` next to the company name.
- Q-Data: the first frame lists the documents (company, form, period). When the list and
  the document texts line up one to one, the ticker is the one the document states
  ("listed on the New York Stock Exchange under the symbol XYZ"). When they do not line
  up, a symbol is given to a listed company only if exactly one nearby company has a name
  the symbol fits (layout `qdata_by_name`, symbols of three letters or more).
- Dropped: sentences about a former or future symbol, documents stating more than four
  symbols, exchange symbols longer than three letters and NASDAQ symbols shorter than
  four (the rule of the time; a few real exceptions are lost).
- `date` is the report period; when it is unread or further than two years from the
  fiche's year, the fiche date is used (`date_basis` = `fiche_day` or `fiche_year`, the
  latter meaning 31 December of the fiche's year). No date is later than 1992-12-31.
- `cik` is filled only when the printed name equals an SEC name held by exactly one CIK
  that was already filing when EDGAR opened.

How the build uses it.

1. A row whose company matches a known owner of the ticker only moves that owner's first
   start back (rule 3 above).
2. `build.fiche_claims`: a row for a company the other sources do not know under that
   ticker (a firm that died or changed symbol before 1993) becomes a claim over the year
   ending on its date, source `sec_fiche`, weight 0.5. Conditions: the row names the
   exchange, and the ticker's letters fit the company name or two different fiche give
   the same pair. Periods built only from these claims carry
   `identity_quality_flags=fiche_report_dates` and
   `boundary_basis=sec_fiche_report_period`. An issuer without a CIK is identified by its
   name (`issuer_id` = `NAME:...`).

Limits.

- OCR. Company names can keep a misread character; a symbol can be misread.
- A period built from fiche ends at the last report that was read, not on the last
  trading day, and starts one year before the first report (or at an IPO or directory
  date). Later events do not move its end.
- The same company can appear twice on a ticker, once under its pre-1993 name without a
  CIK and once under its later name with a CIK (Tyco Laboratories, then Tyco
  International). The names differ too much to merge safely, so `relation_to_previous`
  says `different_company` for some real continuations. Counts of reused tickers that
  include `sec_fiche` periods are therefore upper bounds.
- A sighting of a known owner that is not the ticker's first period is not used.
- Of 9,928 fiche dated up to 1992, 3,136 had no OCR text at the archive on 2026-11-14 and
  3,250 gave no usable symbol (mostly quarterly reports). About 15,000 more fiche of the
  collection carry no year label and were not read. Coverage is uneven: 1988 and
  1990-1992 are dense, 1984-1987 almost empty.
- The fiche were published by Q-Data and Disclosure Inc.; the filings themselves are
  public SEC records. Only facts and one short sentence per row are kept.

## Symbol lists 1990-1996 (`symbol_list`) and the NYSE directory of November 2000

`scripts/backfill_symbol_lists.py` reads five ticker lists that were shipped with
investment software or data services and are archived on shareware CD-ROMs
(discmaster.textfiles.com), and one directory published by the NYSE itself.

| List | Day used | Content |
|---|---|---|
| `symb_all_1990` | 1990-07-29 (file date) | Lotus sheet: name, ticker, market code |
| `symdex_1990` | 1990-12-31 (estimated) | Dow Jones symbol index: name, ticker |
| `company_lst_1993` | 1993-06-12 (file date) | name, ticker, market code |
| `company_lst_1994` | 1994-01-01 (file date) | name, ticker, market code |
| `netmci_1996` | 1996-05-01 (month only) | name, ticker with market suffix |

Output: `symbol_list_sightings.parquet` (company, date, `date_basis`, ticker, exchange).
The raw files are not redistributed; only the facts are kept.

Reading rules.

- Rows for indexes, funds, preferred shares and foreign markets are dropped.
- The SYMDEX file carries a 1991 date but its content is older: it holds 71 % of the
  tickers of 1990 IPOs and 11 % of those of 1991. It is dated 1990-12-31
  (`date_basis=list_estimated`). Its exchange codes are wrong for many NYSE and AMEX rows
  (General Electric is coded AMEX), so only its NASDAQ code is used and the other rows
  keep an empty exchange.
- A NASDAQ row with a symbol of fewer than four letters, or an exchange row with more
  than three, is dropped: damaged cells and class shares written without their dot.
- Against the periods the database already knew, the exchange printed by the lists agrees
  in 94 % of cases for 1993 and 1994, 89 % for 1990 and 87 % for 1996.

The NYSE directory is the page set `nyse.com/listed/` captured by the Wayback Machine on
2000-11-09. Each company page gives the symbol, the company name, the issue type and the
date the company was first listed. Output: `nyse_listing_dates.parquet`. Only symbols of
common stocks are read. The page prints two-digit years: "00" is read as 2000, every
other year as 19xx. Of 2,903 symbols read, 2,293 carry a date; the earliest is 1950.
Companies listed before 1950 (General Electric, AT&T, Abbott) have an empty date on
their page, and so do some recent ones, so they get no start from this source.

How the build uses them.

1. Start dates (rules 4 and 5 above).
2. `build.fiche_claims`: a list row for a company the other sources do not know under
   that ticker becomes a claim from the first to the last list that prints the pair,
   source `symbol_list`, weight 0.5. The claim is cut where a list in between prints
   another company on the ticker. Conditions: one of the lists names the exchange; the
   ticker's letters fit the name or two lists give the pair; the ticker has no known
   owner with a matching or possibly matching name (`build._possibly_same`: a
   distinctive word in common and a name score of 0.60, or the same distinctive first
   word). Periods built only from lists carry `identity_quality_flags=symbol_list_dates`
   and `boundary_basis=symbol_list_snapshots`.
3. `build.drop_sandwiched_weak_claims`: an owner read from a filing's text (10-K sentence
   or full-text search) is dropped when a list, fiche or Fact Book prints another company
   on the ticker before it and that same company holds the ticker after it. Example: the
   lists print Deere & Co on DE in 1990-1996 and Deere holds DE from 2003, so a
   text-derived owner of DE for 1996-2003 was a misread. The NYSE listing date is not
   used for this rule.
4. `build._merge`: two periods of one issuer that both come only from fiche or lists are
   joined across a gap of up to 2,200 days. These sources are snapshots years apart, so a
   gap between two of them is not an absence.

Limits.

- A list period starts at the first list and ends at the last one that printed the pair.
  Half of them are a single day: the company was on one list only. The true first and
  last trading days are unknown. 1990-1996 is covered by five days in total.
- The NYSE listing date is the day the company was first listed, not the day it took the
  symbol it had in 2000. A company that changed symbol between its listing and 2000 gets
  a start that is too early. Only a 1990-1996 list showing another company on the symbol
  stops it. Periods with this flag are inferred, not observed.
- The directory covers companies listed in November 2000 only. It says nothing about
  companies delisted earlier.
- The lists were compiled by software vendors and hobbyists. Names are abbreviated
  ("FORD MTR CO DEL"), and a row can be wrong.
- As for the fiche, the same company can appear under a name-based issuer and later
  under its CIK when the names differ too much to match.
- Not read yet: NASD Notices to Members 1984-1996 (dated symbol changes), the Nasdaq
  symbol file of May 1998, the AMEX and CBOE lists of 1996-1997.

## Start rules after the audit of 15 November 2026

The audit (`docs/AUDIT_2026-11-15.md`) found that loose name matching and missing limits had
moved starts back by decades: JPMorgan Chase from 1969 instead of 2000, Root Inc from 1986,
and Ball Corp matched to a Ballston Spa bank. Start extensions now follow these rules:

1. **Strict name test (`build._same_company`).** There is no substring score. The first words
   must agree, the token-set score must reach 0.85, and list abbreviations are expanded (INDS,
   INTL, MGMT and others). Acronyms count (IBM is International Business Machines), and
   single letters are joined (T S R is TSR).
2. **The issuer's name of that time (`build._names_at`).** Before an issuer's SEC name history
   starts, only its earliest recorded name counts. A successor does not inherit a
   predecessor's symbol.
3. **Floors (`build.start_floor`).**
   - No start before the end of another (non share-class) ticker of the same CIK.
   - For a new registrant (CIK of 1,000,000 or more, or first filing in 1997 or later), no
     start more than 90 days before its first filing.
   - No start before the end of the previous holder of the ticker.
4. **Old NYSE listing dates.** A listing date before 1997 is used only when a symbol list or
   microfiche shows the same ticker for the same company.
5. **IPO list.** The search stops at the nearest IPO on or before the period's start, and an
   older homonym is never used.
6. **Every holder.** Start extensions now apply to every holder of a ticker, not only the first.
   Sears now holds S from 1989, after a 1977 microfiche company.

Other boundary rules from the audit:
- A company-level Form 25 (often filed for a bond or a preferred) never closes a ticker
  still in the latest daily files. IBM, Verizon and McKesson had been shown as delisted.
- Temporary Nasdaq fifth letters (D, E) are not ticker changes.
- A symbol change pins a later holder's start only within 400 days.
- A venue-level source naming NYSE American wins over sec_daily's coarse "NYSE".

## NASD Notices to Members (`nasd_notice`) and the lists of 1987-2003

`scripts/build_nasd_sightings.py` turns the notices that `collect_historical_documents.py`
parsed (59 notices, 1984-1996), plus the other 141 table-bearing notices of 1983-1996 parsed
with the same parser (`data/raw/nasd_full/new_nasd_claims.parquet`), into dated NASDAQ
sightings. The file is `nasd_notice_sightings.parquet`: 11,838 rows and 7,238 tickers,
1983-01-20 to 1996-03-22.
- NMS entries and deletions are dated by their printed day.
- A symbol change gives the new symbol on the change day and the old symbol the day before.
- Warrants, units, rights and preferred issues are dropped.

The build uses these sightings like the symbol lists: they can move starts back, add
companies, and stop a walk-back at another company.

`scripts/backfill_symbol_lists.py` also reads normalized lists from
`data/raw/symbol_lists_extra/` (`extra_rows`). Each list was collected and checked by hand:
- Usenet and BBS lists of 1987-1994: Random Walk BBS, misc.invest, Value Line and NYSTX09.
- Software data files of 1993-2001: CompuServe, NewsEdge, WealthBuilder, NetMCI, Prophet,
  Intuit, OLSQ, CSI, Moody's, MIVT, Investor/RT, EasyStock and Onespace.
- The NYSE's letter index pages captured by the Wayback Machine, eight half-years from 1999-11
  to 2003-02. They return 404 after 2003-04.

Intuit's retired-issue records are not used: their date is unknown. The 1995 CRSP name-history
file found on a 1990s web page was not used: it is proprietary.

Two dated event files are read the same way (`events_to_sightings`: a listing or a new
symbol on its day, a removal or an old symbol the day before):
- `nyse_factbook_events_1979_1994.csv`: new listings and removals printed in the NYSE Fact
  Books (967 rows with a printed ticker). A removal dated only by its year says the stock was
  still listed on 1 January; a listing dated only by its year says it was listed on 31 December.
- `nasdaqtrader_dailylist_1998_2004.csv`: 6,717 Nasdaq and Amex Daily List events (deletions,
  symbol changes, listings) captured by the Wayback Machine.

With the five original lists, the file holds 292,309 sightings for 34,418 tickers. Raw files
stay local; only the facts (ticker, company, date, exchange) are kept.

The NASDAQ Fact Book series covers year-ends 1982-1994 (13 editions; the 1985 book is
missing). The archive's own OCR recovered about 30 % of the printed symbols, so the page
images were re-read with a better OCR (`data/raw/nasdaq_factbook/reocr_rows.csv`, read by
`backfill_nasdaq_factbook.reocr_rows`): 69,442 rows and 18,365 symbols in all. Many names stay
garbled; Fact Book rows only confirm a company already known under the same ticker, so a
garbled name is ignored, never added as a company.

Two fixes of 16 November 2026: before an issuer's last SEC name change, only the dated former
names count, and the current name counts from the last change on (XOM now starts in December
1999); and two periods of the same issuer that a start extension brings within 730 days are
joined (`build.rejoin_same_issuer`: MSFT is one period from 1986). A Yahoo industry index of
1998-1999 was collected and not used: it lists several symbols per company.

Limits.
- Lists are snapshots: a period built from lists starts at the first list and ends at the last
  one that prints the pair.
- Several lists give no exchange.
- Some names are truncated (Moody's cuts them at 29 characters).
- The NYSE index pages give no issue type, so a few short-symbol notes or funds remain.

## Additions of 16 November 2026 (second pass)

- **NYSE Fact Book rows without a ticker** (`scripts/build_nyse_factbook_events.py`): a listing
  or removal gets the ticker of a symbol list or microfiche row naming the same company on
  the NYSE (or an unknown exchange) within five years, on the right side of the event, when
  exactly one ticker matches (699 rows; `date_basis` ends in `+ticker_by_name`).
- **nasdaq.com whole-exchange lists, 2000-2004** (21 quarters in `symbol_lists_extra/`): from
  2001-Q2 about 12,000 symbols a quarter; OTC Bulletin Board rows carry `OTC`.
- **Forbes 500s 1980-1989 and S&P Stockpak 1980** (`scripts/build_magazine_lists.py`,
  `magazine_list_sightings.parquet`, flag `start_from_magazine_list`): re-read page images with
  roughly one bad row in 10 to 30, so they only confirm a company already known under the same
  ticker. They never add a company and never stop a walk-back.
- **Date-aware CIK by name** (`build.sec_name_adoptions`): a CIK that took a name after an
  earlier one is not given to a period that starts more than two years before it took it
  (CMB 1988 is not JPMorgan's 19617).
- **Curated primary claims** (`data/reference/curated_primary_claims.csv`,
  `scripts/build_curated_primary.py`, source `curated_primary`): periods read by hand from
  exchange notices and SEC filings. Google: GOOG is Google Inc. from 2004 (Class A, then Class
  C from 3 April 2014), GOOGL is Google Inc. Class A from 3 April 2014, and Alphabet takes both
  on 2 October 2015.
- **Dead companies hidden by a later lookalike** (`build._unknown_owners`): a loose name match
  against the ticker's known holders counts as "maybe renamed" only when they start within
  three years of the printed days (or of October 2003 for older lists). Mobil Corp (MOB to
  1999) is no longer hidden by Mobilicom (MOB from 2022).
- **Public copies** (`scripts/export_public.py`): release files without CUSIPs; see
  `DATA_TERMS.md`.

Known limits left: a vendor period without CIK can split a company (GE 2021-2026 "GE
Aerospace"); CMB 1969-2001 joins the old Chase Manhattan and Chemical-renamed-Chase.

## Daily update: local run and bounded follow-up

The saved 13 November run detected 22 changes but retains a failed SEC Form25/15
request for `form.20261111.idx`; it is not evidence that every source refreshed
without errors. Subsequent stored events/checkpoints reach November 12. The
collector intentionally processes completed prior dates, so November 13 was not
yet due during the November 13 run.

A bounded read-only check on 14 November reached the official quarter
`index.json` (150 files) and the November 13 form index (15 Form25/15 lines).
The quarter metadata omits November 11 and lists November 10, 12 and 13; the
missing day's direct request returns403. An absence is therefore established
from actual directory metadata, not guessed from a403 alone. This follow-up did
not mutate production events or prove that the scheduled GitHub job has run.
The hosted workflow remains untested because a repository has not been created.

## Independent audit of 2026-11-13 (findings still open)

An outside reviewer tested 223 dated cases written before looking at the database.

- Issuer named on a dated answer: 0 wrong out of 162. Correct by era of the probe:
  0 % before 2001 (nothing is resolved there), 79 % for 2001-2010, 93 % after 2010.
- Boundary dates: median error 4 days, 70 % within 31 days. Mergers are worst
  (median 32 days); quarterly-snapshot periods end up to one quarter early.
- 76 % of dated periods start on a snapshot date (5,600 on 2003-10-02): these starts
  are left-censored, not events. Read `valid_from_min`, not `valid_from`, for them.
- 46 % of closed periods have no `end_reason`; their end is the last snapshot, a median
  21 days before the last price.
- At least 65 long periods carry a wrong vendor CIK that passed the name check
  (ALXN on Vanda Pharmaceuticals, CHK on Canal Corp).
- ETFs flip between a FIGI id and the trust CIK (304 fake issuer changes), which also
  inflates the `reused` flag.
- 351 periods come from the SEC full-text search alone, most one day long on a 1 July;
  about 20 interrupt the true owner (NKE given to Finish Line for a day).
- Bankruptcy Q tickers were found in 1 of 13 cases; same-issuer gaps are bridged over
  a delisting (HTZ continuous through 2020-21).


## Academic foundations and the implemented scope

The project is a financial-domain dataset and an evidence audit. Established
record-linkage, temporal-linkage and selective-prediction research informs its
design; combining these ideas does not establish a new general algorithm.

| Reference | Relevance here | Implemented scope and distinction |
|---|---|---|
| Fellegi and Sunter (1969), [A Theory for Record Linkage](https://doi.org/10.1080/01621459.1969.10501049), JASA 64(328), 1183–1210 | Matching, nonmatching and insufficient evidence are different decisions | The resolver has an uncertainty outcome. Its heuristic confidence is not a fitted Fellegi–Sunter likelihood ratio or a calibrated probability. |
| Dong, Berti-Equille and Srivastava (2009), [Integrating Conflicting Data: The Role of Source Dependence](https://www.lunadong.com/publication/dependence_vldb.pdf), PVLDB 2(1), 550–561 | Copied claims can inflate apparent agreement | Known publisher families are grouped; the new source diagnostics measure overlapping and exclusive support. Bayesian dependence learning from this paper is not implemented. Unknown genealogy is left explicit. |
| Li, Dong, Maurino and Srivastava (2011), [Linking Temporal Records](https://www.vldb.org/pvldb/vol4/p956-li.pdf), PVLDB 4(11), 956–967 | Similar names can refer to different entities at different times | Dated claims and uncertainty windows organize identity reconstruction. The paper's time-decay/global clustering algorithms are prior art, not reproduced methods in this package. |
| Li et al. (2012), [CHRONOS: Facilitating History Discovery by Linking Temporal Records](https://www.vldb.org/pvldb/vol5/p2006_peili_vldb2012.pdf), PVLDB 5(12), 2006–2009 | Explaining an entity's history and linkage decisions | Provenance, research corrections and distinct historical layers make the financial application inspectable. This is a domain adaptation, not a CHRONOS replication. |
| El-Yaniv and Wiener (2010), [On the Foundations of Noise-free Selective Classification](https://www.jmlr.org/papers/volume11/el-yaniv10a/el-yaniv10a.pdf), JMLR 11, 1605–1641 | Coverage and accepted-error should be assessed together | Fixed-margin held-out diagnostics report both values; sampled noisy issuer labels do not satisfy a noise-free guarantee. |
| Geifman and El-Yaniv (2019), [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html), ICML/PMLR 97, 2151–2159 | Prediction and rejection can be modeled jointly | The package currently evaluates fixed rejection margins around existing model decisions. It does not train SelectiveNet or claim its guarantees. |
| Traub et al. (2024), [Overcoming Common Flaws in the Evaluation of Selective Classification Systems](https://papers.nips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html), NeurIPS 37 | Aggregate selective metrics can obscure important failure types | Overall and hard-same-ticker curves are reported separately, with sample sizes and errors. AUGRC is not implemented. |
| Shumway (1997), [The Delisting Bias in CRSP Data](https://www.tylergshumway.org/Shumway-DelistingBiasCRSP-1997.pdf), Journal of Finance 52(1), 327–340 | Retired securities and omitted terminal returns can change financial conclusions | The project preserves delisted/retired identity evidence. It does not supply corrected delisting returns or establish a survivor-bias-free return panel. |

[CRSP's identifier documentation](https://www.crsp.org/crsp_pdf/crsp-us-stock-indexes-databases-data-descriptions-guide-crspaccess/)
distinguishes permanent security and company identifiers from changing tickers
and CUSIPs. Local curated security-line identifiers in this project are explicitly
scoped references, not substitutes for CRSP PERMNO/PERMCO or globally issued IDs.

Local reading copies are recorded in
`data/raw/literature/2026-11-14/manifest.json`: seven full PDFs were downloaded,
checked as PDFs and hashed. The Shumway author-PDF request returned HTTP502 in
this run; its verified reference/link remains listed rather than pretending that
all eight PDFs were acquired. Paper availability and implemented methods are
separate claims.

### Reproducing the selective-matching experiment

Run `python scripts/evaluate.py` after installing the `research` extras. Each
pair's logistic/boosting scores come from a fold that excludes both endpoint
CIKs. The script retains pair position and split number in
`data/release/name_model_oof.parquet`, then evaluates seven prespecified margins:
0, 0.1, 0.2, 0.3, 0.4, 0.45 and 0.49. A score receives a decision when
`abs(score - 0.5) >= margin`; accepted error is mistakes divided by accepted pairs.
Zero accepted pairs produce undefined error. The exported review queue uses
same-ticker status, model disagreement and distance to the decision, without
using label outcomes to rank records. It is a review aid, not automatic relabeling.

The figure is regenerated by the same command. No margin is selected using these
evaluation outcomes, and the production resolver is not switched to a threshold
chosen from the curves. CIK-disjoint splits still do not guarantee corporate-family
separation. High scores against weak labels cannot validate legal reorganizations,
security classes, event dates or the information available at a historical time.

## Second continuation: historical claims and legal handoffs

The bounded historical-document collector adds 9,995 attributed claims from a
7 April 1997 mailing-list inventory and six NASD notices published in 1984,
1989 and 1993. These remain evidence-only inputs. Publication day is stored
separately from the underlying inventory's unknown observation date and from
announced/reported action dates. NMS designation and NMS-status deletion are
not initial listing and delisting. Fixed-width fields with spaced class or
warrant suffixes are quarantined rather than converted to a different symbol.
No CIK, continuous issuer span or training label is inferred from these sources.

Seven additional handoffs use primary old/new registrant filings to pin legal
end-of-day identity dates: CBAT, DMRC, NVRI, XOM, UROY, XPRO and REAX. Both raw
claims and the exact primary URLs remain inspectable. Announced trading dates
are not independently verified first sessions. At this second milestone,
GORO's contradictory listing statements prevented a safe ticker pin or gap.
The third continuation below resolves its first session with direct exchange
evidence; the earlier uncertainty remains in the journal. See
[the adjudication packet review](ROUND2_REUSE_ADJUDICATION.md).

The reconstructed identity table now excludes the primary-documented HTZ gap
for CIK 1657853, 30 October 2020 through 8 November 2021 inclusive. Apply this
after CIK enrichment, clipping both exact and possible date windows. A period
that extends on both sides is split; a period wholly inside is removed. No
successor is manufactured from a period that ended earlier. Other CIKs and
alternative tickers are unaffected. `symbol_gap_exclusions.parquet` records
the exact exclusions and provenance used; the release gate rejects a matching
candidate that crosses one. A resolver `unknown` during this interval means no
remaining candidate, not proof of global ticker absence or issuer extinction.

## Versioned raw-information ML extension

`python scripts/evaluate_ml_round2.py` compares one predeclared representation
extension with the legacy representation on the same frozen pairs and issuer
folds. Seventeen features retain original digits, legal forms, share classes,
slash tags and old/holding designations that normalization can erase. The
learners and fixed 0.5 thresholds are unchanged; no hyperparameter search is
used. All 13 inspected same-ticker rows are excluded from every training fit for
both representations. The primary comparison has 20,591 nondiagnostic weakly
labelled pairs; the 13 rows are reported only as post-hoc diagnostics.

Saved predictions include the pair population, folds, excluded-training counts,
feature schema and integrity hashes. A reporting/inference-validation amendment
checks identical fitting definitions before reusing the original predictions;
it cannot fit missing candidates. `name_model_raw_v2.json` is a versioned portable
logistic research model, compatible with `ml.predict`. The saved legacy model
and resolver rules retain their separate roles. Scores are uncalibrated and
these sampled weak-label results do not establish legal-identity accuracy or
deployment precision. See [the current results](RESULTS.md).

## Third continuation: operational exchange evidence and lexical research

GORO's round-two listing conflict is now adjudicated. The July 17 signed NYSE
American certificate identifies the approved issuer, while named July 20 New
Listing/Suspend actions distinguish Goldgroup from Gold Resource. Actual
exchange executions corroborate the July 20 successor session. The volume row
alone has neither CIK nor CUSIP; identification requires the named exchange
records and filed registration. The legal reference retains July 17 at day end;
the security layer separately records July 20 trading, conversion rather than
corporate dissolution, and July 31 administrative removal. The contrary filing
remains preserved. API update dates and trade dates are not publication dates.
See [the primary adjudication](ROUND3_GORO_ADJUDICATION.md).

The historical-document input now contains 25 primary NASD notices plus the
1997 mailing inventory: 11,347 publication claims in all. A separate bounded
NYSE input adds 309 native action claims. Spaced/ambiguous symbols are
quarantined. Date filters are independently enforced: an unrelated null-date
record appeared even in the June 2009 API query. The 2020 query is deliberately
truncated; neither zero accepted rows nor a terminal page proves historical
coverage. These inputs add no inferred CIK, boundary vote or ML label.

One registered `lexical_v3` block adds 10 stateless comparisons to `raw_v2`:
raw/core character bigram/trigram multiset Dice, raw/core token multiset Dice
and smaller-bag containment, plus two qualified initialism comparisons. For
bags A and B with token/gram multiplicities c, Dice is
`2 * sum(min(c_A, c_B)) / (sum(c_A) + sum(c_B))`; containment divides the same
intersection by the smaller bag size. Empty bags return zero evidence. No
corpus vocabulary, IDF, company identifiers or absolute company-name features
are learned from evaluation names.

The same frozen 20,604 pairs and 15 issuer-disjoint splits compare this one
candidate against raw_v2. All 13 inspected diagnostic pairs are excluded from
every fit. The fixed model-specific research criterion is strictly higher F1
and fewer errors on the 20,591 primary pairs at threshold 0.5; there is no extra
candidate or threshold search. Both learners meet it, but boosting average
precision and its small diagnostic subset worsen. Accepted-error/coverage
tradeoffs remain explicit. Reusing an inspected benchmark across rounds is
adaptive research, not an independent generalization estimate.

[Christen (2006)](https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf)
describes q-gram name comparison, while
[Cohen, Ravikumar and Fienberg (2003)](https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf)
compare character/token methods. These motivate an adapted feature ablation;
their datasets and corpus-weighted algorithms are not replicated. The
experiment records primary links, local reading-copy outcomes and hashes.

`scripts/run_research_pipeline.py --phase all` performs the cached build,
evaluations, quality gates, graphs, interval probes, tests and offline wheel
smoke with dated logs. It stops after failures, preserves a successful core
checkpoint for report retries, fixes the data home to this checkout, and tracks
immutable source inputs separately from the mutable name-CIK cache. Follow it
with `scripts/summarize_round3.py` for the current comparison report/figures.
Installed-wheel checks include the GORO episode and lexical-model score parity.

## Fourth continuation: new-company evaluation and a fixed reject option

The old pair benchmark has been repeatedly inspected. A new protocol excludes
all 15,817 original endpoint CIKs and cached exact/sorted-core current/former
name aliases, plus known legal-successor components touching those issuers.
Connected components are deterministically assigned to development or locked
test before scoring. Primary adjudication reserves the first 256 ranked
components per split; the larger metadata-only probe uses disjoint components.
These exclusions do not establish a complete ultimate-parent graph or an
independent time/publisher holdout.

Restricting candidates to current exchange listings failed: only one
preferred-symbol candidate remained after exclusions. Before any scores, scope
was amended to historically observed NYSE/Nasdaq operating stock-company
candidates. Primary cases additionally require filed common-equity listing
proof, substantive name-history evidence and a documented parent/family screen.
The weak probe retains metadata-only filer-name associations. The two label
strengths are always evaluated separately. Sampling is purposeful; planned
unit quotas and source-driven shortfalls are recorded, without claiming the
real-world class prevalence.

Only the frozen portable logistic models raw_v2 and lexical_v3 are used for
new-company inference. Prior boosting OOF predictions are not an inference
model for new companies. At threshold 0.5, the sole candidate acceptance rule is
`g(a,b) = 1[p_raw >= .5 agrees with p_lex >= .5] *
1[min(abs(p_raw-.5), abs(p_lex-.5)) >= m]`.
The registered grid is `m in {0,.1,.2,.3,.4,.45}`. Every eligible policy must
cover at least 60% overall and 50% of each label on both development cohorts.
Before any scores, a feasibility amendment requires at least ten strict-primary
development units, including at least three positive and three negative units.
If source/family checks leave fewer, declare policy selection infeasible and
retain lexical_v3 without a margin search. This is a feasibility threshold, not
a statistical guarantee. Known parent-linked historical cases may form a
separate descriptive secondary stratum scored after the decision is fixed;
they cannot enter selection, floors or confirmation as strict novel families.
Among feasible candidates, choose minimum primary-development accepted error, then maximum coverage,
then the smaller margin. Adopt only if it strictly improves on full-decision
lexical_v3 accepted error; otherwise retain lexical_v3. There is no refit or
feature/model search in this round. Shared training and nested features make
the models correlated; agreement is not independent source corroboration.

Empirical coverage is accepted pairs divided by all pairs. Empirical accepted
error is wrong accepted pairs divided by accepted pairs. Rejected pairs remain
unresolved. Forced-decision F1 and errors are reported separately, together with
both label coverages and errors plus unresolved cases. Abstention cannot be
reported as improved classifier F1. Scores are uncalibrated.

The development decision and protocol/model/cohort hashes are frozen before
once-only final unsealing. Final confirmation requires strictly lower accepted
error on primary test and the same overall/per-label floors on both test
cohorts. Failure means unconfirmed, without changing the policy. Routine replay
uses hash-verified saved predictions and never opens keys, retunes or scores
the locked test again. Bootstrap intervals resample connected evaluation units
with all their aliases together (1,000 fixed-seed draws). Small selected samples
and boundary-degenerate zero-error intervals cannot establish deployment risk;
intervals are not estimated for cohorts with fewer than ten units.

[WDC Products, Peeters, Der and Bizer (EDBT 2024)](https://arxiv.org/abs/2301.09521)
supports treating unseen-entity generalization as a separate evaluation concern;
its product data and neural matchers are not replicated here.
[El-Yaniv and Wiener (JMLR 2010)](https://jmlr.org/papers/v11/el-yaniv10a.html)
provides the risk/coverage framework; our fixed gate does not inherit their
noise-free algorithm or guarantees. Distribution-shift concerns are discussed
by [Liang, Peng and Sun (TMLR 2024)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12470254/);
their deep-model results are not claimed for these logistic name models.

Run `python scripts/run_research_pipeline.py --research-round 4 --phase all`
only after the registered once-only final evaluation has completed. Then run
`python scripts/summarize_round4.py`. The earlier round-three commands remain
historical reproduction procedures. The fourth continuation also extends the
primary NASD/NYSE inputs and preserves two publisher-asserted chronology
conflicts as warnings instead of silently changing dates.

## Separate development-only adaptation after the first locked result

The first new-filer test exposed poor substantive-rename performance. Strict
development retained only seven units (six positive, one negative), so the
abstention-policy experiment was declared infeasible without a margin search.
The first results remain unchanged. An exploratory comparison then documented
different lexical and negative-sampling composition between old cross-source
same-filer pairs and new SEC current/former-name associations. This is neither
proof of error causation nor independent performance evidence.

One separate candidate uses the same 38 lexical_v3 features. StandardScaler is
fit only on 444 frozen weak-development rows in 200 connected units, followed
by L2 logistic regression with C=1, lbfgs, max_iter=2000 and random_state=0.
The decision threshold stays 0.5. No old final, primary or secondary row enters
this fit; no feature, hyperparameter or threshold grid is tried.

Another worker froze a new 433-pair / 200-unit weak-label cohort before scoring.
It excludes the whole 512-component primary reservation, every earlier weak
development/test component and known aliases, and the original benchmark
exclusion closure. Its labels and stock status remain metadata-based. The
candidate, code, numerical environment, input hashes and cohort envelope were
fixed before a once-only new assessment. A lost pre-fit encryption-key capture
was preserved and recovered with exact original plaintext-digest parity before
registration or fitting; no case was resampled or scored during that recovery.

The fixed criterion requires fewer fresh errors than BOTH frozen models and
positive recall no lower than old lexical_v3. It passes: 125 errors versus
148 raw and 160 lexical, F1 0.654 versus 0.431/0.350. The tradeoff is substantial:
false matches increase from 3 to 43 versus lexical, precision falls from 0.935
to 0.733, while missed matches decrease from 157 to 82. These are selected
weak-label research results, not independent legal-identity accuracy or safer
deployment decisions. Paired uncertainty resamples entire connected units.
No further candidate is searched after this result.

The distinct artifact is `name_model_lexical_v3_weakdev_v1.json`; strict portable
inference uses `ticker_afterlife.research_remediation.predict`. Routine replay
with `scripts/evaluate_ml_remediation_round4.py --phase replay` checks saved
artifacts and never fits, predicts real test rows or decrypts again. Production
issuer rules and earlier model artifacts remain separate.

## Fifth continuation: false matches and recall as separate requirements

The fourth continuation's gain motivated one new finite experiment, registered
before all new fits and scores. The unchanged 38 lexical features are trained on
1,761 weak pairs in 800 connected units: the original 444 development pairs plus
1,317 new pairs in 600 units. A separate 424-pair/200-unit validation cohort and
428-pair/200-unit locked cohort exclude all earlier evaluation components,
cached aliases and the entire primary reservation. Known separation does not
establish ultimate-parent, publisher or temporal independence.

Three fixed learners are tried: train-only-scaled L2 logistic regression,
150-tree depth-two gradient boosting, and 300 depth-eight extra trees. Each has
91 fixed thresholds from 0.05 through 0.95. Validation selection minimizes false
matches subject to recall at least max(0.65, adapted-baseline recall + 0.02) and
strictly fewer false matches than that baseline. Ties use higher recall, fixed
LR/GB/ET order, then higher threshold. Validation never becomes refit data.

**No operating point met the development constraints.** At recall at least
0.65, minimum validation false matches were 53/56/58 for LR/GB/ET, versus 39
for the frozen baseline (recall 0.56). The predeclared larger-data LR/0.5
fallback received one descriptive final assessment. It reduces fresh false
matches 40→27 and improves precision 0.714→0.780, but recall falls 0.500→0.480;
the absolute 0.59 recall floor also fails. Fewer total errors (140→131) and
higher F1 (0.588→0.594) do not override those failed requirements. There is no
adoption, further candidate selection or threshold revision after this test.

The method is empirical constrained selection. It is inspired by explicit
asymmetric error objectives in [Tong, Feng and Li (2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623/),
but does not implement their NP umbrella algorithm or inherit its population
type-I-error guarantees. Following the evaluation concern in
[Saito and Rehmsmeier (2015)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432),
confusion counts, precision–recall, ROC-AUC and AP are retained together.
Purposeful weak-pair prevalence prevents interpreting sample precision as
population precision; model scores remain uncalibrated.

Portable JSON implementations preserve sklearn scores to numerical tolerance,
including float32 tree branching. The selected fallback and all alternatives
stay archived under `data/experiments/round5_precision/`. Routine replay
(`python scripts/evaluate_ml_round5.py --phase replay`) verifies saved artifacts
and arithmetic without fitting, selection, prediction or decryption. The
[fifth continuation report](ROUND5_CONTINUATION_REVIEW.md) contains the frozen
cohorts, paired uncertainty, source additions and complete release checks.

Current reproduction uses `python scripts/run_research_pipeline.py
--research-round 5 --phase all`, then `python scripts/summarize_round5.py`.
Older round-three/four reports remain historical milestones.

## Known limits

- The main vendor reference history before 2017 is sampled quarterly from
  Massive. Public directories and specific primary events supplement it, but
  short-lived ticker uses can be missed and unpinned boundaries remain uncertain
  within their observation windows.
- Runs assume continuity between two snapshots of the same source.
- OTC-only names have no CIK in many sources; they appear with FIGI or not at all.
- SEC files list a few tickers under two CIKs at once (parent / subsidiary, trusts);
  those show up as conflict days.
- Issuer display names/security descriptions can reflect a later observation. A
  resolved CIK does not prove historical class-level metadata is correct.
- The database is reconstructed retrospectively. Observation/effective dates are
  not a complete record of when every fact became available to an investor.
- Undated inventories and sparse FTD evidence never resolve identities on their own.

## Verified partial SEC transfer and explicit start evidence — 15 November 2026

The 542 raw-string leads are not 542 new firms: canonicalization recognizes 530 existing symbols. The follow-up confirms 493 associations from current native profiles and seven more from reviewed native issuer filings plus current official directories. Forty-two leads remain quarantined. The new symbols include three common-share names and four other security classes. Native profile CIK/name and former-name metadata are separate from ticker/venue/security-class evidence.

`sec_verified_additions` stores 500 single-day current observations. `sec_primary_additions` stores nine attributed filing-date symbol points, compressed into seven runs. These are bounded partial sources, not complete daily market snapshots; they cannot replace or close the full `sec_daily` run store. Both belong to the SEC publisher family, whose voting contribution is the maximum per issuer/family, rather than the sum of duplicated routes. The new note-type classification explicitly keeps debt outside the common-stock scope.

The source profiles' first/last covered filing dates are unioned conservatively with existing filing coverage. They never become ticker-start dates. Native former-name timestamps are normalized to the existing date-only table schema for deduplication; raw timestamps remain archived. Current profile tickers can be stale: disagreements resolved through primary filings/directories remain documented, rather than rewriting the source JSON.

`ticker_start_constraints.csv` provides narrow issuer/ticker-scoped date evidence. `primary_first_trading_day` corrects a bounded IPO proxy using an explicit issuer statement: FB/CIK1326801 starts on 18 May 2012, not its 17 May pricing/registration day. `primary_filing_observation_start` and `current_observation_only` delimit the known coverage for new symbols; they do not certify the first executed trade. An actual earlier dated claim may extend that coverage, but an undated OpenFIGI placement cannot bypass the coverage floor. Returned API metadata now includes the start basis, source URL and reference date when available.

The integration builds in an isolated candidate. A full baseline archive, source-transfer hashes, unchanged complete SEC source, prior model/experiment guards, release invariants and explicit new-symbol start checks precede promotion. Raw source evidence and unresolved cases are preserved.

## Fresh external-exchange ML experiment

The earlier contextual test consumed the remaining eligible NYSE/Nasdaq target pool, so it cannot become a new unseen-company test. The new registered study uses native XASE/NYSE American CS/ADRC-labelled queries, a prospectively declared scope change. All prior query/candidate CIKs, known components and consumed aliases are excluded as targets. Retrospective current/former SEC names supply candidates; Massive is wholly withheld as a feature/history publisher and supplies actual query fields plus withheld native-CIK reference labels.

Retrieval unions exact ticker owners, exact normalized full/core-name owners and distinct-issuer full-string matches at two fixed caps. Four fixed K/C logistic options use train-only query-weighted scaling, an explicit NULL hypothesis and development-only selection. A stronger normalized full-name rule is compared on the same candidates. Whole queries are purged before training if their candidates touch reserved development/test target families. NULL is an abstention and never a correct issuer assignment. A once-only final test is immutable; ordinary reruns verify saved arithmetic.

The 65-query/40-group final yields ML61 versus rule59 source agreements, with two wrong ML assignments and two abstentions versus six wrong rule assignments. The interval for the gain includes zero. All rows remain REVIEW; no registered development acceptance threshold succeeded, and audit prioritization regresses. These outcomes are source-association evidence, not independent legal/security accuracy, investor-time availability, trading profitability or a production replacement. The full [protocol/report](../data/experiments/contextual_issuer_pilot_v2/report.md) records the source clocks, native scope limits, failed audit objective and original studies.
<!-- current-primary-round2 -->

## 15 November 2026 — event clocks and error-review learning

Retrospective StockAnalysis actions are unconfirmed; 58 exact pending EOD keys are separately quarantined. Only attributed primary actions constrain exact dates. Two exact ticker/CIK transition floors override unsupported early back-projection. Two OCR fiscal/SIC headings are excluded from both fiche ownership and sightings, with raw evidence retained. SEC routes share one publisher-family maximum vote.

A separate six-case market-metadata check found that widened issuer-coverage dates were being used to choose a venue. The bounded correction uses original observation dates, retains every conflicting observation, and changes only venue fields and derived stock-scope labels. HOFF and NVIV return to the latest source-reported NASDAQ label; AAII, MCEL and UCBH retain the later OTC observations, and DMPI retains NASDAQ. Reg SHO records have compiled, name-linked CIKs; the market observations do not establish native legal identifiers, executed listing transitions or a full as-of venue history. The rule covers these six reviewed pairs, with fingerprints that require new review if the underlying evidence changes. [Decisions and observation dates](../data/validation/latest_venue_round2_20261115/venue_decisions.csv) · [Metadata-only receipt](../data/validation/latest_venue_round2_20261115/followup_restatement.json).

The new review-priority experiment uses a fixed SEC-only company linker and predicts disagreement with the native query publisher CIK. Its untouched final contains **345 historical records / 239 issuer families**. At the same 20-record review cost, the DEV-selected `TREE_D3_L10` finds **10 source disagreements**, versus **8** for the DEV-selected `ambiguity` rule; random selection would find 1.80 on average. This surfaces 32.3% of the 31 source disagreements within 20 checks, against 25.8% for the selected rule. The paired family-bootstrap difference is +2 records, with a descriptive 95% range of [-1.0, 9.0]. 

Average precision on assigned records is 0.373 for ML and 0.328 for the selected rule. The other registered rules find 9/20(low-confidence) and 8/20(composite). Low-confidence has higher overall AP(0.429) than ML, so the result does not establish broader ranking superiority. The review-yield interval includes zero. This measures retrospective source agreement, not primary-adjudicated legal errors, financial returns or future-market performance. Rows have unknown native security type and venue; the actual cohort covers 2003–2016. 

The selected small decision tree uses the gap between the two best company matches and two measures of name similarity. Its leaf scores are review priorities, not calibrated probabilities of legal error. The fixed linker still has 18 missing-reference candidate cases and 13 other wrong assignments; the reviewer prioritizes checks rather than repairing these links. No automatic acceptance or operational identity-model promotion follows.
