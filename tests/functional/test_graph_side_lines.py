"""The knowledge lines in the graph of one side: a line of each side, one with none, a file."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FILE = "src/pay.py"
RECORD = (
    ["add", "term", "order", "--means", "what a customer buys"],
    ["add", "story", "a title", *CRITERION, "--about", "order"],
    [
        *("note", "S-0001", "--decision", "an order is paid once", "--about", "order"),
        *("--governs", FILE, "--side", "project"),
    ],
    ["note", "S-0001", "--finding", "the gate is slow", "--side", "process"],
    ["note", "S-0001", "--finding", "a line with no side"],
)
PROJECT_LINE, PROCESS_LINE, NO_SIDE_LINE = "S-0001#1", "S-0001#2", "S-0001#3"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record: a Story about order, a line of each side, a line with none, a file governed."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def graph_of(record: Path, *more: str) -> dict[str, Any]:
    """The document of fgraph graph with the arguments given."""
    return json.loads(fgraph(["graph", *more], record).out)


def line_nodes(document: dict[str, Any]) -> dict[str, Any]:
    """The nodes of kind line of the document, by id, each with its mark outside or None."""
    return {n["id"]: n.get("outside") for n in document["nodes"] if n["kind"] == "line"}


def listed(document: dict[str, Any]) -> list[str]:
    """The refs of the knowledge list of the document."""
    return [line["ref"] for line in document["knowledge"]]


def test_the_project_holds_its_line_alone_in_nodes_and_in_the_list(record: Path) -> None:
    document = graph_of(record, "--side", "project")
    assert (line_nodes(document), listed(document)) == (
        {PROJECT_LINE: None},
        [PROJECT_LINE],
    )


def test_the_project_keeps_the_file_its_line_governs_marked_outside(record: Path) -> None:
    nodes = graph_of(record, "--side", "project")["nodes"]
    assert [n.get("outside") for n in nodes if n["id"] == FILE] == [True]


def test_the_process_holds_its_line_and_the_line_with_no_side(record: Path) -> None:
    document = graph_of(record, "--side", "process")
    assert (line_nodes(document), listed(document)) == (
        {PROCESS_LINE: None, NO_SIDE_LINE: None, PROJECT_LINE: True},
        [PROCESS_LINE, NO_SIDE_LINE],
    )


def test_no_side_holds_the_three_lines_with_no_mark(record: Path) -> None:
    document = graph_of(record)
    assert (line_nodes(document), listed(document)) == (
        {PROJECT_LINE: None, PROCESS_LINE: None, NO_SIDE_LINE: None},
        [PROJECT_LINE, PROCESS_LINE, NO_SIDE_LINE],
    )
