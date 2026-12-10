"""The criterion of S-0214: fgraph graph joins the live lines to the files and the Tasks.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

LIVE = "S-0001#2"
STORY = ["add", "story", "the title", "--given", "a", "--when", "b", "--then", "c"]
TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "changed: src/gate.py holds the gate",
]
SETUP = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    [*STORY, "--about", "gate"],
    TASK,
    [
        "note",
        "S-0001",
        "--decision",
        "the old rule",
        "--governs",
        "src/old.py",
        "--mark",
        "standing",
    ],
    [
        *("note", "S-0001", "--decision", "the gate rule", "--governs", "src/gate.py"),
        *("--about", "gate", "--mark", "standing", "--supersedes", "S-0001#1"),
    ],
]
BARE = [["add", "term", "gate", "--means", "a check"], [*STORY, "--about", "gate"], TASK]
KEYS = ["id", "kind", "title", "bucket"]
ENTRY_KEYS = ["item", "kind", "noted", "text", "about", "governs"]


def document(steps: list[list[str]], cwd: Path) -> dict[str, Any]:
    """The document fgraph graph prints on the record the steps build."""
    for argv in steps:
        fgraph(argv, cwd)
    return json.loads(fgraph(["graph"], cwd).out)


def reached(doc: dict[str, Any], start: str) -> set[str]:
    """Every id reached from start by governs, task of and names read from its file to its Task."""
    seen = {start}
    todo = [start]
    while todo:
        here = todo.pop()
        for edge in doc["edges"]:
            forward = edge["kind"] in ("governs", "task of") and edge["from"] == here
            backward = edge["kind"] == "names" and edge["to"] == here
            end = edge["from"] if backward else edge["to"]
            if (forward or backward) and end not in seen:
                seen.add(end)
                todo.append(end)
    return seen


class TestARecordWithALiveLineThatGovernsAFileAndATaskThatNamesIt:
    @pytest.fixture
    def doc(self, tmp_path: Path) -> dict[str, Any]:
        return document(SETUP, tmp_path)

    def test_each_line_is_a_node_of_kind_line(self, doc: dict[str, Any]) -> None:
        assert [node["id"] for node in doc["nodes"] if node["kind"] == "line"] == [
            "S-0001#1",
            LIVE,
        ]

    def test_the_governed_path_is_a_node_of_kind_file(self, doc: dict[str, Any]) -> None:
        assert [node["id"] for node in doc["nodes"] if node["kind"] == "file"] == ["src/gate.py"]

    def test_a_superseded_line_gives_no_node_of_its_path(self, doc: dict[str, Any]) -> None:
        files = {node["id"] for node in doc["nodes"] if node["kind"] == "file"}
        assert files == {"src/gate.py"}

    def test_the_line_governs_the_file(self, doc: dict[str, Any]) -> None:
        edges = [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == "governs"]
        assert edges == [(LIVE, "src/gate.py")]

    def test_the_task_names_the_file(self, doc: dict[str, Any]) -> None:
        edges = [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == "names"]
        assert edges == [("T-0001", "src/gate.py")]

    def test_the_edges_lead_from_the_line_to_its_work_item(self, doc: dict[str, Any]) -> None:
        assert "S-0001" in reached(doc, LIVE)

    def test_every_knowledge_entry_holds_a_ref_and_the_live_one_its_own(
        self, doc: dict[str, Any]
    ) -> None:
        assert [entry["ref"] for entry in doc["knowledge"]] == ["S-0001#1", LIVE]

    def test_every_node_holds_its_four_keys(self, doc: dict[str, Any]) -> None:
        assert [list(node)[:4] for node in doc["nodes"]] == [KEYS] * len(doc["nodes"])

    def test_a_task_node_holds_its_state(self, doc: dict[str, Any]) -> None:
        assert [node["state"] for node in doc["nodes"] if node["kind"] == "task"] == ["backlog"]

    def test_every_knowledge_entry_keeps_its_six_keys(self, doc: dict[str, Any]) -> None:
        assert [list(entry)[:6] for entry in doc["knowledge"]] == [ENTRY_KEYS] * 2


class TestARecordWithNoLineThatGoverns:
    @pytest.fixture
    def doc(self, tmp_path: Path) -> dict[str, Any]:
        return document(BARE, tmp_path)

    def test_the_graph_prints_no_node_of_kind_line_or_file(self, doc: dict[str, Any]) -> None:
        assert [node for node in doc["nodes"] if node["kind"] in ("line", "file")] == []

    def test_the_graph_prints_no_governs_or_names_edge(self, doc: dict[str, Any]) -> None:
        assert [edge for edge in doc["edges"] if edge["kind"] in ("governs", "names")] == []
