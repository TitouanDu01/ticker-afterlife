# Ticker Afterlife

**Which company was behind a US ticker on a given date?** A ticker is not a
company identifier: `S` was Sears Roebuck, then Sprint, then SentinelOne. Joining
prices, news or fundamentals on ticker alone silently mixes companies.

Ticker Afterlife is a self-updating database of US ticker identities
(ticker x issuer x dates, with uncertainty windows and source agreement) plus a
small Python package to resolve tickers as of a date and audit datasets.

The latest primary-source corrections, fresh ML review-priority experiment and
validation results are in [the current report](docs/RESULTS.md). Historical
coverage is partial; latest display names, security types and venues are not a
complete historical security or listing timeline.

**For machine learning:** every stock has a permanent ID (TAID) kept across ticker
changes, and dead stocks are kept. Pick NYSE/NASDAQ and a window in the interactive site
(`site/index.html`, published on GitHub Pages) or read [docs/ML_DATA.md](docs/ML_DATA.md).
The daily release carries `stocks`, `stock_periods` and `ticker_timeline` (parquet + csv.gz).

```python
import ticker_afterlife as ta

ta.resolve("S", "2004-06-01")   # {'status': 'ok', 'issuer_name': 'SEARS ROEBUCK CO', 'cik': '319256', ...}
ta.history("S")                 # reconstructed issuer periods, including uncertainty
ta.issuer(1326801)              # Meta's tickers: FB -> META
audited = ta.audit(prices, ticker_col="ticker", date_col="date")
ta.audit_report(audited)        # tickers whose rows mix companies, or fall in a fuzzy boundary
```

## Scope

Stocks (common stock and ADRs) listed on the **NYSE** or the **NASDAQ**, including
delisted and renamed companies. Current counts are generated in
[docs/STATUS.md](docs/STATUS.md) and [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md).
Period counts, distinct symbols, issuer counts and securities are different measures.

Funds, warrants, units, preferred shares, OTC symbols and other venues are kept in the
full table with a `scope` label, because a ticker reused by one of them still mixes
companies for anyone who joins data on tickers. Unknown exchange/security types
remain separately labelled and are not counted as in-scope stocks.

## What is in the database

`data/release/` contains the local exports. The included workflow can attach them
to a `data-latest` GitHub release after repository setup:

| File | One row per | Key columns |
|---|---|---|
| `nyse_nasdaq_stocks.parquet` / `.csv.gz` | in-scope ticker x issuer period | same columns as `identity` |
| `identity.parquet` / `.csv.gz` | ticker x issuer period, every security | `valid_from`, `valid_to`, `cik`, `issuer_name`, `scope`, `security_class`, `exchange_group`, `end_reason`, `confidence`, `identity_quality_flags`, `sources` |
| `tickers.parquet` | ticker | `n_issuers`, `n_companies`, `reused`, `cik_changed`, `collision_risk_score` |
| `events.parquet` | dated event | symbol / name changes, delistings, Form 25 / 15 |
| `sec_issuers.parquet`, `sec_name_history.parquet` | CIK | SEC profile, former names with dates |
| `changes.csv` | detected change | what each daily run found |
| `sec_fiche_symbols.parquet` | symbol stated in a 1974-1992 filing on microfiche | `company`, `date`, `date_basis`, `ticker`, `exchange`, `cik`, `sentence` |
| `symbol_list_sightings.parquet` | ticker printed on a public symbol list, 1990-1996 | `item`, `company`, `date`, `date_basis`, `ticker`, `exchange` |
| `nyse_listing_dates.parquet` | NYSE common stock listed in November 2000 | `ticker`, `company`, `listing_date`, `issue_type` |
| `universe.parquet` / `.csv.gz` | observed or evidenced ticker | weaker evidence without a resolved issuer |
| `quality_report.json` | release audit | invariant failures, warnings, coverage |
| `ftd_evidence.parquet` | sparse ticker/name/CUSIP envelope within one accepted SEC archive | settlement-observation dates, source URL, retrieval date, observation count; no inferred CIK or trading lifetime |
| `security_events.parquet`, `security_episodes.parquet` | reviewed security event / bounded venue episode | separate issuer/security labels, CUSIPs, effective dates, publication dates, primary-document sources |
| `source_diagnostics.csv`, `.json` | named source / known publisher bucket | overlapping and exclusive support, unresolved dated-CUSIP leads, raw input hashes |
| `name_model_oof.parquet`, `name_model_risk_coverage.csv` | held-out name pair / fixed rejection-margin diagnostic | both-endpoint issuer exclusion, accepted error and class-specific coverage |
| `historical_document_evidence.parquet` | historical publication claim | 1997 inventory and 1984–1996 NASD notices; separate publication/action dates, no inferred CIK |
| `symbol_gap_exclusions.parquet` | verified ticker/issuer non-use interval applied to identity reconstruction | exact scope, dates and primary-source URLs |
| `name_model_raw_v2.json` | versioned logistic research model | raw-information features; same-pair evaluation in `data/experiments/round2_ml` |
| `name_model_lexical_v3.json` | lexical logistic research model | character/token multiset and initialism features; separate strict research predictor |
| `name_model_lexical_v3_weakdev_v1.json` | historical-name research adaptation | same 38 features, fit only on 444 development pairs; separate fresh 433-pair assessment and strict predictor |
| `nyse_action_evidence.parquet` | attributed primary exchange-action claim | native action/status/UUID, effective date and separate update clock; no inferred CIK |

How it is built, the score formulas and the known limits: [docs/METHOD.md](docs/METHOD.md).
Current versus historical reference data, source clocks and reconstructed boundaries:
[the historical coverage explanation](docs/HISTORICAL_COVERAGE_EXPLAINED.md).
The verified 542-lead follow-up and seven actual new symbols:
[the integration report](docs/VERIFIED_SEC_INTEGRATION_20261115.md).
The latest separate ML study uses fresh NYSE American/AMEX targets:
[frozen XASE experiment](data/experiments/contextual_issuer_pilot_v2/report.md).
Current size and last run: [docs/STATUS.md](docs/STATUS.md).
Deep audit, changes and remaining limitations: [docs/AUDIT.md](docs/AUDIT.md).
Latest continuation and unseen-company evaluation: [docs/ROUND5_CONTINUATION_REVIEW.md](docs/ROUND5_CONTINUATION_REVIEW.md).

The fifth experiment expands training to 1,761 pairs and compares three fixed
learners using separate validation. None meets the joint development target.
Its predeclared fallback reduces false matches **40→27** on 428 fresh pairs,
but recall slips **0.50→0.48**; it is archived without adoption. Earlier model
gains and failures remain visible in the [round-four report](docs/ROUND4_CONTINUATION_REVIEW.md).
Previous lexical comparison: [docs/ROUND3_CONTINUATION_REVIEW.md](docs/ROUND3_CONTINUATION_REVIEW.md).
GORO's resolved legal/trading clocks and primary evidence: [docs/ROUND3_GORO_ADJUDICATION.md](docs/ROUND3_GORO_ADJUDICATION.md).
Source access and collection commands: [docs/SOURCE_REVIEW.md](docs/SOURCE_REVIEW.md).
Research questions, dead ends and corrections: [docs/RESEARCH_JOURNAL.md](docs/RESEARCH_JOURNAL.md).
Narrative outline: [docs/PROJECT_STORY_NOTES.md](docs/PROJECT_STORY_NOTES.md).
Open experiments and ideas: [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md), [docs/IDEAS.md](docs/IDEAS.md).
Shared assistant instructions: [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md).

## Repository layout

| Path | Role |
|---|---|
| `src/ticker_afterlife/` | the package: `build.py` (identity reconstruction), `scope.py` (NYSE/NASDAQ stock scope), `api.py` (resolve, history, audit), `quality.py`, `sources/` (one module per publisher) |
| `scripts/update_daily.py` | the daily job: fetch today's files, rebuild, check |
| `scripts/backfill_*.py` | one-off historical collections, one script per source |
| `scripts/compile_*.py` | turn collected evidence into dated issuer claims |
| `scripts/build_release.py`, `build_universe.py`, `check_quality.py`, `evaluate.py` | rebuild, export, audit, score against the gold cases |
| `scripts/run_research_pipeline.py`, `summarize_round5.py` | rerun cached build/research/tests with dated logs, then regenerate the current comparison report and figures |
| `data/runs`, `data/events`, `data/state` | compact stored observations (the state the daily job restores) |
| `data/release` | the published tables |
| `docs/METHOD.md` | how every rule works and its limits |
| `docs/STATUS.md` | current size and last run log |
| `tests/` | regression tests for ingestion, temporal semantics, identity, security, evaluation and packaging |

## History before 1993

EDGAR starts in 1993, and the dated ticker files start in 2003. Older history comes from
free sources:
- the Ritter IPO list (offer dates from 1975);
- the NASDAQ Fact Books (year-end symbol lists 1982-1994);
- SEC filings on microfiche (1974-1992);
- the NASD Notices to Members of 1983-1996 (200 notices: dated NMS entries, deletions and
  symbol changes);
- the NYSE Fact Books of 1979-1994 (dated new listings and removals);
- the Nasdaq Trader Daily Lists of 1998-2004 (dated listings, deletions and symbol changes,
  Nasdaq and Amex);
- nasdaq.com's whole-exchange symbol lists of 2000-2004 (NASDAQ, NYSE, AMEX, OTC BB);
- Forbes 500s issues of 1980-1989 and S&P's Stockpak list of 1980 (confirm known companies only);
- 57 dated symbol lists of 1987-2003: software data files, BBS and Usenet lists, and nine
  Wayback captures of the NYSE's own directory from 1999 to 2003;
- the NYSE directory of November 2000, which prints original listing dates.

These sources move a period's start back when the ticker and the company name match under
a strict test. The flags are `start_from_ipo_date`, `start_from_directory_sighting`,
`start_from_sec_fiche`, `start_from_nasd_notice`, `start_from_symbol_list` and
`start_from_nyse_listing_date`. They also add companies that died or changed symbol before
the other sources start (`fiche_report_dates`, `symbol_list_dates`, `nasd_notice_dates`).
These periods are dated by snapshots, not by trading days.

On 16 November 2026 there were 30,985 NYSE/NASDAQ stock periods (25,451 tickers), against
26,315 before the audit of 15 November. 20,365 of them start before 2003 (15,646 before the
audit) and 7,735 before 1993 (7,627 before the audit, many of them false starts that loose
name matching had moved back by decades). Stocks tracked on 30 June: 488 in 1980, 2,108 in
1985, 4,200 in 1990, 7,091 in 1995, 7,756 in 1998. See
`docs/METHOD.md` for the rules and limits, and `docs/AUDIT_2026-11-15.md` for the audit.

Fifty-nine NASD notices published in 1984–1996 and a 1997 mailing-list inventory add
14,493 separately attributed publication claims. Another 367 bounded NYSE
action claims cover sampled 2020/2026 dates. These are discovery evidence:
NMS status is distinct from exchange listing, and publication day is distinct
from the underlying inventory's observation date. Their inclusion adds no CIK,
issuer vote or ML truth label.

The current research rerun uses verified caches and retains each command's log:

```powershell
python scripts/run_verified_update_checks_20261115.py
```

This regenerates current checks/reports and replays saved ML results without refitting
earlier consumed experiments. The original round-five pipeline and its logs remain
available as historical research artifacts; its legacy evaluation step can refit
models and should not be used to overwrite a later verified release.

The lexical model compares names with uncalibrated scores. GORO's corrected
legal date (17 July 2026, at day end) and first NYSE American session (20 July)
come from primary documents and exchange records, not a name score.

The new-company evaluation excludes the original training CIKs and known aliases,
separates filing-adjudicated cases from a larger weak-label probe, and freezes a
development decision before a once-only final test. Routine reruns use verified
saved predictions. Results include errors, unresolved cases and both class
coverages; the small selected primary cohort does not establish population accuracy.
Known parent-linked historical cases are kept as a separate descriptive stratum
and never select the policy. An undersized strict primary development sample
means the policy experiment is infeasible, rather than a reason to relax its guard.

A separate fixed refit improves a fresh 433-pair weak-label test: 125 errors,
versus 148 for raw_v2 and 160 for lexical_v3. F1 rises from 0.350 to 0.654,
but false matches increase from 3 to 43 versus lexical_v3. The adapted model is
a distinct research artifact, not a replacement for documentary issuer evidence.
The first failed test and the [name-overlap diagnostic](docs/ROUND4_TRAINING_DOMAIN_SHIFT.md)
remain visible alongside the new result.

## Sources and access

SEC EDGAR (ticker files, bulk submissions, daily Form 25 / 15 index), Nasdaq
Trader symbol directory and symbol-change list, FINRA OTC Daily List, the
Internet Archive (old SEC / Nasdaq files), US Markets TimeMachine (daily copies
since 2026-05-15), Tiingo price coverage, Ritter IPOs, archived directories and
Kibot and CSI public equity inventories, plus narrowly parsed OCC underlying-stock
symbol changes. Optional Massive, Alpha Vantage and Alpaca
connectors require keys. Massive's current free plan includes two years of
reference history; reproducing the cached 2003+ history requires an eligible plan.
SEC fails-to-deliver files add sparse ticker/name/CUSIP evidence from 2004 when
downloaded. Coverage, IPO, index membership and listing dates have distinct meanings.

## Daily updates (GitHub Actions)

`.github/workflows/daily-update.yml` runs every day at 12:30 UTC:
restore the data state from the `data-latest` release -> run the tests ->
`scripts/update_daily.py` (new snapshots, missed days recovered from
TimeMachine, new events, rebuild) -> upload the new release assets -> commit
`docs/STATUS.md`. On the 1st of each month a frozen `data-YYYY-MM` release is kept.

One-time setup (repository: github.com/TitouanDu01/ticker-afterlife, public):

1. Repository -> Settings -> Secrets and variables -> Actions -> add
   - `STATE_PASSPHRASE` = the key that encrypts the workflow's full state (required;
     the full state holds CUSIPs and vendor-derived rows, so it is only stored encrypted)
   - `SEC_USER_AGENT` = `Your Name your@email` (SEC requires a contact; required)
   - `MASSIVE_API_KEY` = your free Massive key (optional; without it the
     Massive step is skipped).
2. Settings -> Pages -> Source: **GitHub Actions** (publishes the interactive site).
3. Actions tab -> `daily-update` -> **Run workflow** once. The first run starts from the
   encrypted copy in `bootstrap/`; later runs from `state.tar.gz.enc` in the release.

The job needs no paid API. A local run on 2026-11-13 detected 22 changes, but
its saved log retains a failed SEC forms request and must not be described as
unqualified source-refresh success. A bounded 14 November check reached the
quarter index and the November 13 filing index; the current collector distinguishes
an absent holiday index through directory metadata. The GitHub Actions run itself
has not been tested yet (the repository is not created).

## Running locally

```bash
pip install -e ".[dev,research]"
python -m pytest -q
python scripts/update_daily.py          # needs config.local.json with sec_user_agent
python scripts/build_universe.py
python scripts/check_quality.py
```

## Continued source and model review (14 November 2026)

The review acquired 19 accepted official SEC FTD archives covering selected
2004–2006 periods, six corporate-action stress windows and two 2026 samples.
Their 2,245,343 daily settlement observations produce attributed compact evidence;
they do not establish continuous trading, current symbols or listing boundaries.
One additional quarter archive remains quarantined because its actual rows extend
outside its labelled quarter. Raw bytes, failed validations and hashes are retained.

`audit()` and `resolve()` now both abstain on undated last-ticker periods. The
review corrected 6,010 falsely accepted period-start checks in the bulk interface.
The model experiment now retains held-out scores, plots rejection/error trade-offs
and reports positive/negative coverage separately; difficult same-ticker cases
remain a small, weakly labelled sample.

Use the separate security layer when the security itself matters:

```python
ta.assess_security("HTZ", "2021-04-01", cik=1657853)  # documented issuer-scoped symbol gap
ta.security_history("GOOG")                         # reviewed share-class transitions
ta.audit_security(prices)                           # catches documented mixed security lines
```

Hertz's old/new shares and Google's Class A/Class C examples are explicitly
bounded curated facts, not a complete security master or an independent benchmark.
See [docs/SECURITY_LIFECYCLE.md](docs/SECURITY_LIFECYCLE.md).

Reproduce the main checks and figures with:

```bash
python -m pytest -q
python scripts/build_release.py
python scripts/build_universe.py
python scripts/check_quality.py
python scripts/source_diagnostics.py
python scripts/evaluate.py
python scripts/plot_security_history.py
python scripts/log_research.py verify
python scripts/check_wheel_portability.py
```

The plotting commands require the `research` extra and the documented cached
inputs. Method definitions, academic references and their implementation
limits are in [docs/METHOD.md](docs/METHOD.md).

Installed wheels use `~/.ticker_afterlife` by default. Set
`TICKER_AFTERLIFE_HOME` to the directory containing `data/` when using a separate
data workspace. The code wheel does not bundle the full database. A real offline
wheel build and isolated installation test verifies resolution outside this checkout.

Rebuilding the history from scratch (slow, rate-limited):

```bash
python scripts/backfill_massive.py --start-year 2004   # historical entitlement required
python scripts/backfill_archives.py --part wayback
python scripts/backfill_archives.py --part timemachine
python scripts/backfill_events.py --part sec           # needs a local SEC submissions.zip
python scripts/backfill_events.py --part finra
python scripts/backfill_events.py --part nasdaq
python scripts/compile_massive.py
python scripts/build_release.py
python scripts/build_universe.py
python scripts/check_quality.py
```

`universe` is the broad discovery list. Its evidence-only symbols are not
resolved identities, and a vendor's delisted flag is not an independently
confirmed exchange delisting. Passing quality checks establishes internal
consistency; it does not establish exhaustive US market coverage or a
lookahead-free trading universe.

## Continuing the research, including with Claude

Read the journal and current question register before choosing the next source.
Append substantive attempts, outcomes, failed paths and corrections to
`docs/research_log.jsonl` using `scripts/log_research.py`; its generated readable
view is `docs/RESEARCH_JOURNAL.md`. Earlier reconstructed notes are marked
retrospective. Existing records are preserved, including conclusions later
corrected by primary evidence. The hash chain detects edits, not source truth.

`CLAUDE.md` instructs Claude to use the same log when it has repository access.
A separate chat must receive the files; it does not automatically see this folder.

## Data terms

Actual external reference downloads, formats, source clocks and access limits are documented in [the collection report](docs/EXTERNAL_DATA_COLLECTION.md). These staged comparators are excluded from release ingestion and completed ML experiments; their upstream terms are recorded separately.

Code: MIT (`LICENSE`). Each data source keeps its publisher's terms: see
`DATA_TERMS.md` for the source-by-source table. Release files are published without
CUSIPs (`scripts/export_public.py`). The repository stores derived identity facts and
stays private until every source marked "check" there has been cleared or removed.
