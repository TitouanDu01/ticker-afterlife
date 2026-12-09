# Small ML matcher and graph review: measured pilot

Executed 16 November 2026.

**The registered graph pilot criterion failed: no general graph benefit was demonstrated.**

This is a fresh, fixed-method **weak-label SEC name-family** experiment. It is not independently adjudicated legal identity accuracy, a point-in-time backtest or a production change.

## Cohort and fixed methods

All 815 actual literal company-name records from 766 SEC CIKs were retained, including isolated nodes. There are 764 known exclusion-family components. After earlier training, development, test and inspected CIK/alias/family exclusions, every unordered pair was scored: **331,705 pairs**, including only **57 source-labelled positive pairs** (0.0172%). This extreme imbalance must accompany the precision figures.

There are 41 multi-name CIKs and only eight three-name groups. Exact native CIK equality supplies the reference label; known successor families are exclusion units and are not merged into truth groups. Names, not CIKs, labels, source URLs or family IDs, are supplied to the scorers. SEC current/former-name association is weaker than independently verified legal continuity.

The fuzzy-name rule remains at 0.80. The existing 11-feature logistic model remains at its saved 0.50 threshold. **No model was fitted or selected.** All-pairs enumeration provides complete pair coverage inside this bounded cohort; it says nothing about companies or aliases missing outside the cohort. The comparison is retrospective, with unavailable publication/retrieval clocks left blank.

## Direct matching before graph closure

| Method | Accepted edges | True matches | False matches | Missed matches | Precision | Recall | F1 | Average precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| rule | 648 | 19 | 629 | 38 | 2.93% | 33.33% | 0.0539 | 0.2706 |
| logistic | 2,005 | 21 | 1,984 | 36 | 1.05% | 36.84% | 0.0204 | 0.0602 |

The two scorers use their existing operational thresholds and accept different numbers of links. These rows are not an equal-coverage comparison. Pair labels, graph implications and direct review outcomes must not be conflated.

## Transitive group effects and blind withdrawal

A connected component implies every pair inside it matches. One false edge can therefore create many additional wrong implied links. Rankings are static, computed from the original graph without labels. Bridge priority is `s*(n-s)` with lower-confidence ties; combined priority is `s*(n-s)*(1-score)`, also with lower-confidence ties. Nonbridges have zero impact and fall back to confidence/opaque-ID ordering. No component-size cap is used.

Every review arm receives the same **20 edges**. The withdrawal diagnostic removes all selected edges, including any that are correct, without consulting labels. It measures a review/abstention tradeoff; it is not observed human repair or proof that automatic deletion is safe.

| Scorer | Policy | Wrong implied pairs | Correct implied pairs | Group precision | Group recall | Wrong direct links found | Correct implied links lost |
|---|---|---:|---:|---:|---:|---:|---:|
| rule | no withdrawal | 5,513 | 23 | 0.42% | 40.35% | — | 0 |
| rule | confidence | 5,407 | 23 | 0.42% | 40.35% | 20/20 | 0 |
| rule | bridge | 3,513 | 23 | 0.65% | 40.35% | 20/20 | 0 |
| rule | bridge_confidence | 3,472 | 23 | 0.66% | 40.35% | 20/20 | 0 |
| logistic | no withdrawal | 60,948 | 27 | 0.04% | 47.37% | — | 0 |
| logistic | confidence | 57,880 | 27 | 0.05% | 47.37% | 20/20 | 0 |
| logistic | bridge | 43,111 | 24 | 0.06% | 42.11% | 20/20 | 3 |
| logistic | bridge_confidence | 43,990 | 24 | 0.05% | 42.11% | 20/20 | 3 |

**rule:** 110 bridge edges; largest component 97 nodes; 44 impure components before withdrawal. Registered graph gate: **PASS**.


**logistic:** 136 bridge edges; largest component 349 nodes; 40 impure components before withdrawal. Registered graph gate: **FAIL**.

The registered gate required combined ranking to leave strictly fewer wrong implied pairs than confidence ranking, lose no more correct implied pairs, and find at least as many wrong direct edges, separately for both scorers. Ties do not pass. Neither model, threshold, queue formula nor criterion was revised after scoring.

## Interpretation

On the same new source-derived cohort, logistic regression produces 1984 false direct links versus 629 for the rule, while recovering 21 of 57 reference matches versus 19. Its precision is 1.05% and recall is 36.84%. These counts describe this small, unusually imbalanced SEC-name task; they do not establish market-wide historical accuracy.

All six review queues find 20/20 source-disagreeing direct edges, so none demonstrates better error-discovery yield. The ML graph loses three correct *implied* links under bridge-based withdrawal even though all 20 withdrawn direct edges are source-disagreeing: incorrect intermediary paths had also connected same-CIK names. Direct-edge correctness and group connectivity are different outcomes.

Historical-stock-pool membership is a derived eligibility screen, not new primary verification that every registrant is a common stock. The unchanged classifier was trained on deliberately sampled name pairs; this all-pairs deployment has a much smaller positive prevalence. The result exposes that transfer limitation without estimating how much each source of shift contributes.

The graph mechanism did not meet its predeclared joint benefit criterion. Keep the failure and per-arm tradeoffs in the project story. Do not adopt automatic graph deletion or tune these consumed cases into a claimed new result.

No primary legal group accuracy was measured. Many reference groups have only one name, and only eight groups permit a true three-node chain. A bridge can be a real rename; false cycles can survive bridge-based review. Different CIKs may be related economic businesses despite remaining different source registrants. These limitations constrain the graph conclusion.

The learned matcher is real ML; bridge cleanup is an independently written graph heuristic inspired by [GraLMatch (EDBT2025)](https://openproceedings.org/2025/conf/edbt/paper-10.pdf). This is not a reproduction of its DistilBERT training or its provider-specific grouping convention. See the [paper review](ACADEMIC_ML_RECOMMENDATIONS_20261116.md).

## Reproduction and preservation

The scoring run checked **385 frozen code, input, previous-experiment and release artifacts** before and after execution. The preparation separately guarded 359 earlier experiment/model artifacts. One score execution was completed with zero fits. A saved-score replay recalculates metrics and review queues without predicting or fitting.

Registration time: `2026-11-16T18:48:51.346370+00:00`. Completion time: `2026-11-16T18:49:49.532764+00:00`. Full hashes and source provenance are retained with the experiment.

```powershell
python scripts/evaluate_graph_pilot_20261116.py replay
python scripts/report_graph_pilot_20261116.py
```

- [Registered protocol](../data/experiments/graph_review_pilot_20261116/protocol.json)
- [Registration and artifact hashes](../data/experiments/graph_review_pilot_20261116/registered_manifest.json)
- [Input provenance/exclusion manifest](../data/experiments/graph_review_pilot_20261116/input/exclusion_manifest.json)
- [Exact metrics](../data/experiments/graph_review_pilot_20261116/output/metrics.json)
- [Review queues](../data/experiments/graph_review_pilot_20261116/output/review_queues.csv)
- [Saved pair predictions](../data/experiments/graph_review_pilot_20261116/output/pair_scores.parquet)

![Graph review tradeoffs](figures/graph_ml_pilot_20261116.png)

Full project regression: **769 tests passed**, 0 failures and 18 warnings. The focused graph/runner suite has 30 passing tests. Software checks do not establish legal-label accuracy. [Verification receipt](../data/experiments/graph_review_pilot_20261116/checks/verification.json).
