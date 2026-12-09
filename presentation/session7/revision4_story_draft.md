# Ticker Afterlife — revision 4 speech draft

Drafted 17 November 2026. Three slides. Spoken text only is counted below;
headings, cues and optional questions are excluded. This is a narrative draft,
not an edited or exported deck.

## Slide 1 — Same ticker. Different company.

Before training a stock model, ask one basic question: are these rows really
about the same company?

Facebook changed its ticker from FB to META in twenty twenty-two. Joining only
today's symbols can break that history.

The letter S shows the opposite problem. In our historical snapshots, it refers
to Sprint in twenty ten and SentinelOne in twenty twenty-four. A symbol can move
between businesses.

Both errors can pass through working code. A model may then learn from a broken
history or from another company's data.

Ticker Afterlife starts with this identity problem, before we choose the
learning algorithm.

## Slide 2 — A ticker. A date. The evidence.

The input is simple: a ticker and a date. The output is a dated issuer match,
with source evidence and uncertainty flags.

That makes the result checkable, even when the answer is uncertain.

I combine SEC filings, exchange notices and archived lists. The hard part is
understanding what each date means. A filing date is not necessarily a first
trading day. Conflicting evidence stays visible.

The current Nasdaq and New York Stock Exchange scope contains over twenty-three
thousand historical issuer identifiers, including delisted issuers. Coverage
remains incomplete.

The Python package and data exports work locally. A public release is planned.

The contribution is a traceable history that can help audit stock-data joins
before research or a backtest.

## Slide 3 — Can a ticker's next life be predicted?

I explored a second question with machine learning. When a ticker disappears
from our quarterly lists, will its first return show a different issuer
identifier within about two years?

I used a logistic hazard model, trained on earlier years and tested on later,
separate groups.

The test contained forty-nine observed identifier-change events. Among the top
one hundred and eighty-nine priority cases, the model found seven. One hundred
and eighty-two priorities were non-events.

Prediction remains weak. A changed identifier can also reflect a related
reorganization, so it does not prove reuse by an unrelated company.

The experiment is not deployed.

AI assisted the work; I remain responsible for understanding it.

The final question is simple: are we following the right company?

## Suggested on-slide content

1. Two small examples: `FB → META · June 2022` and `S · Sprint (2010) /
   SentinelOne (2024)`. The S dates are lookup examples, not handoff dates.
2. Large `23,372` with the unit `stored in-scope issuer IDs`, plus a compact
   ticker/date lookup and three evidence-source labels. Footnote: source
   snapshot audited 16 November; coverage incomplete; public release planned.
3. Lead with the review burden: `189 priority cases · 7 events · 182 non-events`.
   A small companion figure can show `7 found / 42 missed` out of 49 known
   events, but it must clearly state that its denominator differs from 189
   priorities. Label the target as observed first-return identifier change,
   and the conclusion as weak/not deployed. Preserve four unresolved test
   episodes in the notes rather than counting them as correct non-events.

## Timing and delivery

Use one brief pause after the first question, one while pointing to S, and one
before the false-match comparison. The final two sentences should be spoken
slowly. Budget 15–20 seconds for pauses and transitions. At 100 spoken words
per minute, a script below 350 words fits in 3:50 including 20 seconds of
pauses. Actual timing requires one rehearsal. Numbers are written as spoken
words to avoid understating the speaking burden.

## Optional questions — outside the core speech

- A later name-matching/graph experiment also failed: on 57 weak SEC-name
  reference matches, the fixed rule found 19 true matches with 629 false
  matches; fixed logistic regression found 21 with 1,984 false matches.
  This is a separate task and population, not a competing score on the
  ticker-return test. It was not adopted.
- The graph result reduces wrong implied pairs, not necessarily the count of
  impure groups. Its three lost true relations are implied paths; no true
  direct edge was withdrawn in the tested queues.
- The project does not supply historical prices, establish complete US
  coverage, replace CRSP, guarantee higher returns or claim a deployed free
  public service. Today's metadata must not be treated as historical fact.
- The proposed corporate-action classifier would be a separate experiment
  with new labels, a keyword baseline and an untouched evaluation set.

## Evidence used

- `docs/STATUS.md`: 23,372 in-scope issuer IDs, latest audit 16 November 2026.
- `docs/GRAPH_ML_PILOT_20261116.md`: 815 nodes, 766 CIKs, 331,705 pairs,
  57 weak positives; fixed rule 19 TP / 629 FP; logit 21 TP / 1,984 FP;
  joint graph criterion fails and no adoption.
- `presentation/session7/revision3_narrative.json`: verified FB/META source
  links and S/2010-06-01/S/2024-06-01 lookup examples.
- `docs/TICKER_REASSIGNMENT_ML_PILOT.md`: separate weak return-prediction pilot.
- `docs/OTHER_ML_IDEAS_20261116.md`: proposed event-classifier direction only.
