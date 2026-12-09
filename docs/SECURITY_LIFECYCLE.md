# Security and venue evidence

Reviewed 14 November 2026. This is a bounded worked-example layer, separate
from the main ticker-to-issuer reconstruction. It currently contains 20 dated
events, 11 bounded trading episodes and seven local security-line labels for
four issuer CIKs. These curated production facts are not an independent benchmark.

## What this fixes

Hertz kept issuer CIK `1657853` through its 2021 reorganization, but its old
common shares were canceled and distinct new shares were issued. The new layer
keeps those securities separate. It also records different meanings for the
NYSE trading suspension, OTC start, legal NYSE delisting, share cancellation,
FINRA symbol deletion, registration and Nasdaq trading start.

The Google 2014 Class C distribution demonstrates the same problem without
an issuer change: `GOOG` referred to Class A before 3 April 2014 and Class C
afterward. Class A history continues under `GOOGL`; the temporary when-issued
symbols `GOOCV` and `GOOAV` have their own documented trading meanings.

## Evidence

All URLs and factual locators are in
`data/reference/security_lifecycle.json`. The principal documents are:

- [Hertz 2021 annual report, Item 5 and reorganization notes](https://www.sec.gov/Archives/edgar/data/1657853/000165785322000012/htz-20211231.htm).
- [NYSE suspension announcement, 29 October 2020](https://s2.q4cdn.com/154085107/files/doc_news/NYSE-Announces-Decision-to-Suspend-and-Remove-Hertz-Global-Holdings-Inc.-HTZ-From-the-List-2020.pdf).
- [OCC 47774, underlying symbol and CUSIP](https://infomemo.theocc.com/infomemos?number=47774).
- [FINRA UPC 48-21, deletion time](https://www.finra.org/sites/default/files/2021-07/UPC-48-2021-HTZGQ.pdf).
- [OCC 48946, canceled shares and the new equity deliverable](https://infomemo.theocc.com/infomemos?number=48946).
- [Original Hertz release preserved as a later SEC exhibit](https://www.sec.gov/Archives/edgar/data/1657853/000110465921089858/tm2121430d1_ex99-1.htm).
- [OCC 49547, HTZZ to HTZ and new common-share CUSIP](https://infomemo.theocc.com/infomemos?number=49547).
- [Nasdaq Google distribution FAQ](https://nasdaqtrader.com/content/GOOGfaqs.pdf).

The original Hertz newsroom PDF route returned 404 during this continuation;
the SEC-hosted exhibit supplies the issuer release instead. Source inspection
used primary web document text, not a claim that original PDF bytes were cached.

## Data and public functions

`security_events.parquet` has one row per attributed document fact, preserving
event and source-publication dates, explicit intraday times, source locator,
issuer, security line, class and a CUSIP where that document provides it.
`security_episodes.parquet` contains finite date intervals with explained start
and end meanings. Both are also exported to CSV by `scripts/build_security.py`.

```python
from ticker_afterlife import security_history, assess_security, audit_security

assess_security("HTZ", "2021-04-01")
# documented_symbol_gap, scoped only to the reviewed Hertz issuer;
# the alternative documented ticker is HTZGQ.

assess_security("HTZGQ", "2021-06-30")
# transition_day: FINRA deletion is 15:52:24 America/New_York;
# share cancellation has no verified intraday timestamp.

assess_security("GOOG", "2014-04-01")  # Class A, CUSIP 38259P508
assess_security("GOOG", "2014-04-04")  # Class C, CUSIP 38259P706

security_history("HTZ", as_known_on="2021-06-30")
# Only document facts with verified publisher dates at/before the cutoff.

audited = audit_security(prices, ticker_col="ticker", date_col="date")
# ta_security_flag identifies mixed_security_lines, symbol_gap,
# transition_day, unknown_security or conflicting_security.
```

The batch audit caches unique ticker/date/CIK queries, retains the original
columns, index and row order, and raises before overwriting its reserved output
columns. It counts documented security lines within each ticker series. Thus
GOOG rows spanning the 2014 Class A/Class C transition can be flagged even when
every row has the same issuer CIK. Unresolved transition days remain separate.
The caller's date meaning is unchanged: SEC fails-to-deliver rows are settlement
observations and can print an old symbol/CUSIP after a trading change or share
cancellation. Such a row is contextual evidence, not proof of an invalid trade.

`as_known_on` filters publisher dates at daily granularity. It does not assert
that an investor or data pipeline acquired a document that day. The source
filter runs before expansion to related security lines, preventing a future
alias relation from expanding an earlier query. Source publication is unknown
for the Hertz annual report in this review and for the Nasdaq FAQ; those facts
are excluded when the filter is used. The FAQ's “as of” version date is not
substituted for first publication. The dated issuer release retains its
original publisher day, distinct from the later EDGAR-hosted exhibit.

## Bounds and limitations

GORO adds a different-issuer transition. The July17 after-close conversion of
Gold Resource public shares into Goldgroup shares is represented as
`security_conversion`, while Gold Resource survives as a subsidiary. A signed
NYSE American certificate verifies registration approval on July17. Named
exchange actions and actual venue executions establish the successor's July20
first session, separately from the main issuer resolver's legal end-of-day
contract. July31 administrative removal does not extend old-share trading.
Single reviewed July16/21 episodes deliberately leave trade-level CUSIPs blank:
the venue files have no CIK/CUSIP, although dated class disclosures are retained
in local-line metadata. The exact first-print time and original publication of
API updates remain unknown. See [primary evidence](ROUND3_GORO_ADJUDICATION.md).

The second continuation also applies the verified HTZ non-use interval to the
main issuer reconstruction: CIK 1657853 cannot occupy HTZ from 30 October 2020
through 8 November 2021. It clips exact and possible date windows after CIK
enrichment. `resolve` and `audit` therefore return unknown if no other owner
remains, while `assess_security` explains the scoped gap or transition day.
`symbol_gap_exclusions.parquet` records the applied primary sources, and the
release audit rejects candidates crossing these intervals. This does not merge
the two APIs' meanings or claim that the ticker was globally unused.

- The `local:` IDs are project labels, not permanent market identifiers.
- An unchanged CIK does not merge canceled and reissued securities.
- CUSIPs are retained as strings, not treated as company identifiers.
- A documented symbol gap concerns its reviewed issuer only. It cannot prove
  that no other security used the same ticker.
- Date-only queries return a transition-day answer around intraday changes.
  They do not turn a 15:52 deletion into an entire nontrading day.
- A review cutoff is not a delisting. Hertz's new Nasdaq example ends at
  31 December 2021 because that is the reviewed annual-report period. Google's
  examples end at the bounded FAQ timeline. Queries beyond them return unknown.
- Event-bounded intervals do not assert a trading observation on every day.
- Primary-source facts used here are production inputs and tests of semantics;
  they must not also be advertised as an independent accuracy holdout.

`security.validate_reference` and `security.validate_tables` check canonical
dates, publication clocks, attributed primary URLs, local IDs, CIK/class
consistency and nonoverlap for the same line/venue. Passing establishes internal
consistency; it does not establish exhaustive coverage or source truth.
