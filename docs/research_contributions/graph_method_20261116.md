# Small graph-review diagnostic implementation

16 November 2026. Scope: generic software and synthetic tests only. No real
record graph was scored by this worker and no classifier or canonical identity
data was changed.

Implemented `src/ticker_afterlife/research_graph_review.py` independently from
the mathematical graph definitions. It is inspired by GraLMatch's motivation,
not a reproduction or import of its complete cleanup algorithm.

## APIs

- `rank_review_edges(nodes, edges, method=...)`: nodes are opaque nonempty
  strings; accepted undirected edges are `(left, right, score)` triples. Duplicate
  nodes/edges, missing endpoints, self-loops and nonfinite scores are rejected.
- Rankers: `confidence` uses the lowest accepted match score; `bridge` uses
  descending separated-pair impact; `bridge_confidence` uses
  `separated_pairs * (1 - score)`; `bridge_only` ignores scores on ties;
  `betweenness` is an optional, more expensive unweighted centrality diagnostic.
- Result rows include `left`, `right`, `score`, `is_bridge`, `separated_pairs`,
  `component_size`, `priority`, `betweenness`, and one-based `rank`.
- `closure_metrics(nodes, edges, truth)` receives truth separately. The ranker
  never receives it. Known labels define equivalence groups; missing or None
  labels are unknown, not negatives.

The iterative bridge traversal handles deep graphs without Python recursion.
A bridge splits its original component into sizes `s` and `n-s`; its potential
impact is `s*(n-s)` record pairs. This quantity does not count actual errors.
The static queue describes each edge's removal from the original graph. It does
not recompute rankings after each removal and imposes no per-source record cap.

Closure metrics count all known-node pairs combinatorially, including pairs not
supplied as direct candidate edges. They report TP/FP/FN/TN, pair precision and
recall, false merged components, split truth groups, cluster purity, known and
unknown node counts, predicted pairs involving unknowns, and linked-node/pair
coverage. Unknown nodes can mediate a predicted path but earn no truth credit.
An all-isolate graph therefore has perfect purity but zero positive recall,
which prevents presenting purity alone as a successful correction.

## Validation

`python -m pytest -q tests/test_research_graph_review.py`: **16 passed**.

Tests verify an incorrect bridge connecting two triangles, a real same-issuer
bridge whose removal loses correct links, unknown-node paths, deterministic
ties, input validation, empty denominators, known centrality values, a
2,500-node chain, and 30 seeded small random graphs checked against explicit
pairwise connectedness/removal oracles.

These tests validate the implementation's accounting. They do not establish
that bridge flags identify real errors or that model scores are calibrated.
Evaluation and primary/weak-label distinctions belong to the root experiment.
