# Additional historical and delisted ticker sources

Updated during the continued research on 14 November 2026. A first blocked
attempt is retained in the journal even when a later retrieval route succeeds.
No verified free exhaustive US equity identity timeline
for the 1960s–1990s was found. The useful improvement is to combine independently
attributed facts while preserving the meaning and precision of each date.

| Source | Access and fields | Status in this project | Principal limitation |
|---|---|---|---|
| [Kibot combined roster](https://www.kibot.com/files/2/all.txt) and [vendor-delisted roster](https://www.kibot.com/files/2/alldelisted.txt) | Public files: symbol, description, instrument type, size, archive start | Collected: 40,368 attributed equity/ETF records across both files; 26,210 canonical symbols; 13,784 vendor-delisted equity records | Combined list already includes retired symbols. The two files overlap and must not be counted as independent companies. StartDate is archive coverage; vendor status needs corroboration. |
| [SEC Fails-to-Deliver](https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data) | Official ZIPs: settlement date, ticker, CUSIP, truncated description and outstanding fails balance | Official access succeeded on 14 November: 20 raw ZIPs hashed, 19 accepted; 2,245,343 daily observations and 198,478 compact evidence records. Original mirror fixtures remain separate | One quarterly archive is quarantined for actual out-of-quarter rows. Symbols can persist after changes/cancellation; settlement dates are not trading dates or publication dates. |
| [Alpha Vantage LISTING_STATUS](https://www.alphavantage.co/documentation/#listing-status) | Free personal key; active/delisted CSV; historical snapshot date from 2010 | Tested optional connector implemented; no live rows collected | Provider IPO/delist claims, no permanent issuer ID; demo key is not usable for bulk collection. |
| [CSI factsheets](https://apps.csidata.com/FactsheetListing.aspx) | Three public legacy NYSE/NASDAQ+OTC/AMEX CSV buckets: CSI ID, symbol, name, exchange, active flag, vendor series dates | Collected 58,677 raw records; accepted 56,524 inventory records/49,932 canonical symbols; quarantined 2,153 rows | Vendor-local IDs are not CIKs. Inactive flags are unconfirmed; series starts can predate current symbols by decades. |
| [Quotelinks report and CSV](https://www.quotelinks.com/delisted-stocks-report.html) | 478 recent large-company delisting claims with source links | Collected as a held-out reference; three ticker cases separately adjudicated from primary Nasdaq notices | SPLK last-trade claim differs from Nasdaq by one day; raw reference retained with separate correction overlay. No training/identity ingestion. |
| [OCC information memos](https://infomemo.theocc.com/infomemos?number=52179) | Operational notices can explicitly identify underlying equity symbols, dates and CUSIPs | Two narrowly parsed underlying-stock transitions collected; publisher document facts, not guessed CIKs | Option symbols and equity symbols/dates differ; revised notices and ambiguous cases require review. |
| [Nasdaq equity corporate-action alerts](https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2024-132) | Separate last trading, merger closing and suspension dates, with CUSIP | Three primary holdout adjudications; broader collection remains a proposed experiment | Historical index completeness and correction handling not established. |
| [NARA SEC electronic holdings](https://www.archives.gov/research/electronic-records/sec.html) | CIN documents CIK/name/file-number administrative fields; IIS covers a 1964-1970 institutional study | CIN schema and IIS ticker/name/CUSIP fields documented; no modern readable CIN/IIS file acquired | Holding descriptions and old field dates are not a complete historical universe; IIS disposal records complicate survival/access. |

Kibot was retrieved through text extraction because direct Python requests failed
DNS resolution. Whitespace was normalized; these are not byte-identical source
downloads. `supplemental_manifest.json` records URLs, retrieval date, row counts,
transport and SHA-256 of the saved extracted text. Raw extracted text remains in
the local cache. Derivative asset classes were removed explicitly.

## Collection and validation

```powershell
python scripts/backfill_supplemental.py
python scripts/backfill_supplemental.py --local-dir data/raw/supplemental
python scripts/backfill_ftd.py --start-year 2004 --end-year 2006
python scripts/backfill_ftd.py --zip C:/path/to/cnsfails202610a.zip
python scripts/backfill_ftd.py --offline
python scripts/backfill_alphavantage.py --state both
python scripts/backfill_alphavantage.py --state both --date 2014-07-10
python scripts/backfill_csi.py --local-dir data/raw/continuation/csi
python scripts/backfill_csi.py
python scripts/evaluate_delistings.py
python scripts/build_release.py
python scripts/build_universe.py
python scripts/check_quality.py
```

FTD online access requires `SEC_USER_AGENT`; Alpha Vantage requires
`ALPHAVANTAGE_API_KEY` or `alphavantage_api_key` in ignored `config.local.json`.
Current FINRA API documentation requires an API credential; its Public label is
a credential tier, not a promise of anonymous access. No credential was created
or supplied here. Historical public text archives remain a distinct access path.
Kibot refreshes on Mondays in the existing daily pipeline, with minimum-size and
universe-retention checks. Optional-source failures do not manufacture closures.

The SEC's [FTD documentation](https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data)
describes a pre-16-September-2008 reporting threshold of 10,000 failed shares;
later files contain nonzero balances. Daily observations are cached separately
from compact `sparse_observation_span` evidence; interior-day continuity is not
assumed. SEC FTD does not supply CIKs, and CUSIPs are not company-level IDs.

## Important access correction

[Massive's current All Tickers documentation](https://massive.com/docs/rest/stocks/tickers/all-tickers)
lists two years of reference history for Stocks Basic and all reference history
for eligible paid plans, with records back to 10 September 2003. A cached
2003–2026 backfill must not be advertised as freely reproducible with a new Basic
key. History entitlement differs by endpoint; do not infer it from price-data
plan descriptions. Existing caches were retained, with no new vendor purchase.

## Sources deliberately not merged

- [YLiu95/delisted-equity-data](https://github.com/YLiu95/delisted-equity-data)
  substantially overlaps royelee, already used for external evaluation. Merging
  that material would contaminate the comparison.
- [BlackFalconData's list repository](https://github.com/BlackFalconData-org/delisted-stocks-list)
  advertises a separate service rather than providing a verified free bulk file.
- The [Berkeley Options Database guide](https://web.mit.edu/junpan/Public/bod-guide.pdf)
  contains historical **option roots and option listing dates**, not an equity
  ticker master. Those fields must not become stock identities.
- FRASER price-table OCR is archival company-name evidence. Repeated text is not
  sufficient proof of a company name, listing, ticker, or permanent identifier.

Public download access is separate from redistribution permission. Source-specific
terms continue to apply; the existing project publication policy remains relevant.

## Official FTD continuation: 14 November 2026

The acquisition used the publisher's actual index links, with the existing SEC
contact configuration. It retained 48,160,169 ZIP bytes across 20 files and
verified every raw SHA-256 before combining them. Nineteen accepted archives
supply 2,245,343 daily observations, compacted into 198,478 ticker/name/CUSIP
archive envelopes covering 42,085 symbols and 44,751 CUSIPs. These are observations
and security identifiers, not counts of companies or independent confirmations.
The archives belong to one publisher family.

Coverage is deliberately bounded: 2004Q2–2006Q4, selected April 2014,
October/November 2020, June/July/November 2021, and September/October 2026 files.
This is not a continuous 2004–2026 history. Explicit clearing-system test
securities stay visible in raw observations and are excluded from compact evidence.
No issuer CIK, listing lifetime or trading date is inferred.

An independent raw-line check corrected our parser: second-half files can include
the 15th. The validation envelope now permits that boundary while preserving the
exact recorded dates and rejecting earlier days/wrong months. The separate
2004Q1 archive genuinely contains 2,826 April 1 observations; its raw bytes and
out-of-period diagnostics remain quarantined. Prior failed validation attempts
are retained in the per-archive history.

The Hertz/Google stress comparison shows why date meanings matter. HTZ with the
old CUSIP appears on 2 November 2020 after its documented OTC symbol change;
HTZGQ with the old CUSIP appears on 1 July 2021 after the June 30 cancellation.
These are settlement obligations, not proof of continued trading or incorrect
corporate-action dates. CUSIP and symbol observations are therefore never used
to pin the issuer/security timeline automatically.

The old discovery export contained 83,418 symbols and was stale. Rebuilding it
from the existing inputs first produced 87,366. Compared with that refreshed
baseline, the FTD acquisition adds 7,339 previously unevidenced symbols. The
older-export comparison of 7,546 and the historical-evidence-only comparison of
9,193 answer different questions; they must not be substituted for the net
acquisition contribution. Baseline hashes are retained in the audit cache.

Reproduce the staged collection with `scripts/collect_ftd_evidence.py`; use its
`--offline` mode for cached bytes. Verify/combine the two documented staging
folders with `scripts/summarize_ftd_collection.py`. The explicit
`--publish-ftd-evidence` option merges verified compact evidence idempotently,
then `build_release.py` includes it in historical evidence. Missing, tampered or
out-of-period inputs cannot silently overwrite a previously accepted release.

The new `source_diagnostics.py` report distinguishes named sources and known
publisher buckets, overlapping support, exclusive attributed periods, unresolved
dated-CUSIP leads and quarantined dates. Its review ranking uses observed counts;
it does not estimate a new source's expected benefit or prove source independence.

## Published historical ticker claims: 14 November 2026, round 2

This bounded acquisition adds two historical document families as evidence only.
The [7 April 1997 CANSLIM inventory posting](https://user.xmission.com/~mcjathan/cgi/lwgate.cgi/CANSLIM/archives/v01.n130/Date/article-22.html)
contains 9,600 accepted simple symbol/name claims. It is a contemporaneous public
mailing-list posting of a forwarded inventory whose underlying freshness and
authority are unverified. Its publication day is not a verified date of ticker
use. Exchange and CIK remain unknown; raw descriptions include common stocks,
ADRs, funds and warrants. The source does not establish 9,600 companies.

Six FINRA-hosted primary NASD notices contribute 395 additional published claims:
[84-29](https://www.finra.org/rules-guidance/notices/84-29) (46),
[84-49](https://www.finra.org/rules-guidance/notices/84-49) (32),
[84-59](https://www.finra.org/rules-guidance/notices/84-59) (50),
[84-67](https://www.finra.org/rules-guidance/notices/84-67) (56),
[89-81](https://www.finra.org/rules-guidance/notices/89-81) (77), and
[93-91](https://www.finra.org/rules-guidance/notices/93-91) (134).
These are one NASD publisher family, not six independent confirmations. The rows
distinguish 167 scheduled NMS additions, 124 retrospectively reported NMS entries,
56 NMS-status deletions, 34 new/old symbol or name roles, and 14 pending additions.
**NMS designation and deletion are not exchange listing and delisting.** The
notice's publisher-asserted publication day is kept separately from its printed
action date. A schedule alone does not establish that an action occurred.

Explicit new/old pairs include BKUNA/UNSVA, MLOG/ODSI, NVCR/INSP, NATC/INDR,
ENST/KNDR and ASIAS/AEZNS in notice 89-81. Original orientation and source
locators remain available for adjudication. Same-symbol name changes do not
establish ticker reuse. No issuer CIK, company death, security continuity or
automatic identity boundary was inferred from these tables.

The final proposal contains 9,995 claims for 9,844 symbols across seven distinct
publication days, from 29 May 1984 to 7 April 1997, and 9,988 distinct
symbol/publication-day pairs. Separate printed action dates are retained for
381 NASD role/observation claims; the other 14 NASD claims are pending. All 9,600
inventory dates describe publication, with the underlying inventory date unknown.
This is not continuous coverage over 1984–1997. Against the frozen 94,705-symbol
discovery universe (its SHA is in the manifest), 298 symbols are newly evidenced:
236 from the inventory and 62 from NASD. The larger 844-symbol increase relative
to the historical-evidence table alone answers a different question.

Inspection corrected an initially permissive whitespace parser. The inventory
uses an eight-character symbol field: `BRK  A` and `ZLC X` cannot become bare
BRK or ZLC company claims by moving the suffix into the company name. All 167
spaced class/warrant fields are retained in the parser quarantine for review;
three notice routing tables are also excluded as non-data tables. Descriptions
and raw bytes are preserved. No option roots were ingested as stock symbols.

The cache retains 1,809,786 raw bytes across seven claim documents and five
discovery/index pages, individual acquisition records, SHA-256 hashes and the
bounded collection manifest. FINRA initially returned HTTP 429 and a later
batch also hit 429; requests to that host stopped each time. Failed/partial runs
are retained as `collection_run_*.json`, followed by a smaller successful pass
after cooldown with 30-second request spacing. Index pages expose only 40
notice rows even when a larger page size is requested. The collected first pages
for 1984, 1989, 1993 and 1996 do not establish complete annual coverage; zero
selected 1996 candidates on that page is not evidence of no such notices.
FIPS notices 96-79 and 98-41 concern bonds and were rejected as equity sources.

Public access does not establish redistribution permission. No affirmative
open-data redistribution license was verified for either family. Retain
attribution and source-specific terms; describe raw pages as internal audit
copies, not as CC0 material or publisher-endorsed datasets.

Reproduce the verified cache with `scripts/collect_historical_documents.py`
using `--offline`, the six notice IDs above, the four bounded index years and
`--max-notices 6`. The frozen staged proposal is
`data/raw/continuation/2026-11-14-round2-historical/proposed_historical_evidence.parquet`
(SHA-256 `c9535de185284d3530cfc5d8553525bf9688eb8565b58207557d0422f1944fed`).
The release integrates it only as `historical_document_evidence.parquet` through
the supplemental evidence loop. Fourteen focused tests pass, including a real
isolated release-reader regression showing that a conflicting historical name
becomes visible in evidence while issuer claims, votes, event inputs, observed
trading dates and the SEC-corroborated ML pair population remain unchanged.

## Primary NASD notice expansion: 14 November 2026, round 3

Twenty additional official notices were downloaded with 30-second spacing;
nineteen contain accepted NMS tables. They add **1,352 publication claims for
1,225 symbols**, including **215 newly evidenced symbols** against the frozen
95,003-symbol discovery baseline. The twenty-page acquisition includes the
[91-78 policy notice](https://www.finra.org/rules-guidance/notices/91-78), which
was retained raw and rejected for lack of supported equity tables. No host block
occurred in this batch; previous FINRA access failures remain documented.

The accepted documents cover nineteen publication days between 19 October 1984
and 1 November 1993. Examples are
[84-56](https://www.finra.org/rules-guidance/notices/84-56),
[90-84](https://www.finra.org/rules-guidance/notices/90-84),
[91-85](https://www.finra.org/rules-guidance/notices/91-85),
[92-64](https://www.finra.org/rules-guidance/notices/92-64), and
[93-80](https://www.finra.org/rules-guidance/notices/93-80).
All source URLs and raw hashes are retained in
`data/raw/continuation/2026-11-14-round3-historical/manifest.json`.
This adds 582 reported NMS entries, 449 NMS-status deletions, 294 new/old
symbol/name role claims, 24 pending claims and three scheduled additions.
The 294 role records describe 147 printed change rows, including 65 changes
whose symbol stayed the same. They do not establish 147 ticker reuses or
independent confirmations. Publication days remain separate from 1,328 printed
action dates; pending outcomes remain unresolved. All notices share one NASD
publisher family and include several instrument types.

Inspection recovered a blank name header only under an exact three-column
change-table structure and an explicit surrounding symbol/name-change heading.
The wrapped TELU/FARA name/date fragments and printed symbols `TIB I` and
`FAB KM` remain quarantined. Eighteen routing tables are excluded as non-data.
Twenty-one focused parser/collector tests pass. Independent validation checks
all 1,352 original rows, 1,325 numeric action dates, three explicit schedules,
27 raw hashes and all 9,995 unchanged round-2 fact signatures. The frozen
document release input therefore contains 11,347 claims. These remain outside
issuer voting, automatic boundary events and ML truth labels.

Discovery used bounded first pages of official indices, including newly acquired
1990–1992 pages. The verified index form does not expose 1982; no filter value
was guessed and no absence of earlier notices is inferred. Full-year or
continuous historical coverage remains unestablished.

## Bounded primary NYSE action evidence: 14 November 2026

The official [NYSE CorpAx service](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=1&page_size=100)
adds **309 accepted action claims for 295 symbols** from six cached JSON pages.
Every accepted symbol already exists in the same frozen discovery baseline;
combined NASD/NYSE symbol novelty remains 215. The sample contains 180 accepted
October–November 2020 claims and 129 July 2026 claims. Native action types,
statuses, market-event UUIDs, update timestamps and raw row provenance are kept.

Local validation is necessary even for the official service. Its June 2009
query returns only an unrelated MYND record with a null action date and a
November 2026 update timestamp. The same record also appears in the other two
query ranges. All three null-date rows are quarantined, together with 153
complex/noncanonical symbol rows whose preferred, warrant or other suffixes
are not guessed. The 465 raw rows are fully accounted for by 309 accepted and
156 quarantined rows. Zero accepted June 2009 facts does not establish that
there were no corporate actions then.

The 2020 sample deliberately stops after three 100-row pages while the server
reports 410 rows and another page. July returns a terminal page after 164 raw
rows. Neither server counts nor terminal pagination establish complete historical
coverage, especially given the null-date query leakage. The accepted rows all
pass local action-date range checks.

NYSE evidence endpoints describe the exchange's asserted action day. Original
publication dates remain unknown for all 309 claims, and `updated_at` never
substitutes for publication. An action claim alone does not verify execution,
legal succession, a common-stock classification or a continuous ticker lifetime.
The two named GORO actions remain separate claims; their stronger case-specific
adjudication uses additional registration and execution evidence. The bulk
corpus contributes no inferred CIKs, identity votes, boundary events or ML labels.

Both source families retain source-specific rights and attribution requirements;
no affirmative open redistribution license was verified. Raw pages are retained
as audit copies, without a CC0 or publisher-endorsement claim. NASD cache checks
are reproducible with `scripts/validate_historical_collection.py`, passing the
round-3 stage, frozen baseline and round-2 prior stage. NYSE staging is
reproducible with `python scripts/collect_nyse_actions.py --offline`.
The collection manifests and independent integration audit retain exact hashes,
query/page limits, parser dispositions and date meanings.

## Historical NASD expansion: 14 November 2026, round 4

Twenty further primary notices, four each from 1985, 1986, 1987, 1988 and 1994,
add **1,319 claims for 1,167 symbols**, including **209 newly evidenced symbols**
against the frozen 95,218-symbol baseline. Examples include
[85-88](https://www.finra.org/rules-guidance/notices/85-88),
[86-78](https://www.finra.org/rules-guidance/notices/86-78),
[87-80](https://www.finra.org/rules-guidance/notices/87-80), and
[94-77](https://www.finra.org/rules-guidance/notices/94-77).
The corpus now contains 45 accepted NASD notices with 3,066 primary claims;
together with the unchanged 9,600 weaker inventory claims, the frozen document
input contains 12,666 rows. These remain one NASD publisher family plus the
separately qualified inventory source, with several instrument types represented.

The new notices cover nineteen publication days from 12 November 1985 to
1 December 1994 and retain 1,227 separate printed action dates. Their 276
new/old role records describe 138 source change rows, including 68 changes
whose symbol stayed the same. NMS-status changes remain distinct from exchange
listing/delisting and independently verified execution. Completed interim-entry
wording and future mandatory schedules are classified separately. The printed
`Date of Entity` header in notice 86-78 remains preserved; its explicit interim
table context does not establish legal entity creation.

Source chronology can itself conflict. Notice 87-80's official page asserts
publication on **30 December 1987** while scheduling two additions for
**1 December 1987**. Both printed claims remain unchanged and explicitly flagged.
No original publication date or realized action was reconstructed by guesswork.
An authenticated original bulletin is needed before that metadata can constrain
historical information availability.

The quarantine retains ten starred, spaced or overlength symbol strings and one
ambiguous new/old row. Eight routing tables and four worked-transaction example
tables are excluded. Twenty-five focused tests pass; independent validation
checks all 1,319 raw rows, 26 raw hashes, 1,019 numeric action dates, 208 explicit
schedules, exact baseline novelty and all 11,347 unchanged prior signatures.
The bounded first-page selection establishes no complete annual history. Exact
offline arguments and both prior-cache checks are recorded in
`data/raw/continuation/2026-11-14-round4-historical/collection_summary.json`.

## NYSE bounded query completion: 14 November 2026, round 4

The previously unrequested [2020 page 4](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=4&page_size=100)
and [page 5](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=5&page_size=100)
add 110 raw records: **58 accepted UUID claims** and 52 complex-symbol records
retained in quarantine. All 309 earlier accepted claims retain every field.
The expanded NYSE input therefore contains **367 claims for 353 symbols**;
all of those symbols were already in the frozen discovery inventory. The actual
NASD/NYSE acquisition union adds 209 symbols.

Eight cached pages now account for 575 raw rows: 367 accepted and 208
quarantined, comprising 205 ambiguous/noncanonical symbol records and three
null-date MYND records. Accepted coverage is 238 claims in October–November
2020 and 129 in July 2026, with no accepted June 2009 fact. All five returned
2020 pages are present and total the service-reported 410 rows. This completes
that bounded cached pagination sequence. It does not establish all historical
NYSE actions, an atomic service snapshot or original publication-time coverage;
the copied and newly fetched pages retain their separate acquisition times.
The repeated null-date record still demonstrates why local date filtering is
required, including for a server-terminal query.

All 367 original publication dates remain unknown, `updated_at` stays separate,
and endpoints describe asserted action days. No CIK, legal succession, verified
execution, common-stock classification or ML label is inferred by this feed.
Reproduce the expanded cached staging explicitly with:

```text
python scripts/collect_nyse_actions.py --offline --max-pages 5 --stage data/raw/continuation/2026-11-14-round4-nyse --baseline data/raw/continuation/2026-11-14-round4-root/baseline/universe.parquet
```

The read-only integration audit at
`data/validation/round4/source_integration_audit.json` reproduces 388,751
in-memory evidence rows, preserving every field/multiplicity of all 387,374
prior rows plus the 1,319 NASD and 58 NYSE additions. It verifies source keys,
raw hashes, clocks and the 209-symbol novelty union without opening ML holdout
directories or new-company label files. The final exported-core release gate
remains separate. Source attribution, redistribution uncertainty and the
instrument/coverage limits above continue to apply.


## Historical NASD expansion: 14 November 2026, round 5

A bounded set of actual FINRA index links yielded **14 accepted new notices**
(ten from 1995 and four from 1996), with **1,827 publication claims for 1,608
symbols**. Exactly **116 symbols** are new against the frozen 95,427-symbol
baseline. Accepted publication days run from 1 March 1995 to 1 April 1996.
Examples are [95-108](https://www.finra.org/rules-guidance/notices/95-108) and
[96-30](https://www.finra.org/rules-guidance/notices/96-30). The integrated document
input now contains 14,493 claims: 4,893 NASD claims across 59 notices
plus the unchanged 9,600 weaker inventory claims. These are claims, include
multiple instrument types and remain one NASD publisher family.

The batch made 22 new requests, obtained 2,746,826 new bytes and reused two
hash-verified index pages. Its bounds were three actually linked index pages
per year, at most 20 notice attempts, 30 seconds between FINRA requests,
4 MiB per file and 40 MiB overall. No HTTP403/429 occurred; either would stop
further requests. Pagination is bounded discovery, not full annual coverage.
Raw bytes, acquisition timestamps, hashes and table/row locators are retained.

Source date defects remain visible. Three 1994-numbered notices (94-5, 94-42,
94-51) returned under the 1995 filter also assert 1995 CMS publication dates;
the whole documents remain rejected, with no guessed original date. In
[96-21](https://www.finra.org/rules-guidance/notices/96-21), the additions
column mixes values such as `1/22/96`, `7/2/96` and `2/13/96` within a table
claiming past additions as of 22 February. **All 82 otherwise valid dates in
that column are quarantined**, retaining publication/name/ticker observations
with blank action dates and `quarantined_numeric_date_order`. Every original
value remains in row-level quarantine and raw HTML. No numeric date was flipped
and these claims are not called prospective schedules. Changes/deletions keep
independently parseable dates; the batch retains 1,740 such numeric action-date
claims and five other claims without a resolved action date.

The 107 parser review entries comprise those 82 retained-publication/date
quarantines, six excluded malformed-date rows (five `2/1496` strings and one
displaced `ADR)/` descriptor), eight ambiguous symbol records, one ambiguous
new/old row and ten routing tables. The three whole-document rejections are
separate. Typography-only notice-heading variation is accepted, while the full
notice number must match; source text, identifiers and dates are not repaired.

Twenty-four focused tests pass. Independent offline validation checks all
1,827 raw locators, 24 raw hashes, 1,740 parsed numeric dates and 82 quarantined
action dates. All 12,666 earlier fact signatures remain unchanged, and all 27
fields/multiplicity of earlier evidence survive the proposed union with no
duplicate provenance key. `scripts/validate_historical_collection.py` accepts
`--output` so a pipeline can save its own validation without rewriting the frozen
stage record. Exact offline collection/validation arguments and hashes are in
`data/raw/continuation/2026-11-14-round5-historical/collection_summary.json`.

These are publication observations, not verified listing execution, legal
continuity or ticker lifetimes. No CIK, issuer vote, boundary event or ML label
is inferred. Primary authority does not resolve contradictory metadata or
mixed numeric formats. No affirmative redistribution license was verified;
retain attribution, publisher terms and internal raw audit copies without a
CC0 or publisher-endorsement claim. Acquisition is stopped at the stated bound.

The round-five published preservation audit passes: 390,578 historical rows
retain all 388,751 prior rows plus exactly 1,827 disjoint additions. The
discovery inventory has 95,543 symbols. Its 26-event change versus the frozen
release comes from a pre-existing change_pages refresh already present at
round-five start, not these notice claims. The selected run keeps separate raw
source, published-preservation, primary-cohort and new-cohort validations.
See [the fifth continuation](ROUND5_CONTINUATION_REVIEW.md) for the paired ML
tradeoff and final release checks.

## Prospective financial ML exercise: 15 November 2026

The most direct financial extension is an input-quality experiment: compare one
small next-window volatility classifier under ticker-only links and independently
checked dated security links. This is a design, with no new fitted model or
performance claim. Local listing/coverage files contain no usable OHLCV or
return table. Settlement observations cannot substitute for prices. Stable
security identifiers, delisted coverage, adjustments and permission to use the
price data are feasibility gates. The user reports no WRDS/CRSP access, so this
price-dependent design is deferred rather than the recommended class exercise.

[Shumway (1997), The Delisting Bias in CRSP Data](https://doi.org/10.1111/j.1540-6261.1997.tb03818.x)
documents a different financial-data bias involving missing delisting returns.
It motivates careful input audits but is not a ticker-reuse or ML replication.
The current [PERMNO/PERMCO provider page](https://indexes.morningstar.com/research-data-products/permno)
describes permanent identifiers and licensed institutional access. Two older
CRSP guide URLs returned404 during this review; that is a link failure rather
than evidence that the products or historical data do not exist.

A no-price alternative ranks cases for primary review under a fixed budget.
It needs newly adjudicated error labels, not the existing collision score or
the resolver's own result. [Li et al. (2011), Linking Temporal Records](https://www.vldb.org/pvldb/vol4/p956-li.pdf)
provides temporal-linkage prior art. [JEL](https://arxiv.org/abs/2411.02695)
describes company entity linking for financial news at JPMorgan Chase
(IAAI-21, later arXiv submission in2024). The publisher page denied this
automated request; the authors' arXiv record was readable. Public availability
of its enterprise evaluation data is not established.

[Basile et al., Disambiguation of Company names via Deep Recurrent Networks](https://arxiv.org/html/2303.05391v2)
studies matching and active-learning label selection (2023 preprint, ESWA2024).
Its labelled registry and bank-transfer datasets differ from ours. The code
repository URL linked in the paper returned404 during this review, so no
ready-to-run full replication is promised. Expected-error review ranking and
uncertainty-based active learning are distinct objectives and need separate
evaluation. Proposed controls and data gates are recorded in
`presentation/session7/ml_extension_proposal.json`.

The selected no-price class direction is contextual issuer assignment followed
by a review signal. A source's explicit CIK supplies the withheld association
label, while its full publisher family must be removed from candidate/history
construction. This is evaluated against a strong ticker/date/name rule.
Agreement with a source-reported CIK must remain distinct from independently
verified legal or security identity. A primary-adjudicated subset is needed
before measuring real errors found per fixed review budget.

An aggregate score-blind upper-bound check, excluding original closure and
known components represented in the frozen pool plus round-five participants,
leaves at most 11,755 Massive rows / 4,782 CIKs and 2,992 SEC rows / 1,802 CIKs.
These are not an eligible benchmark: complete alias, additional registry,
stock/date-quality and independently available candidate checks remain. The
proof is `presentation/session7/source_assignment_feasibility_bounds.json`.
No new model, heldout prediction or cohort was created.

## Reassignment and bankruptcy forecast review — 15 November 2026

The new [reassignment pilot](TICKER_REASSIGNMENT_ML_PILOT.md) reads native raw quarterly rosters, never the compiled runs' final metadata. It excludes three empty 2003 files and uses 93 nonempty quarters / 841,142 observations. Counts and scope differ from the aggregate feasibility bound because origins require exact uppercase 1–5 letter symbols. All instrument types count toward presence/returns. ADRP denotes preferred ADRs, though none occurs in eligible departures; actual selected types are CS and ADRC. Missing early venue/type fields and source-era changes select the training population. Retrospectively effective-dated vendor records do not establish investor-time knowledge.

[Massive All Tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers) documents date/active/CIK fields; [its security-master explanation](https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master) distinguishes effective dates from archived record versions. [SEC Release 34-77395](https://www.sec.gov/files/rules/sro/nms/2016/34-77395.pdf) approved a 2016 reservation/release amendment. These historical mechanics and regime change explain why absence cannot mean availability; this review is not a complete current-rules audit.

[Singer and Willett 1993](https://doi.org/10.3102/10769986018002155) and the [survival authors' competing-risk vignette](https://cran.r-project.org/web/packages/survival/vignettes/compete.pdf) support a discrete-time/competing-return design. The fixed model adapts methodology; it does not reproduce a prior ticker-reuse forecast or establish novelty. A bounded search found no exact ready-to-replicate ticker-reuse forecasting paper.

Public bankruptcy sources were actually downloaded and audited separately. ECL supplies identifiable dated labels but no predictors; an anonymous American file repeats eventual status and is unsuitable for a genuine 12-month issuer task. The [bankruptcy audit](BANKRUPTCY_ML_FEASIBILITY.md) records exact hashes, source access, label dates, split overlap, terms and a version-specific eligibility-threshold discrepancy. Full multimodal ECL needs Compustat; a future text/SEC-accounting exercise may avoid it. SEC 8-K Item1.03 also includes receivership/plan-confirmation events and is not itself an initial-petition label. No staged metadata was ingested into the canonical release or relicensed.

## Contextual source-association experiment — 15 November 2026

Native Massive snapshots supply real ticker/date/name/market queries and withheld native-CIK association labels. All Massive descendants are excluded from independent candidate identities/history/features. Candidate names derive only from SEC bulk profiles/current+former names; direct ZIP comparison of16profile and16former-name cases (25distinct CIKs) finds0field differences. SEC snapshot date sets stay actual points; Item5mentions remain regex-extracted report-year claims, not exact listing lifetimes. Quarantined archived SEC maps and name-inferred CIK sources are excluded.

Strict known-family exclusions include prior name-study cases, all3,192consumed reuse-pilot components and11reviewed components. The fresh catalogue contains38,722CIKs and53,033name rows before duplicate normalization. Exact ticker retrieval covers241of1,527real SHA-capped queries, motivating a fixed name fallback without oracle insertion. Later whole-query purges protect held-out target families; final293queries retain every candidate miss. Independent construction checks all7,748pair labels,38,743CIK group assignments,77pre-fit count corrections and20retrieval/feature pairs against436native observations and20actual query rows.

The [completed experiment](CONTEXTUAL_ISSUER_ML_PILOT.md) reports a small source-agreement gain, not proven legal error prevention. Its comparator is the best of five registered fuzzy/time weights, not every deterministic rule. Post-result inspection finds a vendor-CS fund example. The [2015NXJ report](https://www.sec.gov/Archives/edgar/data/1087786/000089180415000434/nxj.htm) and [filing index](https://www.sec.gov/Archives/edgar/data/1087786/0000891804-15-000434-index.htm) support the fund identity; this diagnostic does not revise scope, labels or test scores.

[Li et al.2011](https://www.vldb.org/pvldb/vol4/p956-li.pdf) motivates temporal linkage; [JEL](https://arxiv.org/abs/2411.02695) is financial-company linking prior art; [WDC Products2024](https://www.openproceedings.org/2024/conf/edbt/paper-14.pdf) motivates unseen-entity/label-quality controls. [Meduri et al.2020](https://arxiv.org/abs/2003.13114) studies active-learning quality/label cost, a different objective from audit yield. No full reproduction of their systems or datasets is claimed.

## Positioning and existing alternatives — 15 November 2026

The core problem and principal functions already exist. [CRSP PERMNO/PERMCO](https://indexes.morningstar.com/research-data-products/permno) supplies permanent security/company identifiers under licensed access. [QuantConnect US Equity Security Master](https://www.quantconnect.com/data/quantconnect-us-equity-security-master) explicitly includes historical ticker changes and delistings, and lists cloud access as free. Its downloadable local product is separately priced and LEAN-specific use differs from a freely redistributable CSV. This corrects any implication that free access alone differentiates Ticker Afterlife. The underlying price dataset is a separate question.

[OpenFIGI](https://www.openfigi.com/api/overview) supplies free identifier mapping; [Massive All Tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers) supports historical date queries with plan-dependent depth. [Adanos Free Ticker Database](https://github.com/adanos-software/free-ticker-database) provides free reference tables/aliases; a complete historical interval reconstruction was not verified in that repository. Another site, Symbology Data, advertises dated SEC mappings, but its ownership, actual coverage and downloadable data were not established and it is not used as an audited independent comparator.

Temporal entity matching and financial-company ML linking are established prior art, including Li et al.2011 and JEL. The project's contribution is an implementation, evidence aggregation and a measured audit experiment, not an invented permanent-ID system or a new learning algorithm. No benchmark against commercial/platform masters establishes superior coverage or correctness. The contextual pilot's five additional source agreements and tied20-case audit yield do not prove broad ML superiority or real legal/security-error prevention.

An applied class project can remain useful without a novel underlying concept. The defensible position is an evidence-transparent historical issuer-link audit, with explicit uncertainty and bounded coverage. Public availability, permitted redistribution and new primary-adjudicated evaluation remain required before a freely shareable alternative or research novelty claim. The professor already approved the idea and requested a small ML exercise; this supports class suitability, not a predicted grade.

## Actual public comparator downloads — 15 November 2026

The [external collection report](EXTERNAL_DATA_COLLECTION.md) replaces link-only availability assumptions with downloaded files and source manifests. Adanos has historical/canonical tables beyond aliases: the pinned subset contains 97,757 listings and 99,088 history events. However, effective event dates are blank in the history table; its observed dates are in 2026, and canonical date filling must not turn them into verified exchange actions. Its upstream licensing report limits the repository MIT claim.

Complete current SEC feeds add 542 symbol-level coverage leads outside the current canonical ticker set. A fixed 200-symbol OpenFIGI sample returns 199 mapping rows; no native CIK or historical interval is supplied. All public LEAN US map/factor fixtures are downloaded, but they are small samples rather than the production master. NYFed supplies 1,495 dated bank RSSD–PERMCO links; CRSP/WRDS supplies a tiny actual demo and public documentation. SymbologyData supplies one public issuer-page extract, not a verified bulk export. Massive unauthenticated access returns HTTP 401. None of these comparator observations was ingested or used to revise completed ML tests.

## Verification and selected transfer requested afterward — 15 November 2026

The initial 542 count was a raw-string difference: 530 already exist after canonicalization. Verification downloaded 276 native SEC submissions profiles, two official Nasdaq directories and 20 primary filings. A partial transfer admits 493 profile-confirmed current associations plus seven symbols resolved by native issuer filings and current directory support; 42 leads remain unresolved. The seven new canonical symbols are three common-share names, two warrants, one right and one preferred. Nine filing-date symbol observations are separate historical evidence; scheduled dates are not assumed to be executed sessions. The [verification receipts and adjudication](../data/validation/sec_additions_20261115/verification_report.md) preserve stale-profile/current-directory disagreements and all unresolved cases.

The verified transfer uses separate partial SEC-family runs, never a truncated replacement of the complete SEC daily source. The full raw external reference pack remains preserved; it is not wholesale training or canonical truth. Source-family voting prevents counting several SEC routes as independent publishers. Former-name timestamps are normalized to the existing calendar-date schema while the raw timestamp strings are retained in staging. Facebook's first-trading-date correction is based on its 2012 Form10-K Item5; the actual issuer-hosted PDF and a pricing announcement distinguish 18 May trading from 17 May registration/pricing. [Historical explanation](HISTORICAL_COVERAGE_EXPLAINED.md).

All fresh eligible NYSE/Nasdaq target families were consumed by the earlier contextual study. The separate new XASE experiment therefore prospectively broadens the exchange scope while retaining the prior target/alias exclusions. It uses native Massive query labels with the whole query publisher withheld from the independent SEC candidate catalogue; the accepted native SEC subset supplies catalogue aliases/observations. No primary-adjudicated legal accuracy or before/after gain across the two cohorts is claimed. The untouched 65-query test gives 61 source agreements versus 59 for the stronger rule, with two ML abstentions; all rows remain REVIEW and audit prioritization worsens. [Full protocol and caveats](../data/experiments/contextual_issuer_pilot_v2/report.md).
<!-- current-primary-round2 -->

## 15 November2026 — bounded primary-source additions

The latest round is documented in [current results](RESULTS.md) and [primary/history evidence](ROUND2_PRIMARY_HISTORY_20261115.md). Earlier dated sections remain historical experiment records, not current counts.

39/42 current associations are corroborated by native filings and official directories; 3 remain unknown. 64 filing observations and 13 listing-action claims retain native dates and provenance. 44 downloaded-primary action receipts add only 2 new action triples. 45 prior unit labels are corrected from original official-directory composition text; no extra companies are claimed. 2,102 identified secondary actions cannot pin exact boundaries. Current venues/types are separate from full historical security identity.

A separate six-case market-metadata check found that widened issuer-coverage dates were being used to choose a venue. The bounded correction uses original observation dates, retains every conflicting observation, and changes only venue fields and derived stock-scope labels. HOFF and NVIV return to the latest source-reported NASDAQ label; AAII, MCEL and UCBH retain the later OTC observations, and DMPI retains NASDAQ. Reg SHO records have compiled, name-linked CIKs; the market observations do not establish native legal identifiers, executed listing transitions or a full as-of venue history. The rule covers these six reviewed pairs, with fingerprints that require new review if the underlying evidence changes. [Decisions and observation dates](../data/validation/latest_venue_round2_20261115/venue_decisions.csv) · [Metadata-only receipt](../data/validation/latest_venue_round2_20261115/followup_restatement.json).
