"""What a knowledge line touched: its superseding lines and the started work items on its files."""

from datetime import UTC, datetime

import pytest

from flowgraph.about.touched import LineTouched, StartedOn, line_touched
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.task.model import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TWO = KnowledgeEntry(
    "S-0001", "decision", NOW, "a text", governs=["src/gate.py", "src/lane.py"], ref="S-0001#1"
)
LATER = KnowledgeEntry(
    "S-0001", "decision", NOW, "a later", governs=[], ref="S-0001#2", supersedes=["S-0001#1"]
)


def row(state: str, *outputs: str) -> WorkItemRow:
    tasks = [
        TaskRow(f"T-000{number}", "a title", output, "", "backlog")
        for number, output in enumerate(outputs, 1)
    ]
    return WorkItemRow("S-0002", "a title", state, created=NOW, tasks=tasks)


def touched(*rows: WorkItemRow) -> LineTouched:
    found = line_touched("S-0001#1", [TWO, LATER], rows)
    assert found is not None
    return found


def test_a_ref_no_entry_holds_gives_none() -> None:
    assert line_touched("S-0001#9", [TWO, LATER], []) is None


def test_a_line_superseded_by_a_later_one_has_it() -> None:
    assert touched().superseded_by == (LATER,)


def test_a_live_line_has_no_superseding_line() -> None:
    found = line_touched("S-0001#2", [TWO, LATER], [])
    assert found is not None and found.superseded_by == ()


def test_a_started_row_is_listed_with_the_file_its_task_names() -> None:
    assert touched(row("started", "changed: src/gate.py holds")).started == (
        StartedOn("S-0002", "in-progress", "a title", ("src/gate.py",)),
    )


def test_a_blocked_row_is_listed() -> None:
    assert len(touched(row("blocked", "changed: src/gate.py holds")).started) == 1


def test_a_backlog_row_is_not_listed() -> None:
    assert touched(row("backlog", "changed: src/gate.py holds")).started == ()


def test_a_completed_row_is_not_listed() -> None:
    assert touched(row("completed", "changed: src/gate.py holds")).started == ()


def test_a_started_row_naming_none_is_not_listed() -> None:
    assert touched(row("started", "changed: src/other.py holds")).started == ()


def test_every_task_of_a_row_is_read() -> None:
    found = touched(row("started", "changed: src/lane.py", "changed: src/gate.py"))
    assert found.started[0].names == ("src/gate.py", "src/lane.py")
