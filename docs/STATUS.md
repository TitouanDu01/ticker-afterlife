# Data status

Last source-update run: **2026-11-13T15:21:48+00:00**

Last audited local rebuild: **2026-11-15T05:21:50.262487+00:00**

Latest release audit: **2026-11-16T17:31:03+00:00**

| Measure | Value |
|---|---|
| Ticker x issuer periods | 84,926 |
| Distinct tickers | 66,844 |
| Tickers used by 2+ different companies | 10,952 |
| Periods open in the release | 15,895 |
| Dated events | 354,661 |
| Changes detected in this run | 22 |

## Project scope: stocks on the NYSE or the NASDAQ

| Measure | Value |
|---|---|
| Periods in scope | 30,985 |
| Tickers in scope | 25,451 |
| Issuers in scope | 23,372 |
| In-scope periods open in the release | 5,620 |
| In-scope periods starting before 1993 | 7,735 |
| Periods with unknown exchange or security type | 12,446 |
| Periods on another venue (OTC, NYSE American, Arca, Cboe) | 22,244 |
| Other securities (funds, warrants, units, preferred) | 19,251 |

## Run log

- sec_daily: 2026-11-13 stored (10414 rows)
- nasdaq_daily: 2026-11-13 stored (13248 rows)
- massive: no key, skipped
- nasdaq_symbol_changes: 5 new
- finra_daily_list: 135 new events
- FAILED sec_forms: FetchError: GET www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.20261111.idx failed: HTTP 403
- eoddata: 42 recent changes, 42 new
- tiingo: 70847 new events
- kibot: weekly inventory refresh runs on Mondays
- alpaca: no keys, skipped
- rr_symbols: 2026-11-13 stored (7232 rows)
- regsho: 0 new daily lists
- finra_shvol: traded-day runs updated
- Manual round-two local rebuild: seven primary legal handoffs, issuer-scoped HTZ exclusion, 9,995 new historical document claims; release audit passed with zero errors.
- Research pipeline rebuilt cached inputs and reran release checks; detailed logs are in data/validation.
- Verified partial SEC batch:500 current observations,9 separate filing-date observations,42 quarantined leads; full sec_daily source retained.
- Primary round2:42 leads audited,39 accepted/3 unresolved,64 filing observations+2 transition observations,45 unit labels corrected;158 pending actions audited. Full sec_daily retained.

## Discovery inventory

- Unique evidenced or observed tickers: 101,104
- Evidence-only tickers: 34,260
- Unconfirmed vendor-delisted flags: 13,754

Inventory counts do not establish exhaustive market coverage or confirmed delistings.

## Additional evidence and reviewed security examples

- SEC settlement evidence envelopes: 198,478
- Symbols in these envelopes: 42,085
- CUSIPs in these envelopes: 44,751
- Reviewed security events: 20
- Bounded security/venue episodes: 11
- Primary-verified issuer-scoped ticker exclusions: 1

Settlement observations are not trading records. Curated security examples do not constitute a complete security master or an independent benchmark.

## Historical document additions

- Attributed publication claims: 14,493
- Distinct symbols in these claims: 11,931

Mailing-list inventories and NMS status notices add discovery evidence. They do not establish CIKs, complete listing histories or trading boundaries.

## Bounded primary NYSE action sample

- Accepted action claims: 367
- Distinct symbols in these claims: 353

Effective action dates are distinct from source-update and original publication clocks. Complex symbols remain quarantined and the bounded queries do not establish complete exchange history.

## Verified SEC additions — 15 November 2026

Integrated at **2026-11-15T03:56:29.470117+00:00**. Reviewed all 542 raw-symbol leads; 530 were already known after spelling normalization. Admitted 500 current associations, including seven actual new symbols; retained 42 unresolved leads. Nine filing-date observations are separate from current retrieval dates. Old full sec_daily runs remain unchanged.

[Source integration and graph](VERIFIED_SEC_INTEGRATION_20261115.md). [Historical coverage and its limits](HISTORICAL_COVERAGE_EXPLAINED.md).

## Fresh external-exchange ML study

NYSE American/AMEX test: ML 61/65 source-CIK agreements versus 59/65 for the DEV-selected same-candidate rule. This is a new exchange cohort, not a direct improvement percentage over the earlier NYSE/Nasdaq test. Abstentions never count as issuer-correct; source agreement is not independently verified legal/security identity.

[Frozen protocol, results and graph](../data/experiments/contextual_issuer_pilot_v2/report.md).
