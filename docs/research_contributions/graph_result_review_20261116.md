# Independent review of the graph pilot's saved results

16 November 2026. Conclusion: **useful graph mechanics, poor matcher precision,
and the registered joint improvement criterion failed. No production adoption.**

## Verification performed

After the completion marker existed, ran the evaluator's saved-score replay.
It passed with 331,705 saved pairs and 385 guarded artifacts unchanged, without
new fitting or prediction. Independently read the saved score vectors and
recomputed direct confusion, accepted-edge graphs, component closure counts
using separate breadth-first traversal and group counters, every20-edge blind
withdrawal, and scorer-specific/joint gates. All matched saved metrics.

No frozen model, code, input or output was changed. No threshold, ranking or
candidate method was selected from these results.

## Matching quality on this cohort

The study contains 815 SEC-name nodes, 766 native-CIK reference labels, and only
57 positive pairs among331,705 unordered pairs. These are weak source-derived
name-family labels, not independently authenticated legal/security identities.

| Fixed matcher | Direct true matches | Direct false matches | Precision | Recall | False implied pairs after transitive closure |
|---|---:|---:|---:|---:|---:|
| Fuzzy rule0.8 | 19 | 629 | 2.93% | 33.33% | 5,513 |
| Existing logistic0.5 | 21 | 1,984 | 1.05% | 36.84% | 60,948 |

The ML matcher obtains only two additional true direct links while admitting
1,355 additional false direct links. Its closure has27 true pairs versus23 for
the rule, but60,948 false pairs versus5,513. The ML result is not good at these
frozen thresholds on this all-pairs stress sample. The rule's absolute precision
is also poor. This does not estimate current production error rates: candidate
blocking, prevalence and the deliberately new issuer population differ.

## What the graph priorities changed

All review queues contain20edges selected from the same initial graph for each
matcher. Every queued edge disagrees with the native-CIK reference, under every
method. Thus there is no improvement in the number of direct errors found at
the same review budget. The informative difference is graph impact.

| Matcher | Queue | False implied pairs removed by blind withdrawal | True implied pairs lost | Registered per-matcher gate |
|---|---|---:|---:|---|
| Rule | Confidence | 106 | 0 | Comparator |
| Rule | Bridge priority | 2,000 | 0 | Descriptive arm |
| Rule | Bridge×confidence | 2,041 | 0 | Pass |
| ML | Confidence | 3,068 | 0 | Comparator |
| ML | Bridge priority | 17,837 | 3 | Descriptive arm |
| ML | Bridge×confidence | 16,958 | 3 | Fail |

The rule graph's combined priority is promising within this pilot: it removes
many more wrong implications without losing a known true implied pair. The ML
graph's combined priority removes more wrong implications but loses three true
implied relations, whereas confidence-only withdrawal loses none. Its closure
recall falls27/57=47.37% to24/57=42.11%. The joint criterion required both matcher
arms to pass, so the overall criterion is **false**.

All20withdrawn edges are false direct links under the weak labels; the three
lost true relations are indirect implications, not three true direct edges
deleted. This is a graph-connectivity tradeoff and should be described precisely.

The ML graph-only bridge arm removes more wrong implications than the combined
arm at the same true-link cost. This descriptive fact does not authorize
post-result selection of the graph-only arm or replacement of the registered
criterion.

## Caveats for the project narrative

- The source-label prevalence is57/331705, about0.0172%. All-pairs expansion
  makes even a modest false-positive rate very costly. Neither model's score is
  a calibrated legal-identity probability.
- Only41CIKs have multiple names. The remaining records supply negatives but
  little positive linkage evidence. These are retrospective SEC aliases, not
  newly verified point-in-time cross-provider identity facts.
- Finding20/20false edges is not special review-yield evidence in graphs whose
  accepted links are already overwhelmingly false under the reference labels.
- The number of impure components increases after combined withdrawal:44to48
  for the rule and40to50 for ML. Large impure components can split into several
  smaller impure components while total false implied pairs fall. Say fewer
  wrong *implied pairs*, not fewer wrong *groups*.
- Queue endpoint-family reach changes from26to28 for the rule and37to33 for
  ML. The combined ML queue does not improve family coverage.
- The graphs retain all815nodes. Removing links is abstention/sensitivity, not
  a completed human-adjudicated database correction.
- No independent population accuracy, calibrated error bound, general graph
  superiority or benefit to a trading model was demonstrated.

## Fair concise conclusion for the user

The graph idea finds links with larger downstream consequences, especially in
the rule graph. The existing ML matcher performs worse than the rule on this
new all-pairs cohort, and the ML graph check loses correct implied relations.
The registered overall test fails. Preserve the result as a useful negative
experiment and keep production data unchanged. Fresh independently adjudicated
group labels are still required before any adoption claim.

Evidence: `data/experiments/graph_review_pilot_20261116/protocol.json`,
`registered_manifest.json`, `execution_completed.json`, `output/metrics.json`,
`output/pair_scores.parquet`, `output/review_queues.csv`, and saved-score replay.
