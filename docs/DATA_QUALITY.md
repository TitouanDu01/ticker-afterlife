# Release data quality

Generated: 2026-11-16T17:31:03+00:00

Result: **PASS**; 0 error occurrences, 142,435 warning occurrences.

Coverage counts describe stored evidence, not the complete US stock universe. Passing verifies internal consistency, not historical accuracy.

## Table sizes

| Table | Rows |
|---|---:|
| identity | 84,926 |
| tickers | 66,844 |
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
| warning | identity | zero_confidence_period | 137 | Zero-confidence candidates must remain uncertain in public resolution results. |
| warning | identity | filing_coverage_heuristic | 275 | Filing-coverage screening does not establish exact legal-entity or reorganization dates. |
| warning | identity | undated_identity_period | 6,010 | Undated last-ticker periods require abstention in scalar and bulk issuer resolution. |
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
| identity | symbol_list | 20,754 |
| identity | rr_symbols | 14,067 |
| identity | nasdaq_daily | 13,859 |
| identity | sec_daily | 11,633 |
| identity | tenk_item5 | 11,043 |
| identity | openfigi_last | 6,010 |
| identity | regsho | 4,665 |
| identity | nasdaq_cross | 4,010 |
| identity | cmu_2008 | 3,653 |
| identity | sec_fiche | 2,705 |
| identity | openfigi_last_observed | 2,636 |
| identity | nasd_notice | 2,624 |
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
| 1959-07-01 | 36 | 36 | 35 |
| 1960-07-01 | 36 | 36 | 35 |
| 1961-07-01 | 44 | 44 | 43 |
| 1962-07-01 | 51 | 51 | 50 |
| 1963-07-01 | 56 | 56 | 54 |
| 1964-07-01 | 66 | 66 | 64 |
| 1965-07-01 | 74 | 74 | 72 |
| 1966-07-01 | 80 | 80 | 78 |
| 1967-07-01 | 88 | 88 | 86 |
| 1968-07-01 | 101 | 101 | 99 |
| 1969-07-01 | 121 | 121 | 118 |
| 1970-07-01 | 133 | 133 | 129 |
| 1971-07-01 | 141 | 141 | 137 |
| 1972-07-01 | 150 | 150 | 146 |
| 1973-07-01 | 166 | 166 | 161 |
| 1974-07-01 | 199 | 199 | 177 |
| 1975-07-01 | 249 | 249 | 194 |
| 1976-07-01 | 276 | 276 | 206 |
| 1977-07-01 | 349 | 349 | 233 |
| 1978-07-01 | 345 | 345 | 240 |
| 1979-07-01 | 281 | 281 | 246 |
| 1980-07-01 | 579 | 579 | 461 |
| 1981-07-01 | 687 | 687 | 522 |
| 1982-07-01 | 884 | 884 | 608 |
| 1983-07-01 | 2,177 | 2,177 | 1,227 |
| 1984-07-01 | 2,792 | 2,792 | 1,558 |
| 1985-07-01 | 3,231 | 3,231 | 1,749 |
| 1986-07-01 | 3,654 | 3,654 | 2,013 |
| 1987-07-01 | 4,528 | 4,528 | 2,485 |
| 1988-07-01 | 4,876 | 4,876 | 2,744 |
| 1989-07-01 | 5,506 | 5,506 | 3,286 |
| 1990-07-01 | 5,635 | 5,635 | 3,559 |
| 1991-07-01 | 5,864 | 5,864 | 3,936 |
| 1992-07-01 | 5,994 | 5,994 | 4,350 |
| 1993-07-01 | 6,828 | 6,828 | 5,017 |
| 1994-07-01 | 10,485 | 10,485 | 6,545 |
| 1995-07-01 | 11,408 | 11,408 | 7,389 |
| 1996-07-01 | 11,808 | 11,808 | 8,692 |
| 1997-07-01 | 11,925 | 11,925 | 8,946 |
| 1998-07-01 | 12,582 | 12,582 | 9,453 |
| 1999-07-01 | 14,311 | 14,311 | 9,996 |
| 2000-07-01 | 12,122 | 12,122 | 9,949 |
| 2001-07-01 | 11,939 | 11,939 | 10,281 |
| 2002-07-01 | 11,706 | 11,706 | 10,327 |
| 2003-07-01 | 11,184 | 11,184 | 10,103 |
| 2004-07-01 | 11,600 | 11,600 | 10,515 |
| 2005-07-01 | 8,976 | 8,976 | 8,819 |
| 2006-07-01 | 8,830 | 8,830 | 8,650 |
| 2007-07-01 | 8,887 | 8,887 | 8,709 |
| 2008-07-01 | 8,845 | 8,845 | 8,651 |
| 2009-07-01 | 8,174 | 8,174 | 8,013 |
| 2010-07-01 | 8,865 | 8,865 | 8,582 |
| 2011-07-01 | 8,810 | 8,810 | 8,508 |
| 2012-07-01 | 8,845 | 8,845 | 8,512 |
| 2013-07-01 | 8,727 | 8,727 | 8,395 |
| 2014-07-01 | 8,921 | 8,921 | 8,566 |
| 2015-07-01 | 9,041 | 9,041 | 8,636 |
| 2016-07-01 | 8,978 | 8,978 | 8,535 |
| 2017-07-01 | 9,022 | 9,022 | 8,519 |
| 2018-07-01 | 9,043 | 9,043 | 8,559 |
| 2019-07-01 | 9,255 | 9,255 | 8,585 |
| 2020-07-01 | 9,439 | 9,439 | 8,689 |
| 2021-07-01 | 11,008 | 11,008 | 10,061 |
| 2022-07-01 | 12,568 | 12,568 | 11,282 |
| 2023-07-01 | 11,673 | 11,673 | 10,468 |
| 2024-07-01 | 11,069 | 11,069 | 9,599 |
| 2025-07-01 | 11,628 | 11,628 | 9,681 |
| 2026-07-01 | 15,404 | 15,404 | 13,052 |
