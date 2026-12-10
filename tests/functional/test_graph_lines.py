"""The criterion of S-0265: fgraph graph holds a node for each line with its edges.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

STORY = ["add", "story", "the title", "--given", "a", "--when", "b", "--then", "c"]
SETUP = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "feature", "a feature", "--criterion", "a developer sees it"],
    [*STORY, "--parent", "F-0001", "--realizes", "1"],
    [
        *("note", "S-0001", "--decision", "the old rule", "--about", "gate"),
        *("--mark", "standing"),
    ],
    [
        *("note", "S-0001", "--decision", "the new rule", "--about", "gate"),
        *("--mark", "standing", "--supersedes", "S-0001#1"),
    ],
]


@pytest.fixture
def doc(tmp_path: Path) -> dict[str, Any]:
    """The document fgraph graph prints on the record SETUP builds."""
    for argv in SETUP:
        fgraph(argv, tmp_path)
    return json.loads(fgraph(["graph"], tmp_path).out)


def edges_of(doc: dict[str, Any], kind: str) -> list[tuple[str, str]]:
    """The ends of the edges of one kind."""
    return [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == kind]


def test_each_line_is_a_node_of_kind_line(doc: dict[str, Any]) -> None:
    assert [node["id"] for node in doc["nodes"] if node["kind"] == "line"] == [
        "S-0001#1",
        "S-0001#2",
    ]


def test_the_superseded_line_has_bucket_superseded_and_the_live_one_none(
    doc: dict[str, Any],
) -> None:
    lines = [(node["id"], node["bucket"]) for node in doc["nodes"] if node["kind"] == "line"]
    assert lines == [("S-0001#1", "superseded"), ("S-0001#2", None)]


def test_each_line_is_noted_on_its_item(doc: dict[str, Any]) -> None:
    assert edges_of(doc, "noted on") == [("S-0001#1", "S-0001"), ("S-0001#2", "S-0001")]


def test_each_line_is_about_its_term(doc: dict[str, Any]) -> None:
    about = [pair for pair in edges_of(doc, "about") if pair[0].startswith("S-0001#")]
    assert about == [("S-0001#1", "gate"), ("S-0001#2", "gate")]


def test_the_later_line_supersedes_the_earlier(doc: dict[str, Any]) -> None:
    assert edges_of(doc, "supersedes") == [("S-0001#2", "S-0001#1")]


def test_no_line_governs_a_file(doc: dict[str, Any]) -> None:
    assert edges_of(doc, "governs") == []
