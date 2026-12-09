# Bounded primary-history review — 15 November 2026

State: **promoted_main_release_with_native_venue_metadata_followup**. Promotion: **2026-11-15T05:24:58.304183+00:00**. This report derives counts from the archived baseline and the checked final tables; it does not substitute candidate totals for an unpromoted main release.

![Bounded source audit](figures/round2_primary_history_20261115.png)

Reviewed all **42** quarantined symbol leads: **39 accepted current associations**, comprising 37 known symbols and two new symbols, **TORXF** and **GLLD**. The three remaining leads are **KPTIQ, KNRXF and ABGC**. The current batch spans 21 preferreds, 13 warrants, 3 units, 1 common share and 1 note. It adds **64 isolated dated symbol observations** and preserves **13 listing/action document claims**, including overlapping source statements and schedules. These are document claims, with repeated stages and sources for the same events.

Both new symbols are outside the NYSE/Nasdaq common-stock scope: TORXF is OTCQX common stock; GLLD is an NYSE Arca unsecured exchange-traded **note**, despite the directory's ETF flag Y. A named unit containing warrant components remains a unit. The three unit corrections have focused regression tests.

A separate verified transfer corrects **45** older unit-classification metadata rows. Previous types: `{"RIGHT": 15, "WARRANT": 30}`; corrected types: `{"UNIT": 45}`. The original raw receipts and older audit are preserved; the reconstructed current metadata is restated. [Correction transfer](../data/validation/unit_classification_round2_20261115/primarydatedcorrections.csv) (SHA256 `c3752257e189c0a7cf62a328eb261085446f36d74bb89593d6f0539adcfd8c18`).

| Release measure | Before | After | Difference |
|---|---:|---:|---:|
| Ticker × issuer periods | 70,880 | 70,888 | +8 |
| Distinct symbols | 56,096 | 56,098 | +2 |
| NYSE/Nasdaq stock periods | 26,318 | 26,315 | -3 |
| In-scope symbols | 21,136 | 21,134 | -2 |
| Mechanical in-scope issuer IDs | 20,513 | 20,509 | -4 |
| Dated event rows | 354,444 | 354,646 | +202 |
| Historical evidence rows | 390,578 | 390,578 | +0 |

The issuer-ID count is a mechanical representation, not an independently adjudicated firm census. The period change can include corrected boundaries and rejected extraction metadata as well as added observations. It must not be read as a count of newly discovered companies.

## Follow-up: venue observations have their own clock

A separately checked metadata follow-up stabilizes six existing ticker/CIK venue attributes. The original promotion receipt remains unchanged. The report verifies the follow-up's before hashes against the original promoted hashes and verifies its effective current identity/core/CSV hashes. Dates, CIKs, names, source votes, model parameters and ownership timelines are preserved; exchange_group and scope are derived again from the corrected exchange metadata.

| Symbol | Existing CIK | Latest raw venue observation | Selected venue metadata | Decision |
|---|---|---|---|
| AAII | 1013243 | 2005-05-10 | OTC | latest_original_observation_clock |
| HOFF | 1051431 | 2006-07-20 | NASDAQ | latest_original_observation_clock |
| MCEL | 1114872 | 2008-07-24 | OTC | latest_original_observation_clock |
| NVIV | 1292519 | 2024-01-02 | NASDAQ | latest_original_observation_clock |
| UCBH | 1061580 | 2009-11-18 | OTC | latest_original_observation_clock |
| DMPI | 1498382 | 2020-07-02 | NASDAQ | latest_original_observation_clock |

The source runs for these six pairs were unchanged between baseline and reconstruction. A builder can synthetically widen a RegSHO ownership-support window; that widened end is **not a venue-observation date**. The follow-up selects the last actual recorded nonblank venue, with unresolved equal-clock venue disagreement left ambiguous. It changes the HOFF/NVIV metadata back to NASDAQ; the four other choices are supported by their last recorded venue evidence.

RegSHO lists provide ticker, name, venue and source-list dates. Their CIKs in the compiled runs are name-linked associations, not native filer identifiers. The exact existing effective-CIK filter prevents another reuse of the same ticker from supplying a venue, without treating that linkage as independent legal identity gold. Massive historical query fields are attributed vendor observations. These dates establish **observed venue metadata**, not completed listing/delisting dates, investor-time availability or continuous historical venue lifetimes. A whole-period scope label must not be interpreted as proof that every day of that ownership period traded on its latest observed venue.

[Follow-up contract and effective hashes](../data/validation/latest_venue_round2_20261115/followup_restatement.json) · [Six decisions](../data/validation/latest_venue_round2_20261115/venue_decisions.csv).



## The fixed 158 historical-action leads

All 158 have a disposition. **44 downloadable-primary action claims** are retained: 42 native FINRA actions and two issuer-hosted filing copies. **42 already occur as exact date/old/new triples in the consumed release; only two exact triples are additional.** These confirmations add provenance without being counted as new actions or independent extra votes. Eight browser-readable primary adjudications remain separately labeled; direct SEC 403 responses are not represented as downloaded native documents or assigned native byte hashes.

| Registry disposition | Rows |
|---|---:|
| `secondary_provider_action_unconfirmed` | 93 |
| `primary_exact_redundant` | 41 |
| `secondary_only_unresolved` | 13 |
| `primary_contradicted_destination_and_date` | 3 |
| `secondary_date_contradicted_primary_corrected` | 3 |
| `primary_contradicted_destination_and_unsettled_trading_clock` | 1 |
| `primary_exact_browsed_common_stock_venue_change` | 1 |
| `primary_browsed_supported_schedule_plus_current_symbol_observation` | 1 |
| `primary_browsed_exact_when_issued_to_regular_way` | 1 |
| `primary_browsed_exact_fund_outside_operating_stock_scope` | 1 |

Primary documents correct HECC→HECCQ to 15 April 2016, LRW→TBI to 18 December 2007 and APAT→CLFD to 2 January 2008. The two latter corrections provide narrow named-filer symbol constraints rather than company IPO dates. ABER→DDC, NEOI→CLBS, NRLS→PALI and CIPH→AWH contain historical-state/date problems. Valid METH→MEI, when-issued BHFWV→BHF and ETF VIXH→DWPP cases retain their separate meanings: none establishes unrelated-issuer ticker reuse. The NYSE Arca fund bulletin establishes unlisted trading privileges; its date cannot be used as a primary-listing start.

Two exact primary transition observations and named-filer lower-bound constraints are separate from the 64 filing/listing points: **TBI (2007-12-18); CLFD (2008-01-02)**. Their source publications can be retrospective; their effective dates must not become issuer IPO dates or investor-time availability. The metrics retain each corresponding candidate floor check.

## Conservative source policy

The StockAnalysis archive literally supplies later/current symbols beside older dates; replaying its embedded field reproduces all 100 pending StockAnalysis claims. A narrow source predicate retains **2,044** raw claims as unconfirmed discovery evidence and withholds exact-boundary authority. It covers 1,944 previously consumed rows plus 100 pending rows. This does not mean all those actions are false, and it does not apply to unrelated Nasdaq/API/EODData routes. Final source event types: `{"symbol_change_unconfirmed": 2044}`.

Separately, **58** pending EODData claims remain quarantined pending attributable primary confirmation. **2** OCR fiscal-year/SIC header rows are quarantined as extraction metadata. They do not identify legal issuers. Raw extracts remain preserved. Suspicious historical S fiche identities and the pre-existing GORO adjudication are not re-adjudicated by this bounded batch.

## Source clocks and security identity

All 64 symbol-history rows are points: first_seen equals last_seen. The 39 current rows use 15 November observation dates; no interval between sparse filings is asserted to be a full listing lifetime. Filing, acceptance, publication, scheduled action, completed action and retrieval clocks are different fields.

CFR.PrB was expected to move NYSE→TXSE on 12 November; an exchange first-day release confirms that calendar-date transfer. The operational alert's 8:00 a.m. ET wording and issuer market-open wording do not establish an exact execution time. Texas Capital's 9 November exchange release retrospectively states its 8 October Nasdaq→TXSE transfer, then confirms TCBI.PRB→TXCP.PRB on 9 November. Its 13 November SEC cover still prints TCBI PRB; the contrary source text remains unchanged. ET Series I's 5 October transfer is scheduled in earlier sources and later TXSE presence is observed; this batch does not force that exact execution date.

The current directory code F is TXSE, distinct from M/NYSE Texas, under the downloaded 2026 protocol versions. That context-specific mapping must not be applied to older F codes. Generic directory definitions omit F; the versioned Nasdaq BBO and NYSE volume specifications supply the code evidence.

GLLD is listed in a 12 November native pricing supplement. The 2 November change announcement is prospective; its 24 February 2023 note-settlement date does not date the new ticker. The same CUSIP/terms support a renamed note. TORXF is current OTCQX in its 10 November native 6-K exhibit; its NYSE TXR start/OTCQX cessation is expected 17 November and is still future at this audit.

KPTIQ's native 8-K only expects OTC trading and warns it may never start; OCC memo 60193 download 403 remains an access failure. KNRXF has no acquired primary current-symbol proof: the 12 November issuer statement reports 11 November suspension while explicitly retaining NYSE American listing during appeal. ABGC's S-1 proposes an IPO; a desired ticker does not establish trading.

## Preservation, checks and reproducibility

The current batch has 79 source/reference receipts, 77 HTTP 200 and two preserved 403 failures, plus 31 reused native SEC profiles. SEC feed, submissions and filing routes are same-publisher corroboration, not independent CIK gold. Exchange listing claims do not create independent CIK labels. Complete existing SEC daily data and raw receipts for the earlier 500 accepted rows are preserved; the additions are partial sources. Reviewed classification metadata can be corrected through the separate dated transfer above.

This report verifies frozen preparation/transfer hashes, final main hashes and **312** prior model/experiment files; changed prior files: **0**. Original complete SEC daily unchanged: **True**. Final release invariant errors: **0**, warnings: **142510**. Internal consistency is not historical accuracy or complete market coverage. The worker's 19 focused regression tests and 11 stage checks cover the new classification/source gates; the integrator separately reports the full project test run.

Reproduce with `python scripts/report_round2_20261115.py` after guarded promotion. A completed isolated candidate can be rendered only into its validation directory with `--preview`. No models are loaded or scored by this generator.

The separately frozen [new review-prioritization ML report](../data/experiments/audit_priority_pilot_v3/report.md) is available. Its own protocol and results determine its claims; no ML gain is inferred from these data counts.

Source audit artifacts: [42lead audit](../data/validation/quarantine_round2_20261115/report.md), [158action audit](../data/validation/pending_events_round2_20261115/report.md), [current transfer hashes](../data/validation/quarantine_round2_20261115/transfer_manifest.json), [generated metrics](../data/validation/continuation_round2_20261115/report_metrics.json). Coverage is a bounded reconstruction, not complete US stock/security history or a profitability result.
