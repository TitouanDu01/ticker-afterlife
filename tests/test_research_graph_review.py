from itertools import combinations
import random

import pytest

from ticker_afterlife.research_graph_review import closure_metrics, rank_review_edges


def test_damaging_bridge_is_top_even_above_lower_confidence_cycle_edge():
    nodes = list("abcdef")
    edges = [("a", "b", .1), ("b", "c", .8), ("a", "c", .8),
             ("d", "e", .8), ("e", "f", .8), ("d", "f", .8),
             ("c", "d", .99)]
    ranking = rank_review_edges(nodes, edges)
    assert (ranking[0]["left"], ranking[0]["right"]) == ("c", "d")
    assert ranking[0]["separated_pairs"] == 9
    assert sum(row["is_bridge"] for row in ranking) == 1
    assert rank_review_edges(nodes, edges, method="confidence")[0]["score"] == .1
    labels = {node: "first" if node in "abc" else "second" for node in nodes}
    before = closure_metrics(nodes, edges, labels)
    after = closure_metrics(nodes, edges[:-1], labels)
    assert (before["tp"], before["fp"], before["fn"]) == (6, 9, 0)
    assert (after["tp"], after["fp"], after["fn"]) == (6, 0, 0)
    assert after["precision"] == after["recall"] == 1


def test_removing_real_rename_bridge_can_destroy_true_matches():
    nodes = list("abc")
    edges = [("a", "b", .8), ("b", "c", .9)]
    labels = dict.fromkeys(nodes, "one issuer")
    before = closure_metrics(nodes, edges, labels)
    after = closure_metrics(nodes, edges[1:], labels)
    assert before["recall"] == 1
    assert after["fn"] == 2
    assert after["split_truth_groups"] == 1
    assert after["recall"] == pytest.approx(1 / 3)


def test_deterministic_order_and_graph_only_ties_ignore_score():
    nodes = list("abcd")
    edges = [("a", "b", .9), ("b", "c", .2), ("c", "d", .8)]
    expected = rank_review_edges(nodes, edges)
    reversed_edges = [(right, left, score) for left, right, score in reversed(edges)]
    assert rank_review_edges(reversed(nodes), reversed_edges) == expected
    assert expected[0]["separated_pairs"] == 4
    assert [row["left"] for row in expected[1:]] == ["c", "a"]
    graph_only = rank_review_edges(nodes, edges, method="bridge_only")
    assert [row["left"] for row in graph_only[1:]] == ["a", "c"]


def test_unknowns_are_excluded_without_hiding_paths_through_unknown():
    nodes = ["a", "b", "c", "unknown", "isolated"]
    edges = [("a", "unknown", .8), ("unknown", "b", .8), ("b", "c", .8)]
    labels = {"a": "X", "b": "X", "c": "Y", "unknown": None}
    metrics = closure_metrics(nodes, edges, labels)
    assert metrics["known_nodes"] == 3
    assert metrics["unknown_nodes"] == 2
    assert metrics["evaluated_pairs"] == 3
    assert (metrics["tp"], metrics["fp"], metrics["fn"], metrics["tn"]) == (1, 2, 0, 0)
    assert metrics["predicted_pairs_involving_unknown"] == 3
    assert metrics["direct_edges_unknown"] == 2
    assert metrics["direct_edge_fp"] == 1


def test_isolates_and_empty_graph_denominators_are_explicit():
    empty = closure_metrics([], [], {})
    assert empty["evaluated_pairs"] == 0
    assert empty["precision"] is None
    assert empty["recall"] is None
    assert rank_review_edges([], []) == []
    metrics = closure_metrics(["a", "b", "c"], [], {"a": "X", "b": "X", "c": "Y"})
    assert (metrics["tp"], metrics["fp"], metrics["fn"], metrics["tn"]) == (0, 0, 1, 2)
    assert metrics["precision"] is None
    assert metrics["recall"] == 0
    assert metrics["cluster_purity"] == 1


def test_betweenness_known_path_values():
    rows = rank_review_edges(list("abcd"), [("a", "b", 1), ("b", "c", 1), ("c", "d", 1)], method="betweenness")
    assert rows[0]["betweenness"] == 4
    assert rows[1]["betweenness"] == rows[2]["betweenness"] == 3
    triangle = rank_review_edges(list("abc"), [("a", "b", 1), ("b", "c", 1), ("a", "c", 1)], method="betweenness")
    assert all(row["betweenness"] == 1 for row in triangle)


def test_combined_ranker_weights_impact_by_uncertainty():
    nodes = list("abcd")
    edges = [("a", "b", .2), ("b", "c", .99), ("c", "d", .8)]
    rows = rank_review_edges(nodes, edges, method="bridge_confidence")
    assert (rows[0]["left"], rows[0]["right"]) == ("a", "b")
    assert rows[0]["priority"] == pytest.approx(3 * .8)
    with pytest.raises(ValueError):
        rank_review_edges(["a", "b"], [("a", "b", 1.2)], method="bridge_confidence")


def test_non_recursive_traversal_handles_long_chain():
    nodes = [f"node{i:05d}" for i in range(2500)]
    edges = [(nodes[i], nodes[i+1], .9) for i in range(len(nodes) - 1)]
    rows = rank_review_edges(nodes, edges)
    assert len(rows) == 2499
    assert rows[0]["separated_pairs"] == 1250 ** 2
    assert all(row["is_bridge"] for row in rows)


@pytest.mark.parametrize("nodes,edges", [
    (["a", "a"], []),
    (["a", "b"], [("a", "a", 1)]),
    (["a", "b"], [("a", "c", 1)]),
    (["a", "b"], [("a", "b", 1), ("b", "a", .2)]),
    (["a", "b"], [("a", "b", float("nan"))]),
    ([1, 2], []),
])
def test_ambiguous_graph_inputs_are_rejected(nodes, edges):
    with pytest.raises(ValueError):
        rank_review_edges(nodes, edges)
    with pytest.raises(ValueError):
        closure_metrics(nodes, edges, {})


def test_truth_scope_and_ranking_method_are_validated():
    with pytest.raises(ValueError):
        closure_metrics(["a"], [], {"absent": "X"})
    with pytest.raises(ValueError):
        closure_metrics(["a"], [], {"a": ""})
    with pytest.raises(ValueError):
        rank_review_edges([], [], method="unknown")


def _brute_components(nodes, edges):
    adjacency = {node: set() for node in nodes}
    for left, right, _ in edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    component = {}
    for node in nodes:
        if node in component:
            continue
        stack = [node]
        while stack:
            other = stack.pop()
            if other in component:
                continue
            component[other] = node
            stack.extend(adjacency[other] - component.keys())
    return component


def test_combinatorial_metrics_and_bridge_impact_match_pairwise_oracle():
    rng = random.Random(8913)
    for _ in range(30):
        nodes = [str(i) for i in range(rng.randint(2, 10))]
        edges = [(left, right, rng.random()) for left, right in combinations(nodes, 2) if rng.random() < .27]
        labels = {node: rng.choice(["X", "Y", "Z", None]) for node in nodes}
        components = _brute_components(nodes, edges)
        confusion = dict.fromkeys(["tp", "fp", "fn", "tn"], 0)
        for left, right in combinations([node for node in nodes if labels[node] is not None], 2):
            predicted = components[left] == components[right]
            actual = labels[left] == labels[right]
            confusion[{(True, True): "tp", (True, False): "fp", (False, True): "fn", (False, False): "tn"}[predicted, actual]] += 1
        metrics = closure_metrics(nodes, edges, labels)
        assert {key: metrics[key] for key in confusion} == confusion
        for row in rank_review_edges(nodes, edges):
            cut_edges = [edge for edge in edges if set(edge[:2]) != {row["left"], row["right"]}]
            cut = _brute_components(nodes, cut_edges)
            separated = sum(components[left] == components[right] and cut[left] != cut[right] for left, right in combinations(nodes, 2))
            assert row["separated_pairs"] == separated
            assert row["is_bridge"] == bool(separated)
