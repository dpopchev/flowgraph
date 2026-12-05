"""The criterion of S-0214: fgraph graph joins the live lines to the files and the Tasks.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0214: the graph holds no line, no file and no governs or names edge"
)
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
    ["note", "S-0001", "--decision", "the old rule", "--governs", "src/old.py", "--standing"],
    [
        *("note", "S-0001", "--decision", "the gate rule", "--governs", "src/gate.py"),
        *("--about", "gate", "--standing", "--supersedes", "S-0001#1"),
    ],
]
BARE = [["add", "term", "gate", "--means", "a check"], [*STORY, "--about", "gate"], TASK]
KEYS = ["id", "kind", "title", "bucket"]
ENTRY_KEYS = ["item", "kind", "noted", "text", "about", "governs"]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return Outcome(status, "".join(out), "".join(err))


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

    @XFAIL
    def test_the_live_line_is_a_node_of_kind_line(self, doc: dict[str, Any]) -> None:
        assert [node["id"] for node in doc["nodes"] if node["kind"] == "line"] == [LIVE]

    @XFAIL
    def test_the_governed_path_is_a_node_of_kind_file(self, doc: dict[str, Any]) -> None:
        assert [node["id"] for node in doc["nodes"] if node["kind"] == "file"] == ["src/gate.py"]

    @XFAIL
    def test_a_superseded_line_gives_no_node_of_it_or_its_path(self, doc: dict[str, Any]) -> None:
        held = {node["id"] for node in doc["nodes"] if node["kind"] in ("line", "file")}
        assert held == {LIVE, "src/gate.py"}

    @XFAIL
    def test_the_line_governs_the_file(self, doc: dict[str, Any]) -> None:
        edges = [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == "governs"]
        assert edges == [(LIVE, "src/gate.py")]

    @XFAIL
    def test_the_task_names_the_file(self, doc: dict[str, Any]) -> None:
        edges = [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == "names"]
        assert edges == [("T-0001", "src/gate.py")]

    @XFAIL
    def test_the_edges_lead_from_the_line_to_its_work_item(self, doc: dict[str, Any]) -> None:
        assert "S-0001" in reached(doc, LIVE)

    @XFAIL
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
