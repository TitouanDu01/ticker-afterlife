# Independent protocol review: small matcher plus graph audit

Reviewed 16 November 2026. This worker did not fit a classifier, score new
records, inspect fresh locked labels, alter production data or append the
central journal. This is a proposed protocol; the experiment owner must freeze
the actual input/code/model hashes before scoring.

## Feasibility and interpretation

The current repository already has a learned name matcher. Keep one fixed
portable logistic artifact and its existing 0.5 threshold, plus the production
fuzzy rule and its existing threshold. A graph experiment can reuse these
without another model search. Freeze the exact artifacts: latest development
success does not permit a model to be chosen after observing this experiment.

The current latest round-five test failed its joint false-positive/recall
criterion: its candidate reduced false matches while losing recall. Earlier
lexical gains on an adaptively inspected benchmark are not fresh validation.
No consumed final may choose this graph policy or certify its benefit.

The round-four strict primary manifest had seven development units/seven pairs
and seven test units/ten pairs. This is a consumed, tiny pair benchmark, not an
available fresh equivalence-labelled group benchmark. Independent legal group
labels are a feasibility gate for a new legal-identity accuracy claim.

If a fresh primary group cohort cannot be acquired within the available work,
run a new frozen native-source-CIK cohort as **weak-label retrospective graph
mechanics**. CIKs define reference groups only and must not appear in matcher
inputs, ranking features or observed-edge construction. Source agreement is
not independently adjudicated legal identity. Clearly separate this result
from descriptive inspection of already known primary examples.

## Scope and freezing

1. Nodes are actual attributed source records with unique IDs. The target is
   same legal registrant at a declared date or retrospective source association;
   choose one before scoring. An acquisition/successor relation is not an
   equivalence edge. A shared issuer does not make two share classes the same
   security. Analyse issuer and security tasks separately.
2. Include both sides of every candidate pair in the train/final family purge.
   Carry known aliases/successors into family exclusions. Declare the limits of
   the known genealogy. A shared issuer node across blocks prevents those
   blocks being independent evaluation units.
3. Freeze query eligibility, family partition, candidate blocking, record
   deduplication, model/threshold, graph construction, ranking, review budget,
   outputs, metrics and acceptance rule before label-based evaluation.
4. Count candidate misses. A classifier evaluated only on pairs produced by
   its own blocking omits the retrieval problem. Do not select blocks by whether
   they contain a model error. Same-name and same-ticker blocks are purposeful
   stress samples, not estimates of market-wide prevalence.
5. A point-in-time claim requires publication/availability-aware node and edge
   construction, including retrieval windows. If only effective/observation
   dates are known, describe retrospective reconstruction instead. Do not add
   future records to a graph and then call its result historical prediction.

## Small comparison

Build two fixed accepted-edge graphs: current rule and fixed small ML. Score
their unmodified outputs first. Within each graph compare three predeclared
review queues:

| Queue | Label-free ranking | Purpose |
|---|---|---|
| Confidence | Lowest accepted rule/ML score, then stable edge ID | Strong simple review baseline |
| Graph only | Largest bridge impact `left_size * right_size`, then stable edge ID | Measures topology without learned confidence |
| Combined | Bridge impact multiplied by `(1 - score)`, then stable edge ID | A fixed optional interaction; an index, not expected error cost |

Scores are uncalibrated and the rule score is not numerically calibrated like
the ML output. Compare queue outcomes within each graph; do not interpret
absolute combined-index magnitudes across graphs as comparable probabilities.
If a different combined formula is implemented, specify it before evaluation
and treat the above as superseded without searching final scores.

Use a common review budget, for example `B = min(20, minimum accepted edges
across eligible graphs)`. If the graph has no candidates, report infeasibility;
do not silently give another method a larger budget. Unknown labels consume
review slots and receive no verified-error credit. Report them explicitly.
Do not rank by CIK disagreement, labels, known error kind or final correctness.

Two outcomes must stay distinct:

- **Review yield:** how many independently known false accepted edges appear in
  the first B slots; how many families are covered; unknown/duplicate workload.
- **Automatic withdrawal stress:** remove every selected edge, regardless of
  its reference label, and recompute closure. Report false implied links removed,
  true links lost, precision/recall and retained coverage. Removing only known
  false links models perfect review and is an oracle upper bound, not automated
  improvement or demonstrated real human review.

Removing an edge is not guaranteed to split a cyclic component. Recompute the
graph after withdrawals. A true rename can be a bridge; graph impact does not
prove a link false. Redundant false cycles can defeat a bridges-only ranking.
Those failures are relevant results, not reasons to alter the method afterward.

## Metrics and decision

Report direct-pair confusion and connected-component closure confusion
separately. With complete reference group labels, implied true/false matches
can be counted from group intersections and component sizes. With partial
labels, evaluate only explicitly adjudicated pairs, and publish unknown counts;
unknown pairs are not correct by default. Declaring every differently named
source record a different issuer is also invalid.

For withdrawal, show accepted edge and implied-pair coverage alongside false
links. The trivial empty graph has no false positives but also no useful
matches. For review, equal budget is necessary; precision@B alone can be driven
by duplicate records from one family, so show family-level yield.

Use paired uncertainty over whole independent family/block units only if those
units are truly disjoint. Edges and implied pairs sharing nodes are not
independent trials. A global connected graph cannot be bootstrapped by sampling
individual edges while preserving the original dependence claim.

Before final scoring, state which of these questions the available labels can
answer:

- Does ML outperform the strongest fixed rule on this exact cohort?
- Does graph ranking find more known bad links than confidence at the same B?
- Does blind withdrawal reduce wrong groups without a material recall loss?

A useful strict acceptance rule is higher false-edge review yield with no less
family yield at the same budget, or fewer false closure links with true-link
recall at least its predeclared floor. The actual floor must be chosen without
test scores. No result on weak labels, synthetic inputs or a tiny reused
primary set warrants production promotion. A negative or infeasible result
still answers the user's request honestly.

## Primary method verification

[GraLMatch, EDBT2025](https://openproceedings.org/2025/conf/edbt/paper-10.pdf)
accepts pair matches from methods beyond language models. Its cleanup combines
minimum cuts and edge betweenness. Section4.2 explicitly sets the desired group
size to the number of sources only where each group has at most one record per
source, and warns that heterogeneous group sizes need another cleanup method.
Repeated historical records violate that assumption. A bridge-review diagnostic
is therefore an independently specified adaptation, not a reproduction of its
Algorithm1 or its published performance.

Local evidence consulted: `docs/RESULTS.md`, `docs/OPEN_QUESTIONS.md`,
`data/experiments/round5_precision/evaluation_protocol.json`,
`data/experiments/round4_unseen/primary_cohort/cohort_manifest.json`,
`data/experiments/contextual_issuer_pilot_v2/protocol.json`, and
`data/experiments/audit_priority_pilot_v3/protocol.json`.

## Review of the integrator's concrete pre-score design

The integrator reported a new available cohort of 815 raw SEC current/former
name records from 766 historical-stock CIKs and 764 exclusion-family components,
after whole-CIK/alias exclusions. This worker has not independently reconstructed
those counts. The proposed 815-choose-2 = 331,705 candidate pairs include 57
same-CIK name pairs. The fixed current11-feature portable model, threshold0.5,
and rule threshold0.8 will be reused without fitting.

This design is acceptable as a new **weak-label retrospective SEC-name-grouping
pilot**, provided exact source CIK equality defines positive reference labels.
Family components are purge/sampling units, not same-issuer truth. Full all-pair
evaluation eliminates a candidate-blocking omission inside this selected sample;
it does not establish completeness beyond its records.

The proposed three static queues, common20-edge budget and blind withdrawal are
adequate for a small test. Before scoring, the integrator should also freeze
ties/zero-bridge fallback, verify both accepted graphs have at least20edges,
retain all815nodes including isolates, and record bridge count and graph density.
If dense cycles eliminate useful bridges, do not add betweenness after observing
the outcome. Report the rare-positive sample composition explicitly.

The proposed gate requires combined ranking to produce fewer false closure
links than confidence-only withdrawal, lose no more true closure links, and
find at least as many false accepted edges at the same review budget. Both rule
and ML graph results must appear. This is a sensible **descriptive pilot gate**,
not statistical proof or automatic production acceptance. The project still
needs fresh primary group labels before a legal-identity improvement claim.

## Pre-freeze evaluator code review

Read `scripts/evaluate_graph_pilot_20261116.py`, its preparation script, the
new graph module and concrete protocol before any real scoring by this worker.
The evaluator passes only names to feature/scoring code and joins exact CIK
reference labels afterward. Graph rankings receive accepted edges/scores only.
Budget is shared across methods/scorers, ranking is static, all nodes including
isolates enter closure evaluation, withdrawal removes every selected edge, and
the gate requires both scorer-specific criteria to pass. Replay recomputes
metrics from saved pair scores without predicting or fitting.

Two initial issues were reported and their fixes observed before this review
closed: freeze now verifies the protocol's family-component count, and empty
review queues preserve a fixed CSV schema. A synthetic-only two-node fixture
with no accepted edges confirmed B0, a false joint gate and header-only queue
serialization. No real candidate scores or labels were inspected for this check.

One further integrity improvement was recommended to the integrator: capture
the registration-manifest digest at execution start and verify that same digest
at completion, rather than independently hashing the current manifest for the
start and end records. Existing guarded input/code/model hashes and exclusive
execution markers otherwise provide the intended once-only evidence trail.
The bridge queue uses confidence for ties, so it is topology-priority with
confidence ties, not a pure score-independent graph comparator; the concrete
protocol states this correctly.
