"""The criterion of B-0228: fgraph graph leaves out an edge to a criterion its Feature lost."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

GREETING = "A user sees a greeting"
FAREWELL = "A user sees a farewell"
WHEN = ("--given", "g", "--when", "w", "--then", "t")
SETUP = (
    ["add", "feature", "A user greets", "--criterion", GREETING, "--criterion", FAREWELL],
    ["add", "story", "Say hello", "--parent", "F-0001", "--realizes", "1", *WHEN],
    ["add", "story", "Say bye", "--parent", "F-0001", "--realizes", "2", *WHEN],
)
AMEND = ["amend", "F-0001", "--criterion", GREETING]


def record_after(cwd: Path, *argvs: list[str]) -> Path:
    """The record in cwd after each command, each of which must exit 0."""
    for argv in argvs:
        assert fgraph(argv, cwd).status == 0
    return cwd


def graph_of(record: Path) -> dict[str, Any]:
    """The document of fgraph graph on the record."""
    return json.loads(fgraph(["graph"], record).out)


def realizes_from(document: dict[str, Any], story: str) -> list[dict[str, str]]:
    """The realizes edges the document holds from the work item given."""
    return [e for e in document["edges"] if e["kind"] == "realizes" and e["from"] == story]


@pytest.fixture
def removed(tmp_path: Path) -> Path:
    """The steps of the Bug: S-0002 removed, then F-0001 left with its first criterion."""
    return record_after(tmp_path, *SETUP, ["remove", "S-0002", "--reason", "not needed"], AMEND)


def lose_second_criterion(cwd: Path) -> Path:
    """Rewrite the Feature file of cwd to its first criterion only, as an older fgraph left it."""
    path = cwd / ".fgraph" / "items" / "F-0001.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(f'    "{FAREWELL}",\n', ""), encoding="utf-8")
    return cwd


@pytest.fixture
def backlog(tmp_path: Path) -> Path:
    """The record an older fgraph left: S-0002 in Backlog realizes a criterion the Feature lost."""
    return lose_second_criterion(record_after(tmp_path, *SETUP))


def test_the_edge_to_a_gone_criterion_is_left_out_once_the_story_is_removed(removed: Path) -> None:
    assert realizes_from(graph_of(removed), "S-0002") == []


def test_the_edge_to_a_gone_criterion_is_left_out_while_the_story_is_backlog(backlog: Path) -> None:
    """The record is one an older fgraph left: its Feature file is rewritten to one criterion
    after the Backlog Story realized the second."""
    assert realizes_from(graph_of(backlog), "S-0002") == []


def test_every_end_of_every_edge_is_a_node(removed: Path) -> None:
    document = graph_of(removed)
    ids = {node["id"] for node in document["nodes"]}
    ends = {end for edge in document["edges"] for end in (edge["from"], edge["to"])}
    assert ends - ids == set()


def test_a_criterion_held_keeps_its_node_and_its_edge(removed: Path) -> None:
    document = graph_of(removed)
    ids = [node["id"] for node in document["nodes"]]
    edge = {"kind": "realizes", "from": "S-0001", "to": "F-0001:1"}
    assert (ids.count("F-0001:1"), edge in document["edges"]) == (1, True)
