# Project audit — 12 November 2026

This is the **first audit's historical report**. Continued primary-source checks
later found stale mappings in the restored SEC archive, and that source was
quarantined for identity voting. Its use and correction are preserved in
[RESEARCH_JOURNAL.md](RESEARCH_JOURNAL.md). For current outcomes see
[ROUND3_CONTINUATION_REVIEW.md](ROUND3_CONTINUATION_REVIEW.md), [STATUS.md](STATUS.md) and the
latest generated quality/evaluation reports. The figures below describe the
earlier milestone, not an immutable final truth.

The project is useful as a retrospective, evidence-backed ticker identity resolver
and broad discovery inventory. It is not an exhaustive US security master, and its
heuristic confidence scores are not calibrated probabilities. The audit found
material correctness defects and corrected them before expanding the evidence.

## Baseline findings

The actual starting release had 41,469 identity periods, 34,895 identity tickers,
274,270 event rows and 74,091 historical evidence rows. The status document still
reported 20,287 periods and 107,401 events.

The new invariant audit found **1,126 error occurrences**, not 1,126 independently
wrong companies. These included 490 CIK/issuer-ID mismatches, 498 duplicate events,
65 malformed event dates, two missing event dates, noncanonical symbols, and
malformed historical date fields. Some dates literally contained `http://www`.
The original 35 tests passed despite these defects, illustrating why real-data
invariant checks are needed alongside small regression fixtures.

## Changes implemented

| Area | Problem | Result |
|---|---|---|
| Identity consistency | Name-filled CIKs left provisional NAME/FIGI issuer IDs behind; summaries preceded enrichment | Issuer IDs, summaries, confidence and source counts are derived from final rows |
| Boundary handling | Recent activity could suppress a matured delisting; pending events could force closure today | Matured and future-effective events handled separately; coarse claims remain uncertain |
| Date meaning | Tiingo price endpoints were treated as listing/delisting events | Coverage facts have distinct event types and cannot pin identity boundaries |
| FINRA | Announcement dates substituted for effective dates; incomplete pagination and missing fields | Effective-date parser, provenance, pagination, replay and explicit backfill checkpoints; old unverified dates downgraded |
| Source dependence | Mirrored files could add repeated votes and confidence | Known mirrors collapsed into publisher families while origin-file counts remain available |
| API | Overlapping exact candidates were uncertain in resolve but unknown in audit; cached releases stayed stale | Consistent uncertainty, file-change cache refresh, normalized inputs and visible quality flags |
| ML evaluation | Negative-pair second issuers crossed validation folds; threshold reporting reused held-out information | Both-endpoint issuer-disjoint evaluation, fixed thresholds, deterministic sampling and scored-pair coverage |
| Ingestion | Partial exchanges, severe universe truncation and malformed successful responses could look valid | Complete-roster checks, retention guard, pagination validation, bounded retries and secret-safe errors |
| Release checks | No release-wide invariant gate | Machine-readable report and CI publication gate; local build validates tables before replacement |
| Archive scalability | FRASER concatenated over ten million OCR rows, accepting recurring headings | Streaming aggregation, conservative noise filters, strict full-name candidate matches and explicit evidence-only output |

Invalid dated event records are preserved in `data/raw/quarantine/`. Historical
dates retain raw invalid values in separate columns while safe date fields stay
blank. Nasdaq closing-cross `FILE / CREATION TIME` footers are excluded without
removing a genuine security merely because its symbol happens to be FILE.

## Additional data and access

Kibot's two public rosters contributed **40,368 attributed equity/ETF records**
covering **26,210 canonical symbols**, including **13,784 vendor-delisted records**.
Those counts overlap; they do not represent 40,368 new companies or confirmed
delistings. Instrument filters removed futures, forex and indexes. Vendor archive
starts remain separate from historical identity dates.

Of these inventory records, 11,279 have blank names. In the unified export, 200
symbols carry both a vendor-delisted flag and a currently active identity period.
This can reflect ticker reuse, different security lines, stale vendor status or
an identity error; it is a manual review queue, not proof that either source is
wrong. No status was overwritten automatically on that basis.

Seven cached SEC archive snapshots, 2017–2018, were restored to the source build.
The unified `universe.parquet` / `universe.csv.gz` exports the union of identity
and historical evidence, preserving evidence-only status, source lists, date
envelopes and unconfirmed vendor flags.

Tested collectors were added for SEC fails-to-deliver archives and Alpha Vantage
listing status. **No live data from these two sources was collected in this
audit.** SEC requests failed in the environment; Alpha Vantage requires a personal
key. CSI's stock master and Quotelinks' large-company delisting file were identified
but not ingested. Details, source links and commands are in [SOURCE_REVIEW.md](SOURCE_REVIEW.md).

The original statement that a new free Massive key can reproduce all reference
history from 2004 is incorrect under the current endpoint entitlement table. Basic
lists two years; deeper historical reference access requires an eligible plan.
Existing caches were preserved, with no purchase or account change.

## Material limitations and next priorities

1. **Replace filing-coverage boundaries with verified actions.** First/last public
   filings do not define legal issuer lifetime. The SEC says [CIKs are permanent
   and do not expire](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/understand-utilize-edgar-cik-cik-confirmation-code-ccc).
   The existing minus-90-day/plus-two-year relinking screen remains heuristic.
   Affected output carries `cik_lifetime_heuristic` and
   `boundary_basis=filing_coverage_heuristic`, with confidence capped at 0.60.
   Those splits must not be described as independently verified reorganization dates.
2. **Refresh legacy FINRA API history.** Announcement-only rows are preserved as
   `*_unconfirmed`, so they cannot supply false boundary precision. Recovering
   effective dates requires a successful upstream refetch; the existing stored
   announcement date alone is insufficient. Use
   `python scripts/backfill_events.py --part finra --finra-start 2018-10-01 --finra-refresh`.
3. **Collect official FTD history.** This is the strongest newly verified public
   source for dated ticker/name/CUSIP observations, including retired/OTC symbols.
   Sparse presence and publication delay must remain explicit.
4. **Create a larger independently verified evaluation set.** The 18 handpicked
   gold cases are smoke tests. Weak name-pair labels do not establish the accuracy
   of ticker ownership dates. Keep evaluation sources out of ingestion; record
   unresolved, ambiguous and incorrect cases separately, including exact dates and
   share classes. Quotelinks is a possible supplementary recent holdout.
5. **Separate issuer identity from security identity.** A CIK may cover several
   share classes or hundreds of funds. Names/security descriptions can reflect a
   later observation: a correct CIK does not validate historical Class A/Class C
   descriptions. Exchange delisting also does not necessarily mean the security
   stopped OTC trading or the issuer ceased to exist.
6. **Track when evidence became available.** This database is reconstructed
   retrospectively. Effective dates, settlement dates, retrieval dates and
   publication dates are different. Current outputs are not proof of a
   lookahead-free trading universe.
7. **Keep pre-2000 coverage claims modest.** IPOs, index membership, price coverage
   and archival company names are useful but incomplete. No verified free
   exhaustive 1960s–1990s US ticker/issuer timeline was found. FRASER contributes
   no automatic ticker mappings or confirmed CIKs.

Confidence still increases with repeated observations and uses hand-selected
weights. Publisher-family grouping reduces known dependence but cannot prove
independence between vendors. Passing the quality gate establishes internal
consistency, not historical truth or completeness.

## Verification

The rebuilt release passed the invariant gate with **zero error occurrences**.
The final full test run passed **168 tests**; compilation and whitespace checks
also passed. Dependency deprecation/platform warnings did not fail the tests.

The refreshed outside-reference check resolved 98.7% of 35,288 royelee
observations, with matching CIKs for 97.8% of resolved observations. Both sides of
83.1% of the 1,509 Quant-Lodge symbol-change pairs carried the reference CIK.
These are reference-set agreement figures, not population accuracy estimates.
Name-model evaluation also reports its selected scoring population: 54.39% of
pairs were eligible under strict both-endpoint holdout. Same-issuer positives
are overrepresented in that subset, so its precision is not deployment precision.

| Measure | Before audit | Rebuilt release |
|---|---:|---:|
| Identity periods | 41,469 | 43,187 |
| Tickers with identity periods | 34,895 | 35,592 |
| Historical evidence rows | 74,091 | 114,450 |
| Event rows | 274,270 | 273,705 |
| Discovery universe | - | 64,531 |
| Evidence-only discovery symbols | - | 28,939 |
| Unique symbols carrying unconfirmed vendor-delisted flags | - | 13,754 |

The event decrease is intentional: 565 duplicate or invalid-date records were
removed from the usable event table. The broad universe is not a count of
companies or confirmed delisted equities.

Warnings remain explicit: **164** periods depend on filing-coverage heuristics,
**34,430** legacy events lack confirmed effective dates, **42,796** evidence rows
are undated, and **62** evidence rows retain quarantined invalid raw dates.
These warning categories sum to 77,452 occurrences; they are not 77,452 distinct
incorrect securities. A zero-error result must not hide these limitations.

The streaming FRASER pass processed **11,344,567 cached OCR rows**, rejected
**2,958,042**, and produced **274,656 archival name evidence records** with
**5,302 candidate** name links, **zero confirmed CIKs** and **zero ticker mappings**.
Accepted archival text is still unverified OCR evidence, not a clean company
master or a historical security universe.

Use the refreshed [DATA_QUALITY.md](DATA_QUALITY.md), [STATUS.md](STATUS.md) and
[RESULTS.md](RESULTS.md) for generated release counts, warnings and evaluation
metrics. The audit includes unit/regression tests, real-release invariant checks,
and a complete local rebuild. Optional-source network failures are reported
separately from parser tests and existing cached data.

## Verified source integration and new ML study — 15 November 2026

All 542 raw SEC-symbol leads were checked against 276 fresh native profiles, two official directories and 20 primary filings. Canonicalization recognizes 530 existing symbols; 500 current associations were confirmed, including seven actual new symbols, and 42 leads remain unresolved. Nine filing-date symbol observations are separate from current retrieval dates. A narrow primary constraint corrects FB's first-trading proxy from 17 to 18 May 2012; the seven additions retain observed-coverage starts rather than inherited company IPO dates. [Integration, field changes and graph](VERIFIED_SEC_INTEGRATION_20261115.md).

The main release contains 70,880 ticker–issuer periods and 56,096 symbols. All 70,873 previous period anchors remain, plus seven; 93 retained anchors have some temporal-field change after reconstruction. This is not a claim that every inferred boundary became primary-verified. The historical-source audit distinguishes filing years, observation envelopes, additional continuity assumptions, undated placements, legal events and actual trading sessions. A zero inferred-day counter does not establish daily coverage. [French historical explanation and graph](HISTORICAL_COVERAGE_EXPLAINED.md).

Promotion stopped when one raw event file acquired 153 rows during the long build. Its newer bytes were preserved unchanged. The candidate's final event export was reconciled to the archived input snapshot already used by the boundary index; an independent byte/normalization audit and all eight start checks passed before promotion. The 153 newer action claims remain separately pending and may affect future boundaries; they were not silently erased or claimed as verified additions. The event export's 386-row increase over the old compiled release reflects existing archived-input alignment, not 386 new verified SEC actions.

The new registered XASE study preserves all earlier finals and uses fresh targets after the same-scope pool was exhausted. ML matches the source CIK on 61/65 queries versus 59/65 for the stronger rule, with 2 wrong proposals and 2 abstentions versus 6 wrong rule proposals. The difference interval includes zero, all 65 rows remain REVIEW, and the fixed review queue worsens 0/20 versus 4/20. No automatic production replacement is claimed. [Full frozen report](../data/experiments/contextual_issuer_pilot_v2/report.md).

Final checks pass: 649 tests, 0 failures/errors, 20 existing SciPy deprecation warnings; 0 release invariant errors and 140,408 warning occurrences; 300 synthetic interval cases; offline package build/install smoke checks. All 266 guarded old model/experiment files are byte-identical. Logs, source transfers, the failed preparation and event reconciliation remain under `data/validation/verified_sec_integration_20261115/`. Routine report reruns use saved ML scores, without refitting or retesting consumed finals.

## Later raw-input observation

After the validated release was completed, the independently updating raw action file gained five more rows. At 2026-11-15T04:12:05.643710+00:00, the preserved newer snapshot contains 158 pending actions relative to the archived baseline (153 first detected plus 5 later additions; no removals). These remain outside the fixed promoted release. Both observed raw versions are retained without overwriting the live source. See `data/validation/verified_sec_integration_20261115/latest_pending_raw_observation.json`. This does not change the 500 admitted current associations, 42 unresolved ticker leads, ML results or completed release checks.
<!-- current-primary-round2 -->

## 15 November2026 — primary history and review-priority audit

The latest round is documented in [current results](RESULTS.md) and [primary/history evidence](ROUND2_PRIMARY_HISTORY_20261115.md). Earlier dated sections remain historical experiment records, not current counts.

The new review-priority experiment uses a fixed SEC-only company linker and predicts disagreement with the native query publisher CIK. Its untouched final contains **345 historical records / 239 issuer families**. At the same 20-record review cost, the DEV-selected `TREE_D3_L10` finds **10 source disagreements**, versus **8** for the DEV-selected `ambiguity` rule; random selection would find 1.80 on average. This surfaces 32.3% of the 31 source disagreements within 20 checks, against 25.8% for the selected rule. The paired family-bootstrap difference is +2 records, with a descriptive 95% range of [-1.0, 9.0]. 

Average precision on assigned records is 0.373 for ML and 0.328 for the selected rule. The other registered rules find 9/20(low-confidence) and 8/20(composite). Low-confidence has higher overall AP(0.429) than ML, so the result does not establish broader ranking superiority. The review-yield interval includes zero. This measures retrospective source agreement, not primary-adjudicated legal errors, financial returns or future-market performance. Rows have unknown native security type and venue; the actual cohort covers 2003–2016. 

The selected small decision tree uses the gap between the two best company matches and two measures of name similarity. Its leaf scores are review priorities, not calibrated probabilities of legal error. The fixed linker still has 18 missing-reference candidate cases and 13 other wrong assignments; the reviewer prioritizes checks rather than repairing these links. No automatic acceptance or operational identity-model promotion follows.
