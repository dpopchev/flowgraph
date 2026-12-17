"""The criterion of S-0347: fgraph graph holds the category of a term on its node, where it has one.

Run end to end in process on a record in a temporary directory: the term customer of the category
actor, place-order of the category activity, checkout of the category workflow, done-by of the
category relation related to place-order and customer, a process term gate related to place-order,
and the term order with no category.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

SCRIPT = (
    ("add", "term", "customer", "--means", "the one who buys"),
    ("amend", "customer", "--category", "actor"),
    ("add", "term", "place-order", "--means", "the act of buying"),
    ("amend", "place-order", "--category", "activity"),
    ("add", "term", "checkout", "--means", "the way an order is paid"),
    ("amend", "checkout", "--category", "workflow"),
    ("add", "term", "done-by", "--means", "the one who does it"),
    ("amend", "done-by", "--category", "relation"),
    ("relate", "place-order", "done-by", "customer"),
    ("add", "term", "order", "--means", "a purchase"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("relate", "gate", "done-by", "place-order"),
)
STORY = ("add", "story", "a story about orders", "--given", "G", "--when", "W", "--then", "T")
PLAIN_TEXT = """{
  "nodes": [
    {
      "id": "customer",
      "kind": "term",
      "title": "the one who buys",
      "bucket": null,
      "side": "project"
    },
    {
      "id": "order",
      "kind": "term",
      "title": "a purchase",
      "bucket": null,
      "side": "project"
    }
  ],
  "edges": [
    {
      "kind": "is a",
      "from": "order",
      "to": "customer"
    }
  ],
  "knowledge": []
}
"""


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


def nodes_of(record: Path, *argv: str) -> dict[str, dict[str, Any]]:
    """The nodes of fgraph graph, by id, with the arguments given."""
    listed: list[dict[str, Any]] = json.loads(run(record, "graph", *argv))["nodes"]
    return {str(node["id"]): node for node in listed}


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """The record of the script, every term added and related as the criterion gives."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


def test_the_node_of_a_term_of_the_category_actor_holds_that_category(record: Path) -> None:
    assert nodes_of(record)["customer"]["category"] == "actor"


def test_the_node_of_a_term_of_the_category_activity_holds_that_category(record: Path) -> None:
    assert nodes_of(record)["place-order"]["category"] == "activity"


def test_the_node_of_a_term_of_the_category_workflow_holds_that_category(record: Path) -> None:
    assert nodes_of(record)["checkout"]["category"] == "workflow"


def test_the_node_of_a_relation_holds_the_category_relation(record: Path) -> None:
    assert nodes_of(record)["done-by"]["category"] == "relation"


def test_the_node_of_a_term_with_no_category_holds_no_such_key(record: Path) -> None:
    assert "category" not in nodes_of(record)["order"]


def test_the_node_of_a_story_holds_no_such_key(record: Path) -> None:
    run(record, *STORY)
    assert "category" not in nodes_of(record)["S-0001"]


def test_the_node_of_a_feature_holds_no_such_key(record: Path) -> None:
    run(record, "add", "feature", "a shopper buys", "--criterion", "the shopper places an order")
    assert "category" not in nodes_of(record)["F-0001"]


def test_the_node_of_a_task_holds_no_such_key(record: Path) -> None:
    run(record, *STORY)
    run(record, "add", "task", "a task title", "--parent", "S-0001", "--output", "an output")
    assert "category" not in nodes_of(record)["T-0001"]


def test_the_node_of_a_knowledge_line_holds_no_such_key(record: Path) -> None:
    run(record, *STORY)
    run(record, "note", "S-0001", "--finding", "the order is a purchase")
    assert "category" not in nodes_of(record)["S-0001#1"]


def test_the_project_side_holds_the_categories_on_the_same_nodes(record: Path) -> None:
    assert nodes_of(record, "--side", "project")["place-order"]["category"] == "activity"


def test_the_process_side_holds_the_category_of_a_node_it_marks_outside(record: Path) -> None:
    assert nodes_of(record, "--side", "process")["place-order"]["category"] == "activity"


def test_a_category_is_on_its_node_before_it_is_taken_back(record: Path) -> None:
    assert nodes_of(record)["customer"]["category"] == "actor"


def test_a_category_taken_back_is_gone_from_the_node(record: Path) -> None:
    run(record, "amend", "customer", "--category", "none")
    assert "category" not in nodes_of(record)["customer"]


def test_a_record_with_no_category_prints_its_graph_as_before(tmp_path: Path) -> None:
    run(tmp_path, "add", "term", "customer", "--means", "the one who buys")
    run(tmp_path, "add", "term", "order", "--means", "a purchase")
    run(tmp_path, "relate", "order", "is-a", "customer")
    assert run(tmp_path, "graph") == PLAIN_TEXT
