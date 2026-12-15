"""The parts rule_parts adds to the graph: the live lines, their files and the Tasks naming them."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.graph.rules import rule_parts
from flowgraph.store.store import STORY
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemId, WorkItemRow, parse_work_item_id

pytestmark = pytest.mark.model

NOW = datetime(2026, 1, 1, tzinfo=UTC)
GATE = "src/gate.py"


def entry(ref: str = "S-0001#1", governs: list[str] | None = None) -> KnowledgeEntry:
    """A decision under the ref that governs the files given."""
    return KnowledgeEntry("S-0001", "decision", NOW, "a rule", governs=governs or [], ref=ref)


def rows(*outputs: str) -> dict[WorkItemId, WorkItemRow]:
    """The one Story S-0001 holding a Task for each expected output given."""
    tasks = [
        TaskRow(f"T-{n:04d}", "a title", out, "", "backlog") for n, out in enumerate(outputs, 1)
    ]
    return {
        parse_work_item_id(STORY, "S-0001"): WorkItemRow(
            "S-0001", "a title", "backlog", created=NOW, tasks=tasks
        )
    }


def test_a_line_that_governs_is_a_node_of_kind_line_under_its_ref() -> None:
    nodes, _ = rule_parts([entry(governs=[GATE])], rows())
    assert nodes[0] == {
        "id": "S-0001#1",
        "kind": "line",
        "title": "a rule",
        "bucket": None,
        "side": None,
    }


def test_a_path_is_one_node_of_kind_file_for_two_lines_that_govern_it() -> None:
    entries = [entry(governs=[GATE]), entry(ref="S-0001#2", governs=[GATE])]
    nodes, _ = rule_parts(entries, rows())
    assert [node["id"] for node in nodes if node["kind"] == "file"] == [GATE]


def test_a_line_governs_each_path_it_governs() -> None:
    _, edges = rule_parts([entry(governs=[GATE])], rows())
    assert ("governs", "S-0001#1", GATE) in edges


def test_a_task_that_names_a_governed_path_names_it() -> None:
    _, edges = rule_parts([entry(governs=[GATE])], rows(f"changed: {GATE} holds it"))
    assert ("names", "T-0001", GATE) in edges


def test_a_task_that_names_nothing_gives_no_names_edge() -> None:
    _, edges = rule_parts([entry(governs=[GATE])], rows("an output"))
    assert [edge for edge in edges if edge[0] == "names"] == []


def test_an_entry_that_governs_nothing_is_a_node_noted_on_its_item_with_no_governs() -> None:
    nodes, edges = rule_parts([entry()], rows())
    assert (len(nodes), edges) == (1, [("noted on", "S-0001#1", "S-0001")])


def test_a_line_is_about_each_term_and_supersedes_each_line_it_names() -> None:
    later = KnowledgeEntry(
        "S-0001", "decision", NOW, "b", about=["gate"], ref="S-0001#2", supersedes=["S-0001#1"]
    )
    _, edges = rule_parts([entry(), later], rows())
    assert [edge for edge in edges if edge[1] == "S-0001#2"] == [
        ("noted on", "S-0001#2", "S-0001"),
        ("about", "S-0001#2", "gate"),
        ("supersedes", "S-0001#2", "S-0001#1"),
    ]


def test_a_superseded_line_has_bucket_superseded_and_governs_no_file() -> None:
    later = KnowledgeEntry("S-0001", "decision", NOW, "b", ref="S-0001#2", supersedes=["S-0001#1"])
    nodes, edges = rule_parts([entry(governs=[GATE]), later], rows())
    assert ([node["bucket"] for node in nodes], "governs" in {edge[0] for edge in edges}) == (
        ["superseded", None],
        False,
    )


def test_an_entry_with_no_ref_gives_no_node_and_no_edge() -> None:
    assert rule_parts([entry(ref="", governs=[GATE])], rows()) == ([], [])
