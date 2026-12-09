"""The files a term carries: the files the completed work items about it changed (S-0233)."""

from datetime import UTC, datetime

import pytest

from flowgraph.about.carried import file_terms, term_files
from flowgraph.about.links import CarriedFile, CarriedTerm, Touching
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
    assert [each.path for each in term_files("gate", ROWS, changed, None)] == [
        "src/a.py",
        "src/b.py",
        "src/c.py",
    ]


def test_a_file_lists_each_item_that_changed_it_by_its_commit_or_the_commit_of_a_task() -> None:
    assert term_files("gate", ROWS, changed, None)[0] == CarriedFile(
        "src/a.py", ["S-0001", "S-0002"]
    )


def test_a_file_a_task_alone_changed_is_carried_through_its_item() -> None:
    assert term_files("gate", ROWS, changed, None)[2] == CarriedFile("src/c.py", ["S-0001"])


def test_a_file_under_the_record_folder_is_carried_by_no_term() -> None:
    commits = {"r1": [".fgraph/items/S-0001.toml", "src/a.py"]}
    rows = [row("S-0001", "completed", "r1", ["gate"])]
    assert term_files("gate", rows, commits.get, ".fgraph/") == [
        CarriedFile("src/a.py", ["S-0001"])
    ]


def test_an_item_that_is_not_completed_carries_nothing() -> None:
    assert "S-0004" not in [
        i for each in term_files("gate", ROWS, changed, None) for i in each.items
    ]


def test_an_item_about_another_term_carries_nothing_to_the_term() -> None:
    assert "src/z.py" not in [each.path for each in term_files("gate", ROWS, changed, None)]


def test_a_term_no_item_is_about_carries_no_file() -> None:
    assert term_files("nothing", ROWS, changed, None) == []


TOUCHED = [Touching("S-0002", "c2", "a title", []), Touching("S-0001", "", "a title", [])]
ABOUT = {"S-0001": ["gate"], "S-0002": ["gate", "lane"], "S-0003": ["lane"]}


def test_a_file_carries_the_terms_of_the_items_that_touched_it_in_name_order() -> None:
    assert [each.name for each in file_terms(TOUCHED, ABOUT)] == ["gate", "lane"]


def test_a_term_lists_the_items_in_the_order_they_touched_the_file() -> None:
    assert file_terms(TOUCHED, ABOUT)[0] == CarriedTerm("gate", ["S-0002", "S-0001"])


def test_a_file_no_item_about_a_term_touched_carries_no_term() -> None:
    assert file_terms(TOUCHED, {}) == []
