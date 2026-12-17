"""The criterion of S-0343: fgraph graph --side prints the graph of one side, its links kept."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "term", "order", "--means", "what a customer buys"],
    ["add", "term", "landing", "--means", "a work item merged"],
    ["add", "story", "a title", *CRITERION, "--about", "order"],
)

# The whole text fgraph graph printed on this record before the side was added.
WHOLE = """{
  "nodes": [
    {
      "id": "S-0001",
      "kind": "story",
      "title": "a title",
      "bucket": "backlog"
    },
    {
      "id": "landing",
      "kind": "term",
      "title": "a work item merged",
      "bucket": null,
      "side": "process"
    },
    {
      "id": "order",
      "kind": "term",
      "title": "what a customer buys",
      "bucket": null,
      "side": "project"
    }
  ],
  "edges": [
    {
      "kind": "about",
      "from": "S-0001",
      "to": "order"
    }
  ],
  "knowledge": []
}
"""


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record: order of the project, landing of the process, and a Story about order."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def graph_of(record: Path, *more: str) -> dict[str, Any]:
    """The document of fgraph graph with the arguments given."""
    return json.loads(fgraph(["graph", *more], record).out)


def test_the_project_holds_its_terms_and_no_term_of_the_process(record: Path) -> None:
    ids = [
        node["id"]
        for node in graph_of(record, "--side", "project")["nodes"]
        if "outside" not in node
    ]
    assert ids == ["order"]


def test_the_edge_from_the_story_to_order_is_kept_and_the_story_is_outside(record: Path) -> None:
    document = graph_of(record, "--side", "project")
    assert document["edges"] == [{"kind": "about", "from": "S-0001", "to": "order"}]
    assert [n["id"] for n in document["nodes"] if n.get("outside")] == ["S-0001"]


def test_the_process_marks_order_outside(record: Path) -> None:
    nodes = graph_of(record, "--side", "process")["nodes"]
    assert {n["id"]: n.get("outside") for n in nodes} == {
        "S-0001": None,
        "landing": None,
        "order": True,
    }


def test_the_document_names_its_side_last(record: Path) -> None:
    assert list(graph_of(record, "--side", "process"))[-1:] == ["side"]


def test_no_side_prints_the_whole_text_it_printed_before(record: Path) -> None:
    assert fgraph(["graph"], record).out == WHOLE


def test_a_side_that_is_none_is_refused_naming_the_two(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    capfd.readouterr()
    status = fgraph(["graph", "--side", "code"], record).status
    assert (status, capfd.readouterr().err.splitlines()[-1]) == (
        2,
        "fgraph graph: error: argument --side: invalid choice: 'code' "
        "(choose from 'project', 'process')",
    )
