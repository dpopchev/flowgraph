"""Which lines governing a path a Task names a line noted after the start supersedes."""

from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import Superseded, superseded_since
from flowgraph.task.model import TaskRow

pytestmark = pytest.mark.view

STARTED = datetime(2026, 1, 2, 9, 0, tzinfo=UTC)
LATER = STARTED + timedelta(days=1)
TASKS = [TaskRow("T-0001", "a title", "changed: src/gate.py holds", "", "backlog")]


def line(ref: str, *governs: str) -> KnowledgeEntry:
    return KnowledgeEntry("S-0001", "decision", STARTED, "a text", governs=list(governs), ref=ref)


def superseding(noted: datetime, *supersedes: str) -> KnowledgeEntry:
    return KnowledgeEntry(
        "S-0001",
        "decision",
        noted,
        "a text",
        governs=["src/gate.py"],
        ref="S-0001#9",
        supersedes=list(supersedes),
    )


def test_a_line_noted_after_the_start_gives_the_line_it_supersedes() -> None:
    entries = [line("S-0001#1", "src/gate.py"), superseding(LATER, "S-0001#1")]
    assert superseded_since(entries, TASKS, STARTED) == [Superseded("S-0001#1", "S-0001#9", LATER)]


def test_a_line_noted_before_the_start_gives_none() -> None:
    entries = [
        line("S-0001#1", "src/gate.py"),
        superseding(STARTED - timedelta(days=1), "S-0001#1"),
    ]
    assert superseded_since(entries, TASKS, STARTED) == []


def test_a_line_noted_in_the_same_second_as_the_start_gives_none() -> None:
    entries = [line("S-0001#1", "src/gate.py"), superseding(STARTED, "S-0001#1")]
    assert superseded_since(entries, TASKS, STARTED) == []


def test_a_line_that_governs_another_path_gives_none() -> None:
    entries = [line("S-0001#1", "src/other.py"), superseding(LATER, "S-0001#1")]
    assert superseded_since(entries, TASKS, STARTED) == []


def test_no_start_gives_none() -> None:
    entries = [line("S-0001#1", "src/gate.py"), superseding(LATER, "S-0001#1")]
    assert superseded_since(entries, TASKS, None) == []


def test_a_ref_no_entry_holds_gives_none() -> None:
    assert superseded_since([superseding(LATER, "S-0001#7")], TASKS, STARTED) == []


def test_two_refs_superseded_by_one_line_give_two_in_the_order_of_its_supersedes() -> None:
    entries = [
        line("S-0001#1", "src/gate.py"),
        line("S-0001#2", "src/gate.py"),
        superseding(LATER, "S-0001#2", "S-0001#1"),
    ]
    assert [each.old for each in superseded_since(entries, TASKS, STARTED)] == [
        "S-0001#2",
        "S-0001#1",
    ]
