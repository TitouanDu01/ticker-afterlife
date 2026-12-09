# Verified SEC integration — 15 November 2026

This report reads the **promoted main release**, compared with the archived pre-integration baseline. Promotion: `2026-11-15T03:56:29.470117+00:00`. It records data changes; new ML results are reported separately.

The 542 raw symbol leads produced 493 verified existing-symbol associations, seven primary-backed new symbols and 42 unresolved leads. Normalization showed that 530 raw spellings already existed. The seven new symbols comprise three common-share names, two warrants, one right and one preferred; they are not seven newly identified companies.

![Verification outcomes and documentary observation dates](figures/verified_sec_integration_20261115.png)

## Final release versus the archived baseline

| Measure | Before | Promoted release | Change |
|---|---:|---:|---:|
| Ticker × issuer periods | 70,873 | 70,880 | +7 |
| Distinct ticker summaries | 56,089 | 56,096 | +7 |
| In-scope stock periods | 26,310 | 26,318 | +8 |
| Stored events | 354,058 | 354,444 | +386 |
| Historical evidence rows | 390,578 | 390,578 | +0 |
| SEC issuer profiles | 66,948 | 66,950 | +2 |
| SEC former-name rows | 30,534 | 30,545 | +11 |
| In-scope distinct symbols | 21,130 | 21,136 | +6 |
| In-scope historical issuer IDs | 20,508 | 20,513 | +5 |

In-scope means the project's mechanically classified NYSE/Nasdaq stock/ADR periods. Historical issuer IDs are stored identity keys, not a verified census of independent firms or US-domiciled companies.

Scope totals also change when refreshed references affect classification/enrichment of existing periods. Their differences therefore cannot be equated with the three newly added common-share names or with a count of newly discovered companies.

The promoted reconstruction's internal audit is PASS, with 0 error occurrences and 140,408 warning occurrences. This checks internal consistency; source/date warnings remain documented limitations.

Profiles increased by +2 and former-name rows by +11. The preparation recorded 237 changed/new profile rows. Filing-range updates preserve the union of previous coverage and native current payload/index coverage; these ranges are not listing lifetimes.

## What changed in existing periods

Using the exact temporal key `ticker, issuer_id, valid_from, valid_to, is_active`, 70,791 old keys remain, 89 keys were added and 82 keys are absent after reconstruction. Date corrections can replace a key without adding or deleting a company.

Using `ticker, segment, issuer_id` to compare stable period anchors, 70,873 anchors remain, 7 were added and 0 were removed. 93 retained anchors changed a date window or active flag. Field-level differences and exact added/removed temporal keys are saved in `data/validation/verified_sec_integration_20261115/report_metrics.json`.

The refreshed profiles/name histories change the reference signature used by name enrichment, so existing periods were reconstructed against the updated reference data. This reapplies existing fuzzy-name and filing-coverage rules; it is distinct from fitting a new ML classifier. Name-derived CIK annotations remain weak, flagged associations; their reconstruction differences are not all independent primary corrections or new companies.

| Attribute on retained anchors | Rows changed |
|---|---:|
| `valid_from` | 36 |
| `valid_to` | 46 |
| `valid_from_min` | 38 |
| `valid_to_max` | 55 |
| `is_active` | 28 |
| `sources` | 496 |
| `n_sources` | 496 |
| `n_source_families` | 3 |
| `confidence` | 115 |
| `issuer_name` | 89 |
| `sec_type` | 108 |
| `scope` | 54 |

Source-support occurrences across periods changed from 121,674 to 122,186; publisher-family support occurrences changed from 111,181 to 111,191. These are overlapping period-support counts, not independent firms. Both new claim sources belong to the existing SEC family; repeated SEC publications do not create independent publisher votes.

**FB start corrected:** the stored first boundary moved from `2012-05-17` to `2012-05-18`. The issuer's [2012 Form 10-K](https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm), Item 5, supports 18 May 2012 as the first trading day. The offering date must not substitute for that trading date. The archived primary evidence and validated start constraint remain traceable.

## Dates and scope of the seven additions

| Symbol | Security hint | Promoted observed start | Basis |
|---|---|---|---|
| CRMN | CS | 2026-11-12 | Filing-day ticker statement; announced effect separate from execution |
| LOB.PRB | PFD | 2026-11-12 | Issuer filing observation; not first trading date |
| LOVIW | WARRANT | 2026-09-30 | Issuer filing observation; not first trading date |
| QUIT | CS | 2026-11-10 | Issuer filing observation; not first trading date |
| SCQCR | RIGHT | 2026-11-03 | Issuer filing observation; not first trading date |
| SCQCW | WARRANT | 2026-11-03 | Issuer filing observation; not first trading date |
| XGPU | CS | 2026-11-15 | Current observation only |

The graph contains nine separate filing-day points and seven current observations. It connects no points into an ownership or trading interval. XGPU remains current-only despite an earlier intended date. CRMN's announced effective date is retained as an issuer claim, without asserting an authenticated exchange first print. The primary registration observations likewise do not establish when warrants or rights first traded separately.

The 42 unresolved leads remain outside accepted claims. Five genuinely new symbols remain unresolved: ABGC, GLLD, KNRXF, KPTIQ and TORXF. A proposed IPO application, expected OTC trading, or a current ETN label cannot establish a verified common-stock listing. The 17 unknown security classes within the base verified issuer associations also remain explicitly unknown.

## Event-snapshot reconciliation and pending raw actions

Promotion preflight detected an unrelated concurrent update to `data/events/change_pages.parquet`. Its archived difference contains 153 additional action rows dated `2007-07-30` through `2016-04-21`. Their provenance was not attributed to this verification task, and the raw file was retained without restoration or overwrite.

The initial final-event export had mixed snapshots: 354,597 event rows versus 354,444 in the explicit archived event snapshot. Only the candidate event export was reconciled to the archived snapshot used by the early boundary/event index; the reconstructed identity table was unchanged by that repair. Independent reconciliation review preceded promotion.

The stored-event difference of +386 rows in the before/after table compares the earlier compiled release (354,058) with the reconciled archived-input export (354,444). It is an export-snapshot alignment, not a count of newly primary-verified events from the 542-lead SEC review.

The 153 concurrent action rows remain pending separate verification and are excluded from this promoted integration. They are a separate unit from the 42 unresolved ticker leads. The release counts above therefore describe this reconciled snapshot, not the latest contents of every live workspace event input. Snapshot details and hashes are retained in `promoted.json`, `event_snapshot_reconciliation.json` and `concurrent_event_update/manifest.json`.

The live raw-event file changed again after the reviewed archive. Its new hash is recorded in the report metrics; this report continues to describe the promoted event snapshot and does not validate the later raw change.

## Preservation and limits

All 266 archived earlier model/experiment files checked against the baseline remain byte-identical. The original complete `sec_daily` run is unchanged. Accepted evidence uses bounded partial sources, avoiding false disappearance of unreviewed symbols. The original 10,404-row SEC comparison snapshot remains immutable. Selected transfers are explicit and hashed; transferred rows cannot subsequently be claimed as untouched external-test observations, while unselected comparison rows remain reserved.

Native SEC feed/submissions agreement is same-publisher corroboration, not independent legal/security gold. Official directory names and flags support disclosed security hints, not a complete verified company scope. Passing reconstruction/quality checks verifies internal consistency; neither complete US history nor broad model superiority is established.

Verification inputs and receipts: `data/validation/sec_additions_20261115/verification_report.md`, `collection_manifest.json`, `transfer_manifest.json`, `primary_adjudication_transfer.json` and `independent_verification_checks.json`. Scientific figure and metrics are reproducible with `python scripts/report_verified_sec_integration_20261115.py` after promotion.

## Later raw-input observation

After the validated release was completed, the independently updating raw action file gained five more rows. At 2026-11-15T04:12:05.643710+00:00, the preserved newer snapshot contains 158 pending actions relative to the archived baseline (153 first detected plus 5 later additions; no removals). These remain outside the fixed promoted release. Both observed raw versions are retained without overwriting the live source. See `data/validation/verified_sec_integration_20261115/latest_pending_raw_observation.json`. This does not change the 500 admitted current associations, 42 unresolved ticker leads, ML results or completed release checks.
