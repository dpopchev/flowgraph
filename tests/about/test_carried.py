"""The files a term carries: the files the completed work items about it changed (S-0233)."""

from datetime import UTC, datetime

import pytest

from flowgraph.about.carried import term_files
from flowgraph.about.links import CarriedFile
from flowgraph.task.model import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CHANGED = {
    "c1": ["src/a.py", "src/b.py"],
    "t1": ["src/b.py", "src/c.py"],
    "c2": ["src/a.py"],
    "c3": ["src/z.py"],
}


def row(
    id_: str, state: str, commit: str, about: list[str], tasks: list[TaskRow] | None = None
) -> WorkItemRow:
    """A work item row in that state at that commit, about those terms."""
    return WorkItemRow(id_, "a title", state, commit, created=NOW, about=about, tasks=tasks or [])


def task(commit: str) -> TaskRow:
    """A completed Task at that commit."""
    return TaskRow("T-0001", "a task", "an output", "", "completed", commit)


ROWS = [
    row("S-0001", "completed", "c1", ["gate"], [task("t1")]),
    row("S-0002", "completed", "c2", ["gate", "lane"]),
    row("S-0003", "completed", "c3", ["lane"]),
    row("S-0004", "started", "", ["gate"]),
]


def changed(commit: str) -> list[str] | None:
    """The files a commit changed, None for a commit none knows."""
    return CHANGED.get(commit)


def test_a_term_carries_the_files_of_its_completed_items_in_path_order() -> None:
    assert [each.path for each in term_files("gate", ROWS, changed)] == [
        "src/a.py",
        "src/b.py",
        "src/c.py",
    ]


def test_a_file_lists_each_item_that_changed_it_by_its_commit_or_the_commit_of_a_task() -> None:
    assert term_files("gate", ROWS, changed)[0] == CarriedFile("src/a.py", ["S-0001", "S-0002"])


def test_a_file_a_task_alone_changed_is_carried_through_its_item() -> None:
    assert term_files("gate", ROWS, changed)[2] == CarriedFile("src/c.py", ["S-0001"])


def test_an_item_that_is_not_completed_carries_nothing() -> None:
    assert "S-0004" not in [i for each in term_files("gate", ROWS, changed) for i in each.items]


def test_an_item_about_another_term_carries_nothing_to_the_term() -> None:
    assert "src/z.py" not in [each.path for each in term_files("gate", ROWS, changed)]


def test_a_term_no_item_is_about_carries_no_file() -> None:
    assert term_files("nothing", ROWS, changed) == []
