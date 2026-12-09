# Ticker Afterlife presentation audit — revision 4

17 November 2026. The existing saved deck and the local PDF, PowerPoint,
HTML presentation and speech now share the same three-slide narrative.

## Main changes

| Earlier issue | Revision 4 |
|---|---|
| The local PDF/HTML/speech were older than the saved deck | Rebuilt them from one layout/content JSON and updated the existing saved deck |
| “Full history. Free. Every day.” and “only this database” | Removed completeness/uniqueness/deployed-service promises; incomplete coverage and planned public release are visible |
| Unsupported provider YES/NO table | Removed; the talk concentrates on the working project and its measured limitations |
| Yahoo/Stooq described as current-only; SEC historical scope misstated | Removed these generalizations |
| Source agreement presented as certainty | Source evidence and unresolved conflicts remain explicit |
| Reuse/identity errors equated automatically with survivorship bias | Concrete name/ticker join problems are explained; universe selection and identifier errors remain distinct |
| Approximate S ownership handoff years | Verified lookup snapshots: Sprint in 2010 and SentinelOne in 2024; no inferred handoff dates |
| Stale 20,508 issuer figure in the saved v3 deck | 23,372 stored in-scope historical issuer IDs, labelled with the 16 November audit snapshot |
| Proposed survival models presented as the future ML plan | The actual fixed logistic-hazard pilot is presented as measured, weak and not deployed |
| A success-only chart could hide review workload | Both denominators are visible: 7 of 49 events found, 42 missed; 189 priorities include 182 non-events |
| Long, dense speech labelled “about four minutes” | 316 spoken words, with written-out numbers and a one-page speech PDF |

The narrower talk presents one measured ML study. The separate failed name/graph
experiment remains in speaker-note Q&A; its results were not suppressed or
misrepresented as part of the ticker-return test. The proposed event reader
remains future work. No research model, test cohort or canonical dataset changed.

## Structure and delivery

1. **Same ticker. Different company.** Establish the identity problem with S
   and FB/META.
2. **A ticker. A date. The evidence.** Explain the actual lookup, evidence
   pipeline, current bounded scope and local package.
3. **Can a ticker’s next life be predicted?** State the target, show the measured
   workload and failure, and close on checking identity before backtesting.

| Pace | Speech + 20 seconds of pauses |
|---|---:|
| 90 words/minute | 3:51 |
| 95 words/minute | 3:40 |
| 100 words/minute | 3:30 |

Conservatively splitting hyphenated spoken numbers gives 325 spoken units: about 3:57 at 90 words/minute plus the same 20 seconds of pauses.

These are word-count estimates, not a recorded rehearsal. The original local
speech was approximately 618 words and could exceed six minutes at a slow pace.
Optional questions are outside the core timing. Rehearse once and keep the two
slide changes brief.

## Verification

- Three slides in the PDF, editable PowerPoint and saved deck.
- One page in the speech PDF; exact core speech in PowerPoint and saved-deck
  speaker notes.
- All PDF and saved-deck slides rendered and visually inspected; speech PDF
  inspected for readability and page fit.
- Every layout box stays inside the 1280×720 slide. Font-measured text width
  and declared multiline height checks pass.
- PowerPoint reopens with python-pptx and has the expected editable text/shapes
  and speaker notes. No claim of inspection inside the PowerPoint application.
- Existing saved-deck identity and three slide IDs preserved; committed
  sequence 13 confirmed. The quantitative bar is editable vector shapes,
  not an embedded chart object.
- Old local PDF/HTML/speech preserved in
  `presentation/session7/superseded_before_revision4/`; v2/v3 content remains.

## Evidence and limits

Counts and scope: `docs/STATUS.md`, `docs/DATA_QUALITY.md`.
API examples: independently checked S/2010-06-01 and S/2024-06-03 lookups.
ML: `docs/TICKER_REASSIGNMENT_ML_PILOT.md` and its frozen artifacts; 1,883
resolved test episodes and four unresolved episodes remain distinguished in
notes. A different CIK can be a related reorganization; absent quarterly
observations do not prove a ticker was free. Snapshot and publication clocks
do not establish point-in-time availability. No profit uplift was measured.

The saved native deck, including its speech notes, was updated successfully:
https://chatgpt.com/space/page_6461a7b826a88191b8abbe878bf3e9cc .
Local download exports were created and checked. A helper attempt to save
additional separate persistent file copies stopped before transfer because
prepared upload support was unavailable to that local bridge; no successful
additional upload is claimed. The existing saved deck remains durable.
