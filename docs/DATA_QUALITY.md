# Release data quality

Generated: 2026-12-09T02:18:10+00:00

Result: **PASS**; 0 error occurrences, 142,366 warning occurrences.

Coverage counts describe stored evidence, not the complete US stock universe. Passing verifies internal consistency, not historical accuracy.

## Table sizes

| Table | Rows |
|---|---:|
| identity | 85,093 |
| tickers | 66,928 |
| events | 354,661 |
| historical_evidence | 390,604 |
| quarantined_source_claims | 6,256 |
| security_events | 20 |
| security_episodes | 11 |
| symbol_gap_exclusions | 1 |

## Checks requiring attention

| Severity | Table | Check | Count | Meaning |
|---|---|---|---:|---|
| warning | security_events | unknown_publication_date | 11 | Effective dates must not substitute for unknown document publication dates. |
| warning | identity | zero_confidence_period | 159 | Zero-confidence candidates must remain uncertain in public resolution results. |
| warning | identity | filing_coverage_heuristic | 275 | Filing-coverage screening does not establish exact legal-entity or reorganization dates. |
| warning | identity | undated_identity_period | 5,919 | Undated last-ticker periods require abstention in scalar and bulk issuer resolution. |
| warning | events | unconfirmed_events | 36,536 | Events lack a verified effective date and must not pin identity boundaries. |
| warning | historical_evidence | undated_evidence | 99,320 | Undated inventory facts cannot establish a historical ticker lifetime. |
| warning | historical_evidence | quarantined_evidence_dates | 62 | Invalid raw dates were preserved separately and excluded from date filtering. |
| warning | historical_evidence | quarantined_numeric_action_dates | 82 | Publication claims are retained, but mixed numeric action-date order is unresolved; action dates must stay blank and original values remain in source quarantine. |
| warning | historical_evidence | prospective_action_before_asserted_publication | 2 | A prospectively worded schedule precedes the publisher-asserted publication date; preserve both clocks without inferring execution or correcting the source. |

## Source contribution

Counts may overlap across sources and are not independent confirmations.

| Table | Source | Rows |
|---|---|---:|
| events | tiingo | 141,677 |
| events | finra_daily_list | 91,200 |
| events | sec_forms | 67,197 |
| events | massive_delisted | 23,128 |
| events | ritter_ipos | 15,618 |
| events | change_pages | 9,910 |
| events | alpaca_actions | 3,735 |
| events | wikidata | 1,965 |
| events | nasdaq_symbol_changes | 185 |
| events | primary_historical_round2 | 44 |
| events | occ_symbol_changes | 2 |
| historical_evidence | sec_ftd | 198,478 |
| historical_evidence | csi_inventory | 56,524 |
| historical_evidence | tiingo | 50,235 |
| historical_evidence | kibot_inventory | 40,368 |
| historical_evidence | ritter_ipo | 15,618 |
| historical_evidence | canslim_inventory | 9,600 |
| historical_evidence | quarantined_wb_sec_company_tickers | 6,256 |
| historical_evidence | nasd_nms_notice | 4,893 |
| historical_evidence | wikidata | 4,205 |
| historical_evidence | wrds_sp500 | 2,794 |
| historical_evidence | fja_sp500 | 1,262 |
| historical_evidence | nyse_corpax | 367 |
| historical_evidence | occ_symbol_changes | 4 |
| identity | massive_hist | 37,530 |
| identity | symbol_list | 20,212 |
| identity | rr_symbols | 14,067 |
| identity | nasdaq_daily | 13,859 |
| identity | sec_daily | 11,633 |
| identity | tenk_item5 | 11,058 |
| identity | openfigi_last | 5,919 |
| identity | regsho | 4,665 |
| identity | prospectus_424b | 4,022 |
| identity | nasdaq_cross | 4,007 |
| identity | cmu_2008 | 3,649 |
| identity | sec_fiche | 2,681 |
| identity | openfigi_last_observed | 2,605 |
| identity | nasd_notice | 2,595 |
| identity | edgar_fts | 1,345 |
| identity | sec_verified_additions | 500 |
| identity | sec_verified_round2 | 39 |
| identity | sec_primary_round2 | 33 |
| identity | sec_primary_additions | 6 |
| identity | curated_primary | 4 |

## Identity coverage

A July 1 snapshot per year, capped at the audit date. These are stored period counts, not completeness estimates.

| Date | Periods | Tickers | Periods with CIK |
|---|---:|---:|---:|
| 1950-07-01 | 6 | 6 | 5 |
| 1951-07-01 | 10 | 10 | 9 |
| 1952-07-01 | 12 | 12 | 11 |
| 1953-07-01 | 15 | 15 | 14 |
| 1954-07-01 | 16 | 16 | 15 |
| 1955-07-01 | 17 | 17 | 16 |
| 1956-07-01 | 23 | 23 | 22 |
| 1957-07-01 | 26 | 26 | 25 |
| 1958-07-01 | 31 | 31 | 30 |
| 1959-07-01 | 35 | 35 | 34 |
| 1960-07-01 | 35 | 35 | 34 |
| 1961-07-01 | 43 | 43 | 42 |
| 1962-07-01 | 50 | 50 | 49 |
| 1963-07-01 | 55 | 55 | 53 |
| 1964-07-01 | 65 | 65 | 63 |
| 1965-07-01 | 72 | 72 | 70 |
| 1966-07-01 | 78 | 78 | 76 |
| 1967-07-01 | 86 | 86 | 84 |
| 1968-07-01 | 99 | 99 | 97 |
| 1969-07-01 | 119 | 119 | 116 |
| 1970-07-01 | 131 | 131 | 127 |
| 1971-07-01 | 139 | 139 | 135 |
| 1972-07-01 | 148 | 148 | 144 |
| 1973-07-01 | 165 | 165 | 160 |
| 1974-07-01 | 198 | 198 | 176 |
| 1975-07-01 | 247 | 247 | 192 |
| 1976-07-01 | 275 | 275 | 205 |
| 1977-07-01 | 348 | 348 | 232 |
| 1978-07-01 | 344 | 344 | 239 |
| 1979-07-01 | 281 | 281 | 246 |
| 1980-07-01 | 580 | 580 | 462 |
| 1981-07-01 | 690 | 690 | 525 |
| 1982-07-01 | 887 | 887 | 611 |
| 1983-07-01 | 2,173 | 2,173 | 1,226 |
| 1984-07-01 | 2,787 | 2,787 | 1,557 |
| 1985-07-01 | 3,226 | 3,226 | 1,749 |
| 1986-07-01 | 3,648 | 3,648 | 2,013 |
| 1987-07-01 | 4,520 | 4,520 | 2,483 |
| 1988-07-01 | 4,871 | 4,871 | 2,744 |
| 1989-07-01 | 5,496 | 5,496 | 3,281 |
| 1990-07-01 | 5,626 | 5,626 | 3,555 |
| 1991-07-01 | 5,864 | 5,864 | 3,940 |
| 1992-07-01 | 6,005 | 6,005 | 4,366 |
| 1993-07-01 | 6,838 | 6,838 | 5,038 |
| 1994-07-01 | 10,493 | 10,493 | 6,579 |
| 1995-07-01 | 11,419 | 11,419 | 7,429 |
| 1996-07-01 | 11,895 | 11,895 | 8,823 |
| 1997-07-01 | 11,925 | 11,925 | 8,994 |
| 1998-07-01 | 12,434 | 12,434 | 9,361 |
| 1999-07-01 | 14,165 | 14,165 | 9,930 |
| 2000-07-01 | 11,910 | 11,910 | 9,798 |
| 2001-07-01 | 11,701 | 11,701 | 10,104 |
| 2002-07-01 | 11,511 | 11,511 | 10,182 |
| 2003-07-01 | 11,045 | 11,045 | 9,998 |
| 2004-07-01 | 11,481 | 11,481 | 10,423 |
| 2005-07-01 | 8,936 | 8,936 | 8,781 |
| 2006-07-01 | 8,800 | 8,800 | 8,622 |
| 2007-07-01 | 8,861 | 8,861 | 8,685 |
| 2008-07-01 | 8,822 | 8,822 | 8,630 |
| 2009-07-01 | 8,157 | 8,157 | 7,998 |
| 2010-07-01 | 8,849 | 8,849 | 8,567 |
| 2011-07-01 | 8,798 | 8,798 | 8,497 |
| 2012-07-01 | 8,830 | 8,830 | 8,498 |
| 2013-07-01 | 8,714 | 8,714 | 8,383 |
| 2014-07-01 | 8,912 | 8,912 | 8,558 |
| 2015-07-01 | 9,032 | 9,032 | 8,628 |
| 2016-07-01 | 8,973 | 8,973 | 8,531 |
| 2017-07-01 | 9,016 | 9,016 | 8,513 |
| 2018-07-01 | 9,038 | 9,038 | 8,554 |
| 2019-07-01 | 9,251 | 9,251 | 8,581 |
| 2020-07-01 | 9,436 | 9,436 | 8,686 |
| 2021-07-01 | 11,005 | 11,005 | 10,058 |
| 2022-07-01 | 12,564 | 12,564 | 11,278 |
| 2023-07-01 | 11,671 | 11,671 | 10,466 |
| 2024-07-01 | 11,067 | 11,067 | 9,597 |
| 2025-07-01 | 11,627 | 11,627 | 9,680 |
| 2026-07-01 | 15,403 | 15,403 | 13,051 |
