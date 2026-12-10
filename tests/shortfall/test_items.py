"""The items about no term: the Features and work items of a listed bucket with no about edge."""

import pytest

from flowgraph.graph.view import Edge, Node
from flowgraph.shortfall.items import items_about_no_term
from flowgraph.shortfall.model import Finding

pytestmark = pytest.mark.view


def node(id_: str, kind: str, bucket: str | None) -> Node:
    """A node of that id, kind and bucket, titled with its id."""
    return {"id": id_, "kind": kind, "title": f"title {id_}", "bucket": bucket}


def test_an_item_with_no_about_edge_is_found_with_its_bucket_and_title() -> None:
    assert items_about_no_term([node("S-0001", "story", "backlog")], []) == [
        Finding("S-0001", "backlog", "title S-0001")
    ]


def test_an_item_with_an_about_edge_is_not_found() -> None:
    edges: list[Edge] = [("about", "S-0001", "gate")]
    assert items_about_no_term([node("S-0001", "story", "backlog")], edges) == []


@pytest.mark.parametrize("kind", ["task", "term"])
def test_a_task_and_a_term_are_not_items(kind: str) -> None:
    assert items_about_no_term([node("X", kind, "backlog")], []) == []


def test_a_removed_item_is_left_out() -> None:
    assert items_about_no_term([node("S-0001", "story", "removed")], []) == []


def test_the_findings_are_by_the_order_of_the_buckets_then_the_id() -> None:
    nodes = [
        node("S-0003", "story", "completed"),
        node("F-0002", "feature", "backlog"),
        node("S-0001", "bug", "in-progress"),
        node("S-0002", "upkeep", "backlog"),
    ]
    assert [each.subject for each in items_about_no_term(nodes, [])] == [
        "F-0002",
        "S-0002",
        "S-0001",
        "S-0003",
    ]
