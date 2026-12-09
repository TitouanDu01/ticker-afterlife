# Slides and speech: factual and timing audit

17 November 2026. Read-only audit of the local slides PDF, speech PDF, HTML,
revision-three narrative/manifest, and current project reports. This worker
did not inspect or edit the live native presentation, rebuild slides, fit
models, change data or append the central journal.

## Main finding

The local `presentation/Ticker_Afterlife_slides.pdf`, speech PDF and HTML are
older than the safer revision-three narrative. They should not be polished
without correcting their claims. Revision three fixes many problems but its
coverage number and status snapshot are stale.

| Current wording or implication | Problem | Safe replacement |
|---|---|---|
| Full history. Free. Every day. | Completeness, public release and operational update availability are not established | Historical ticker identities, with evidence and uncertainty |
| All NYSE + NASDAQ; complete history back to the 1970s/1980 | Stored evidence is heterogeneous and incomplete; early inventory observations are not continuous legal/trading history | A growing historical mapping focused on NYSE/Nasdaq stocks and ADRs |
| Nobody gives this for free; only this database can answer | Existing historical symbology services and free access are documented in SOURCE_REVIEW | The contribution is a transparent aggregation and audit of dated evidence |
| Yahoo/Stooq contain only today's companies | Overgeneralized provider/data coverage claim; one current-symbol request does not establish all accessible delisted history | A current-symbol-only join can attach the wrong history or miss older identifiers |
| Yahoo's S query proves survivorship bias | Ticker reassignment causes an identity-linking problem; current-survivor-only sampling causes survivorship bias | Symbol-only joins can mix issuers. Keeping only current firms creates a separate survivorship problem |
| Dead companies vanish; the test necessarily looks too good | Merged/delisted firms are not all bankrupt, and performance direction is not measured | Excluding inactive issuers can bias a backtest; financial performance impact is not measured here |
| SEC has no history before approximately 2003 | Project sources already include older SEC/EDGAR and pre-EDGAR evidence | Current SEC maps alone are not a complete historical ownership timeline |
| CRSP/Bloomberg/LSEG/Norgate/etc. YES/NO daily/history table | Different products, identifiers, access and freshness are conflated; current product assertions need individual verification | Remove the crowded comparison table; cite existing professional and public tools in notes |
| Agreement between three sources makes us sure | Sources can copy one upstream list or share retrospective metadata; dates mean different things | Preserve source-family provenance, disagreements and uncertainty |
| Keeping updates is easy; daily service is live | A workflow exists, but deployment, credentials, source failures and operational completeness are separate | Local package and exports work; an update workflow exists; permitted public release is planned |
| Own permanent identifier for each company/security | CIK identifies a registrant; a company, a security, a ticker and a venue differ | Stable local issuer links, with a separate bounded security/venue layer |
| Kaplan–Meier, Cox and random survival forest, trained before/after 2016 with C-index | These are old proposals, not the measured reassignment method | Report the implemented competing-risk logistic hazard with its actual partitions/results |
| Freed ticker, who takes it and exactly when? | Absence from a roster is not proof the symbol was legally available; the pilot predicts observed first returns at quarterly horizons | Forecast whether an absent symbol's first observed return carries a different vendor CIK within eight quarterly observations |
| 20,508 historical issuer IDs | Valid old November14 snapshot, stale for a current deck | Current November16 release has23,372 in-scope stored issuer IDs; label the unit and date |

Do not replace unverified provider assertions with new categorical assertions.
The cleanest under-four-minute solution is to remove that comparison table.

## Current counts and what they mean

Authoritative reports read: `docs/STATUS.md`, `docs/DATA_QUALITY.md`,
`docs/RESULTS.md`, `docs/TICKER_REASSIGNMENT_ML_PILOT.md`,
`docs/GRAPH_ML_PILOT_20261116.md`, and the source/ideas/question registers.

- Latest release audit: 16 November2026 at17:31UTC.
- NYSE/Nasdaq stored scope:30,985periods,25,451symbols,23,372issuer IDs.
- Broader identity table:84,926periods,66,844symbols.
- Quality audit:PASS with0error occurrences and142,435warning occurrences.
  This is internal consistency, not verified population historical accuracy.
- Curated security layer:20events and11bounded episodes. It is not complete
  PERMNO-like historical security coverage.

For a slide, choose one quantity, such as **25,451 historical symbols in scope**,
with a small November16snapshot/incomplete-coverage footnote. Do not call
23,372 issuer IDs23,372 independent operating businesses or current listings.

## Dated example checks

Read-only calls to the current `ticker_afterlife.api.resolve` reproduce:

| Symbol | Query date | Issuer returned | CIK |
|---|---|---|---|
| S | 2004-06-01 | SEARS ROEBUCK CO | 319256 |
| S | 2010-06-01 | Sprint Corporation | 101830 |
| S | 2024-06-03 | SentinelOne, Inc. | 1583708 |

These are lookup snapshots. Do not use inferred resolver period starts/ends as
exact exchange handoff dates. The Sears example carries a magazine-list start
flag; the Sprint output uses observation bounds. A status of OK does not make
every implied daily boundary legally verified.

The existing revision-three Meta example distinguishes the October2021 corporate
rename from the June9,2022 FB-to-META ticker change, citing the stored Meta
investor release and Nasdaq primary notice. Preserve that distinction if used.

## Which ML result fits the presentation?

Present **one clearly named measured experiment**, not a list of proposed models.

### Recommended for continuity with revision three

The ticker first-return pilot has a simple, honest message:

> I tested whether a missing ticker would return with a different reported
> issuer identifier. Among189priority cases, the model found7of49known events.
> Most priorities were false alerts, so prediction remains experimental.

Actual method: fixed competing-risk multinomial logistic hazard. Test has
1,883resolved episodes plus4unresolved,49different-CIK targets; top189contains
7events and182non-events. Precision3.70%, recall14.29%; ROC-AUC0.5198.
The first return with the same CIK is a competing outcome. Different CIK can
mean a related reorganization, not an unrelated company. This is a retrospective
vendor-observation task, not confirmed legal symbol reuse or bankruptcy.

A chart of7found versus42missed describes49events, not189priorities. It must
also display189priorities/182non-events so it does not hide false alerts.
Prefer a189-case split showing7target events/182other outcomes, with7/49recall
as a secondary note.

### Alternative for a latest-experiment emphasis

The November16name/graph pilot is also measured:815names,766CIKs,
331,705pairs,57weak same-CIK positives. Fixed logit finds21true direct links
and1,984false links; rule finds19and629. ML gains only2true links while adding
1,355false links. Combined graph withdrawal loses3true implied pairs and fails
the registered joint criterion. These source-derived labels are not legal truth.

If this is shown, emphasize the rejected adoption decision and the need for
dated context. Do not imply a successful accuracy gain. There is no need to
explain both experiments in a four-minute core. The other can remain in Q&A.

The corporate-event classifier is **proposed**, not trained; bankruptcy is a
feasibility study, not a completed predictor.

## Timing and organization

The old PDF speech has approximately618spoken words after removing visible
headings/cues. At110words/minute plus20seconds of pauses this is roughly
**5minutes57seconds**, not four minutes. Counts vary slightly with tokenizer
and spoken treatment of numbers; the overrun is substantial.

Revision three has approximately319spoken words and is a better starting point.
For a slow non-native delivery under four minutes, aim for roughly350–370spoken
words and around20seconds for transitions/pauses, then rehearse. At105wpm,
370words plus20seconds is about3minutes51seconds. This is an estimate, not
observed rehearsal timing.

Recommended three-slide arc:

1. **A ticker is a label, not an identity.** Show dated S examples; briefly
   explain silent join errors before modelling.
2. **Ticker + date → issuer + evidence + uncertainty.** One real lookup and
   one clearly dated coverage number. Explain sources and incomplete coverage.
3. **A working dataset, a tested ML hypothesis, an honest decision.** Show one
   measured result, deliverables and a concise final question about correct
   identities before a backtest. Keep other models/competitors in notes.

Maintain the three-slide course format documented in revision-three notes.
Use short English sentences and one key claim per visual area. Remove the
opening apology that tickers sound boring, the long feature list, and unsupported
claims of certainty, uniqueness or profit improvement.

## Integration limits

The parent agent owns native-deck inspection, the actual edits, rendering,
speech regeneration and final visual/timing checks. This audit does not certify
the geometry or state of the native presentation. No production data/model was
changed. Journal-ready public records are in the matching JSON contribution;
the parent should import them once at closeout.
