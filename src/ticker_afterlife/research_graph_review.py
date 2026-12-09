"""Small, label-blind graph diagnostics for retrospective matching research.

This is an independent implementation inspired by GraLMatch's observation that
false links can corrupt transitive groups. It is not GraLMatch's complete cleanup
algorithm and does not learn a model or mutate production identities. Callers
must supply only the equivalence edges accepted by their frozen matcher, with
issuer/security/succession relations kept separate.

Bridge impact counts *all* newly separated record pairs after removing that
single edge: it is a potential review impact, not a count of actual errors.
Ranking never receives truth labels. Metrics receive them separately and count
both false merges and false splits, without enumerating every record pair.
"""
from __future__ import annotations

from collections import Counter, deque
from math import isfinite
from typing import Iterable, Mapping


Edge = tuple[str, str, float]


def _prepare(nodes: Iterable[str], edges: Iterable[Edge]):
    node_list = list(nodes)
    if any(not isinstance(node, str) or not node for node in node_list):
        raise ValueError("Node IDs must be nonempty strings")
    if len(set(node_list)) != len(node_list):
        raise ValueError("Duplicate node IDs")
    node_list.sort()
    adjacency = {node: [] for node in node_list}
    scores = {}
    for edge in edges:
        if len(edge) != 3:
            raise ValueError("Each accepted edge must be (left, right, score)")
        left, right, score = edge
        if left not in adjacency or right not in adjacency:
            raise ValueError("Edge endpoint is absent from nodes")
        if left == right:
            raise ValueError("Self-loops are not equivalence proposals")
        key = tuple(sorted((left, right)))
        if key in scores:
            raise ValueError("Duplicate undirected edge")
        score = float(score)
        if not isfinite(score):
            raise ValueError("Edge scores must be finite")
        scores[key] = score
        adjacency[left].append(right)
        adjacency[right].append(left)
    for neighbours in adjacency.values():
        neighbours.sort()
    return node_list, adjacency, scores


def _components_and_bridges(nodes, adjacency):
    """Iterative Tarjan traversal, including isolates; O(V+E) after sorting."""
    discovery = {}
    low = {}
    subtree = {}
    parent = {}
    component_of = {}
    components = []
    bridge_sides = {}
    for root in nodes:
        if root in discovery:
            continue
        component = []
        component_index = len(components)
        discovery[root] = low[root] = len(discovery)
        subtree[root] = 1
        parent[root] = None
        component_of[root] = component_index
        component.append(root)
        stack = [(root, iter(adjacency[root]))]
        while stack:
            node, neighbours = stack[-1]
            other = next(neighbours, None)
            if other is not None:
                if other == parent[node]:
                    continue
                if other not in discovery:
                    parent[other] = node
                    discovery[other] = low[other] = len(discovery)
                    subtree[other] = 1
                    component_of[other] = component_index
                    component.append(other)
                    stack.append((other, iter(adjacency[other])))
                else:
                    low[node] = min(low[node], discovery[other])
                continue
            stack.pop()
            previous = parent[node]
            if previous is not None:
                subtree[previous] += subtree[node]
                low[previous] = min(low[previous], low[node])
                if low[node] > discovery[previous]:
                    bridge_sides[tuple(sorted((previous, node)))] = subtree[node]
        components.append(component)
    return components, component_of, bridge_sides


def _edge_betweenness(nodes, adjacency, scores):
    """Unnormalised undirected Brandes edge betweenness; O(VE), optional only."""
    centrality = dict.fromkeys(scores, 0.0)
    for source in nodes:
        predecessors = {node: [] for node in nodes}
        distance = {source: 0}
        paths = {source: 1}
        visited = []
        queue = deque([source])
        while queue:
            node = queue.popleft()
            visited.append(node)
            for other in adjacency[node]:
                if other not in distance:
                    distance[other] = distance[node] + 1
                    queue.append(other)
                if distance[other] == distance[node] + 1:
                    paths[other] = paths.get(other, 0) + paths[node]
                    predecessors[other].append(node)
        dependency = dict.fromkeys(visited, 0.0)
        for node in reversed(visited):
            for previous in predecessors[node]:
                contribution = paths[previous] / paths[node] * (1 + dependency[node])
                centrality[tuple(sorted((previous, node)))] += contribution
                dependency[previous] += contribution
    return {edge: value / 2 for edge, value in centrality.items()}


def rank_review_edges(
    nodes: Iterable[str], edges: Iterable[Edge], *, method: str = "bridge"
) -> list[dict]:
    """Return a deterministic review ordering using graph structure/scores only.

    ``bridge`` orders by descending separated-pair count, then low match score.
    ``bridge_only`` uses stable endpoint IDs as ties, ignoring match scores.
    ``bridge_confidence`` orders by bridge impact times (1 - match score), then
    low match score; its inputs must be scores in [0, 1], not logit margins.
    ``confidence`` orders only by low match score (the non-graph comparator).
    ``betweenness`` orders by descending edge betweenness, then low match score;
    this optional method costs O(VE), so is for bounded graphs.

    Non-bridge edges remain in the queue with zero separated-pair count. Values
    describe removing one edge from the original graph, not iterative removals.
    No assumption limits the number of historical records per provider.
    """
    methods = {"bridge", "bridge_only", "bridge_confidence", "confidence", "betweenness"}
    if method not in methods:
        raise ValueError(f"Unknown review method: {method}")
    node_list, adjacency, scores = _prepare(nodes, edges)
    if method == "bridge_confidence" and any(score < 0 or score > 1 for score in scores.values()):
        raise ValueError("bridge_confidence requires scores in [0, 1]")
    components, component_of, bridge_sides = _components_and_bridges(node_list, adjacency)
    centrality = _edge_betweenness(node_list, adjacency, scores) if method == "betweenness" else {}
    result = []
    for (left, right), score in sorted(scores.items()):
        size = len(components[component_of[left]])
        side = bridge_sides.get((left, right), 0)
        separated_pairs = side * (size - side)
        priority = (
            -score if method == "confidence"
            else centrality[(left, right)] if method == "betweenness"
            else separated_pairs * (1 - score) if method == "bridge_confidence"
            else separated_pairs
        )
        result.append({
            "left": left, "right": right, "score": score,
            "is_bridge": (left, right) in bridge_sides,
            "separated_pairs": separated_pairs, "component_size": size,
            "priority": priority,
            "betweenness": centrality.get((left, right)),
        })
    result.sort(key=lambda row: (
        -row["priority"],
        0 if method in {"bridge_only", "confidence"} else row["score"],
        row["left"], row["right"],
    ))
    for rank, row in enumerate(result, 1):
        row["rank"] = rank
    return result


def _pairs(size: int) -> int:
    return size * (size - 1) // 2


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def closure_metrics(
    nodes: Iterable[str], edges: Iterable[Edge], truth: Mapping[str, str | None]
) -> dict:
    """Evaluate all implied pairs among truth-labelled nodes combinatorially.

    Missing/None labels are unknown, not negative. Unknown nodes may participate
    in predicted paths but pairs involving them are excluded from confusion
    counts and reported separately. Nonempty string labels define equivalence
    groups; they are never consumed by ``rank_review_edges``. No duplicate
    labels are inferred from names, graph membership or model scores.
    """
    node_list, adjacency, scores = _prepare(nodes, edges)
    if set(truth) - set(node_list):
        raise ValueError("Truth contains node IDs outside the evaluated graph")
    if any(label is not None and (not isinstance(label, str) or not label) for label in truth.values()):
        raise ValueError("Truth labels must be nonempty strings or None")
    components, _, _ = _components_and_bridges(node_list, adjacency)
    labels = {node: truth.get(node) for node in node_list if truth.get(node) is not None}
    total_labels = Counter(labels.values())
    known = len(labels)
    total_pairs = _pairs(known)
    truth_pairs = sum(_pairs(count) for count in total_labels.values())
    predicted_pairs = true_positive = all_predicted_pairs = 0
    merged_components = pure_components = unlabelled_components = 0
    purity_numerator = 0
    label_components = Counter()
    for component in components:
        counts = Counter(labels[node] for node in component if node in labels)
        component_known = sum(counts.values())
        predicted_pairs += _pairs(component_known)
        all_predicted_pairs += _pairs(len(component))
        true_positive += sum(_pairs(count) for count in counts.values())
        merged_components += len(counts) > 1
        pure_components += len(counts) == 1
        unlabelled_components += not counts
        purity_numerator += max(counts.values(), default=0)
        label_components.update(counts.keys())
    false_positive = predicted_pairs - true_positive
    false_negative = truth_pairs - true_positive
    true_negative = total_pairs - true_positive - false_positive - false_negative
    direct_tp = direct_fp = direct_unknown = 0
    for left, right in scores:
        if left not in labels or right not in labels:
            direct_unknown += 1
        elif labels[left] == labels[right]:
            direct_tp += 1
        else:
            direct_fp += 1
    return {
        "nodes": len(node_list), "edges": len(scores),
        "known_nodes": known, "unknown_nodes": len(node_list) - known,
        "labelled_node_share": _ratio(known, len(node_list)),
        "components": len(components), "truth_groups": len(total_labels),
        "merged_components": merged_components,
        "pure_components": pure_components,
        "unlabelled_components": unlabelled_components,
        "split_truth_groups": sum(count > 1 for count in label_components.values()),
        "evaluated_pairs": total_pairs, "truth_positive_pairs": truth_pairs,
        "predicted_positive_pairs": predicted_pairs,
        "predicted_pairs_involving_unknown": all_predicted_pairs - predicted_pairs,
        "tp": true_positive, "fp": false_positive,
        "fn": false_negative, "tn": true_negative,
        "precision": _ratio(true_positive, true_positive + false_positive),
        "recall": _ratio(true_positive, true_positive + false_negative),
        "pair_precision": _ratio(true_positive, true_positive + false_positive),
        "pair_recall": _ratio(true_positive, true_positive + false_negative),
        "f1": _ratio(2 * true_positive, 2 * true_positive + false_positive + false_negative),
        "implied_pair_coverage": _ratio(predicted_pairs, total_pairs),
        "cluster_purity": _ratio(purity_numerator, known),
        "linked_known_nodes": sum(bool(adjacency[node]) for node in labels),
        "linked_known_node_share": _ratio(sum(bool(adjacency[node]) for node in labels), known),
        "direct_edge_tp": direct_tp, "direct_edge_fp": direct_fp,
        "direct_edges_unknown": direct_unknown,
        "direct_edge_precision": _ratio(direct_tp, direct_tp + direct_fp),
    }
