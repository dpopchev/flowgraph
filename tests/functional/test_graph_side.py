"""The criterion of S-0310: fgraph graph --format json gives each term and each line node its side.

Run end to end through `run` on the files of a record in a temporary directory; no git is opened.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY = ["add", "story", "a title", *CRITERION]
LEDGER = ["add", "term", "ledger", "--means", "a record of the work done"]
SPRINT = ["add", "term", "sprint", "--means", "a stretch of work"]
PUT_ON_PROCESS = ["amend", "sprint", "--side", "process"]
PROJECT_LINE = ["note", "S-0001", "--finding", "the ledger counts lines", "--side", "project"]
PROCESS_LINE = ["note", "S-0001", "--finding", "the lane keeps a sprint", "--side", "process"]
NO_SIDE_LINE = ["note", "S-0001", "--finding", "a sprint has no side"]
RECORD = (
    LEDGER,
    SPRINT,
    PUT_ON_PROCESS,
    STORY,
    [*PROJECT_LINE, "--about", "ledger"],
    [*PROCESS_LINE, "--about", "ledger"],
    [*NO_SIDE_LINE, "--about", "sprint"],
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record with a term of the project, a term put on the side of the process, and a Story
    holding a line of the project and a line of the process about the first term, and a line
    with no side about the second."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


def graph_of(record: Path) -> dict[str, Any]:
    """The JSON document fgraph graph --format json prints for the record."""
    return json.loads(fgraph(["graph", "--format", "json"], record).out)


def sides_of(record: Path, kind: str) -> dict[str, object]:
    """The side each node of the kind holds, None where the node holds none."""
    nodes = graph_of(record)["nodes"]
    return {node["id"]: node.get("side") for node in nodes if node["kind"] == kind}


@pytest.mark.xfail(strict=True)
def test_each_term_node_holds_its_side(record: Path) -> None:
    assert sides_of(record, "term") == {"ledger": "project", "sprint": "process"}


@pytest.mark.xfail(strict=True)
def test_each_line_node_of_a_side_holds_its_side(record: Path) -> None:
    sided = {line: side for line, side in sides_of(record, "line").items() if side is not None}
    assert sided == {"S-0001#1": "project", "S-0001#2": "process"}


@pytest.mark.xfail(strict=True)
def test_the_node_of_a_line_placed_on_no_side_holds_side_null(record: Path) -> None:
    node = next(node for node in graph_of(record)["nodes"] if node["id"] == "S-0001#3")
    assert ("side" in node, node.get("side")) == (True, None)


@pytest.mark.xfail(strict=True)
def test_an_edge_from_a_process_line_to_a_project_term_joins_two_sides(record: Path) -> None:
    graph = graph_of(record)
    nodes = {node["id"]: node for node in graph["nodes"]}
    edges = [(edge["kind"], edge["from"], edge["to"]) for edge in graph["edges"]]
    crosses = nodes["S-0001#2"].get("side") != nodes["ledger"].get("side")
    assert (("about", "S-0001#2", "ledger") in edges, crosses) == (True, True)


def test_every_node_keeps_the_four_keys_it_has_today(record: Path) -> None:
    keys = {"id", "kind", "title", "bucket"}
    assert all(keys <= set(node) for node in graph_of(record)["nodes"])
