# Continued investigation — 14 November 2026

This records the first continuation milestone. The later historical-source,
adjudication and raw-feature results are in
[the latest continuation review](ROUND3_CONTINUATION_REVIEW.md); current counts
are generated in [STATUS](STATUS.md) and [DATA_QUALITY](DATA_QUALITY.md).

The continuation expanded the database, corrected uncertainty and installation
failures, introduced a separate security/venue layer, and reran the complete
name-matching experiment. Raw source evidence, negative results and corrections
remain in the append-only research journal.

## Final rebuilt database

| Measure | Result |
|---|---:|
| Reconstructed ticker/issuer periods | 70,874 |
| Symbols with reconstructed periods | 56,089 |
| NYSE/Nasdaq stock periods | 26,302 |
| Discovery symbols, including weaker evidence | 94,705 |
| Evidence-only symbols | 38,616 |
| Historical evidence records | 375,718 |
| Dated event export | 352,861 |
| Reviewed security events / bounded episodes | 15 / 9 |
| Named sources / publisher buckets | 30 / 17 |

Periods and symbols are not company counts. Publisher buckets are not proven
independent sources. The event export was refreshed from stored inputs; the FTD
collector adds no issuer-boundary events. Stored runs, events and canonical
references were fingerprinted, with no input file modified after the core rebuild
started. Passing the release gate establishes internal consistency, not historical
truth or exhaustive US stock coverage.

## Actual source expansion

Twenty official SEC FTD ZIPs totaling 48,160,169 bytes were retained and hashed.
Nineteen accepted archives supply **2,245,343 daily settlement observations**,
compacted into **198,478 attributed evidence records**, covering 42,085 symbols
and 44,751 CUSIPs. Coverage is a bounded selection of 2004–2006 quarters and
2014/2020/2021/2026 samples, not continuous history. One archive remains
quarantined: its labelled 2004Q1 content contains 2,826 April 1 records.

The old discovery export was stale. Existing inputs alone rebuilt 83,418 to
87,366 symbols; the new FTD evidence then adds **7,339** to reach 94,705.
Comparisons against the old export or only the historical-evidence table use
different denominators. None measures new companies.

Independent raw-line checks found a parser defect: second-half files can include
the 15th. The guard now permits that boundary without rewriting actual dates.
Settlement records can also retain old symbols after a trading-symbol change or
share cancellation. They remain sparse attributed observations, with no inferred
CIK, continuous listing span or trading boundary. See [source review](SOURCE_REVIEW.md).

## Issuer identity and security identity

The existing issuer timeline is complemented by **five local security lines**
for Hertz and Google. Fifteen sourced events and nine bounded episodes separate
cancellation, issuance, trading, registration, venue and publication dates.
Unknown publication time stays unknown. Publication filtering does not substitute
an effective date for information availability.

A direct example demonstrates the need: GOOG on 1 and 4 April 2014 has the same
issuer CIK 1288776. The security layer distinguishes Class A / CUSIP 38259P508
from Class C / CUSIP 38259P706 and flags the combined series. Hertz old/new
common shares likewise remain separate despite issuer continuity.

`security_history`, `assess_security` and `audit_security` are public APIs.
The batch audit preserves input columns, row order and duplicate indexes and
caches repeated queries. A real 124-row settlement stress sample produced
70 unknown-security, 39 ok, 9 mixed-line, 5 transition-day and 1 scoped-gap rows.
These are context diagnostics, not measured error rates or invalid trades.
The worked examples are curated production facts, not an independent benchmark
or a complete security master. See [security documentation](SECURITY_LIFECYCLE.md).

![Reviewed security episodes and settlement observations](figures/security_lifecycle.png)

## Correctness and portability fixes

The scalar resolver already abstained on undated last-ticker claims while the
bulk audit falsely returned ordinary success. Both now abstain: 6,010 affected
period-start checks change to uncertain. Zero/missing confidence and overlapping
candidates remain distinct from verified certainty. Missing scalar/candidate
metadata now serializes as JSON null.

Installed wheels use an explicit `TICKER_AFTERLIFE_HOME` or a user data directory,
never an installation ancestor. A validated security-reference JSON is released
alongside the Parquet tables. The canonical version-controlled reference takes
precedence, and an invalid canonical reference fails instead of silently falling
back to older facts. An offline wheel was built and installed outside the checkout;
issuer and all three security APIs passed using only restored release data.
The tested wheel is in `dist/deep-review-20261114/`.

## ML experiment and honest abstention

All **20,604 sampled weak-label pairs** were scored once across **15 splits**.
Both endpoint issuers are absent from each pair's training set. The existing
fixed-threshold F1 results remain approximately 0.8993 for the rule, 0.9368 for
logistic regression and 0.9411 for boosting on this benchmark.

Seven rejection margins were fixed before viewing outcomes. Logistic accepted
error against weak labels falls from 5.10% at full coverage to 1.43% at 79.33%
coverage with margin 0.45. Positive coverage at that point is 77.05%; reducing
coverage can preferentially reject one class. No margin was selected or deployed
from these test outcomes. Scores are not calibrated identity probabilities.

Only 13 same-ticker/different-CIK cases are available; boosting makes 7 mistakes
there at its ordinary threshold. High aggregate scores do not settle legal
reorganizations or security changes. The review queue prioritizes these cases and
model disagreements without using observed error outcomes to rank them.
Detailed tables and reproducible held-out predictions are in [results](RESULTS.md).

![Held-out rejection diagnostics](figures/name_model_risk_coverage.png)

## Validation and remaining limits

- **371 tests passed**, with three existing dependency deprecation warnings.
- Full issuer reconstruction completed; refreshed discovery/source reports agree.
- Release audit: **0 invariant errors**, with 140,322 warning occurrences retained.
- Warnings include 6,010 undated identity periods, 275 filing-window heuristic
  periods, 216 zero-confidence candidates, 34,430 unconfirmed events, 99,320
  undated evidence records, 62 quarantined-date records and 9 security events
  with unknown publication dates. These categories can overlap.
- Official ZIP hashes, current source-input fingerprints, held-out predictions,
  the installed-wheel smoke test and final validation summary are retained.
- Eight academic references are documented with explicit implementation limits;
  seven full PDF reading copies were acquired and hashed. One author-PDF download
  returned HTTP502 and remains recorded as unavailable in this run.
- The hosted GitHub Actions workflow remains untested. Current directory/index
  probes succeeded; an old failed-run log is not proof of a permanent data gap.

Pre-EDGAR history, security coverage, legal reorganization adjudication and
confidence calibration remain incomplete. Neither sparse FTD observations nor
passing tests establish a survivor-bias-free market universe or investment returns.
[Method definitions and academic foundations](METHOD.md), [current status](STATUS.md),
[quality details](DATA_QUALITY.md) and [open questions](OPEN_QUESTIONS.md) retain these
limits. The previous continuation report is archived in the audit cache; the
research journal preserves the earlier findings and later corrections.
