"""The cut of the graph to one side: the nodes of it, the edges that touch it, the rest marked."""

import pytest

from flowgraph.graph.side import cut_to_side

pytestmark = pytest.mark.model

ORDER = {"id": "order", "kind": "term", "side": "project"}
CUSTOMER = {"id": "customer", "kind": "term", "side": "project"}
LANDING = {"id": "landing", "kind": "term", "side": "process"}
GATE = {"id": "gate", "kind": "term", "side": "process"}
STORY = {"id": "S-0001", "kind": "story", "side": None}
TASK = {"id": "T-0001", "kind": "task", "side": None}


def test_an_edge_with_both_ends_outside_the_side_is_dropped() -> None:
    _, edges = cut_to_side([STORY, LANDING, ORDER], [("about", "S-0001", "landing")], "project")
    assert edges == []


def test_a_node_reached_only_through_an_outside_node_is_dropped() -> None:
    nodes, _ = cut_to_side(
        [ORDER, STORY, TASK],
        [("about", "S-0001", "order"), ("task", "T-0001", "S-0001")],
        "project",
    )
    assert [node["id"] for node in nodes] == ["order", "S-0001"]


def test_a_node_of_the_side_with_no_edge_stays() -> None:
    nodes, edges = cut_to_side([ORDER, CUSTOMER], [], "project")
    assert (nodes, edges) == ([ORDER, CUSTOMER], [])


def test_a_term_of_the_other_side_that_an_edge_reaches_is_kept_and_marked() -> None:
    nodes, edges = cut_to_side([ORDER, GATE], [("part-of", "order", "gate")], "project")
    assert (nodes, edges) == ([ORDER, {**GATE, "outside": True}], [("part-of", "order", "gate")])


def test_an_edge_of_a_kind_the_module_does_not_know_is_cut_by_its_ends() -> None:
    _, edges = cut_to_side(
        [ORDER, STORY, GATE],
        [("paid-by", "order", "S-0001"), ("paid-by", "S-0001", "gate")],
        "project",
    )
    assert edges == [("paid-by", "order", "S-0001")]
