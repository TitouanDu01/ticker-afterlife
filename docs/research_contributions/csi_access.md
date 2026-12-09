# CSI public metadata investigation

Recorded 12 November 2026. This is a concise public research/experiment record,
not an internal reasoning transcript. Structured companion: `csi_access.json`.

The initial dead end was an empty ordinary web extraction of the stock factsheet.
The source itself was not empty: a rendered-HTML extraction exposed the first
100 NYSE records, the 17,159-record total and the publisher's CSV link. A bounded
CSV extraction then succeeded. Following the other two official exchange links
obtained the NASDAQ+OTC and AMEX files without an account or purchase.

| Legacy vendor bucket | Raw records |
|---|---:|
| NYSE | 17,159 |
| NASDAQ, including OTC | 39,648 |
| AMEX / NYSE Mkt | 1,870 |
| Total | 58,677 |

The safe adapter retained 56,524 vendor-local records and 49,932 canonical symbols.
It quarantined 2,153 rows, mainly unsupported plus-formatted symbols, along with
six records having a foreign or non-equity current exchange scope. At collection
time, 13,605 canonical symbols were absent from the existing 64,531-symbol union.
There were 39,598 vendor-inactive flags. These are not confirmed delistings.

Two examples changed the interpretation of this source:

- CSI labels a series starting in 1993 as SITC. A primary MIAX notice dates the
  DDR-to-SITC change to 12 October 2018. Thus current symbols can be attached to
  earlier vendor history; the endpoints cannot establish ticker-use dates.
- CSI assigns a 1925 start to two Ares Acquisition Corporation II records.
  The issuer's 8-K confirms its IPO closed in April 2023. The incorrect start
  dates are valid ISO strings and in chronological order, illustrating a factual
  error that ordinary schema checks cannot catch.

CSI numbers preserve useful distinctions: DPS has separate vendor records for
Dr Pepper/7up and Dawson Production Services. They remain vendor-local IDs;
permanence and non-reuse of those IDs have not been independently established.

The implementation therefore exports **undated vendor inventory**. CIK,
first_date and last_date stay blank. Original symbols, vendor IDs, active flags,
raw coverage endpoints, extraction transport, retrieval dates and hashes remain
available. Potentially suspicious dates receive explicit review flags, without
silently replacing them with guessed dates.

Implementation: `sources/csi.py`, `scripts/backfill_csi.py`, `tests/test_csi.py`.
Nine regression tests pass, including a missing-third-roster case that proves
an existing evidence release is retained after incomplete collection.

Raw extracts and a provenance manifest are under `data/raw/continuation/csi/`;
the new attributed evidence is `data/release/csi_evidence.parquet`. No identity
periods, CIKs or events were changed by this collector. The parent controls its
integration into the broader evidence release.

Open questions: applicable bulk redistribution permission; whether CSI IDs are
permanent; source-native preferred-symbol syntax; and systematic corroboration
of date anomalies against corporate-action/IPO evidence. A promising project
extension is a historical plausibility audit that identifies logically valid but
factually contradictory dates. Its novelty and performance remain unverified.
