"""The files of src and tests the Tasks of a work item name that a started work item names too.

The rows are plain data; the store of the check holds them as the record of a repository does.
"""

from dataclasses import replace
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.development.overlap import FilesHeldError, check_files_free, shared_files
from flowgraph.store.store import Store
from flowgraph.story import STORY
from flowgraph.task import TaskRow
from flowgraph.work_item import Kind, WorkItemRow

pytestmark = pytest.mark.command

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
SHARED = ("README.md", "docs/")
LINE = (
    "S-0002 cannot start: its Tasks name src/a.py, which the Tasks of S-0001, started, name too:"
    " land S-0001 first, or name src/a.py after Read only: in a Task that does not change it"
)


def row(item: str, state: str, output: str, task_state: str = "backlog") -> WorkItemRow:
    """A work item of that state with one Task whose expected output is that text."""
    task = TaskRow("T-0001", "a task title", output, "", task_state)
    return WorkItemRow(item, "a title", state, created=CREATED, tasks=[task])


def never(*_: object) -> Never:
    """A read or a step that the check asks for in no case in which the test uses it."""
    raise AssertionError("the check asks nothing here")


def holding(rows: list[WorkItemRow]) -> Store:
    """The store of a record whose Stories are those rows."""
    return Store(
        find_work_item_rows=lambda kind: rows if kind == STORY else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def shared(other: WorkItemRow, mine: WorkItemRow) -> list[tuple[str, str]]:
    """The files the other row shares with the work item to start."""
    return shared_files([other, mine], mine, SHARED)


MINE = row("S-0002", "backlog", "changed: src/a.py")


def test_two_work_items_naming_one_file_share_it_with_the_id_of_the_started_one() -> None:
    assert shared(row("S-0001", "started", "changed: src/a.py"), MINE) == [("src/a.py", "S-0001")]


def test_a_blocked_work_item_holds_its_files_too() -> None:
    assert shared(row("S-0001", "blocked", "changed: src/a.py"), MINE) == [("src/a.py", "S-0001")]


def test_a_completed_task_of_the_other_names_none() -> None:
    other = row("S-0001", "started", "changed: src/a.py", "completed")
    assert shared(other, MINE) == []


def test_a_work_item_in_backlog_holds_none() -> None:
    assert shared(row("S-0001", "backlog", "changed: src/a.py"), MINE) == []


@pytest.mark.parametrize(
    ("folder", "file"), [("src/pkg/", "src/pkg/a.py"), ("tests/", "tests/a/test_a.py")]
)
def test_a_directory_named_with_a_slash_shares_no_file_under_it(folder: str, file: str) -> None:
    other = row("S-0001", "started", f"changed: {folder}")
    assert shared(other, row("S-0002", "backlog", f"changed: {file}")) == []


def test_a_file_of_tests_is_shared() -> None:
    other = row("S-0001", "started", "changed: tests/t.py")
    assert shared(other, row("S-0002", "backlog", "changed: tests/t.py")) == [
        ("tests/t.py", "S-0001")
    ]


def test_the_docs_named_by_both_are_not_shared() -> None:
    docs = "changed: README.md and docs/domain-model.md"
    assert shared(row("S-0001", "started", docs), row("S-0002", "backlog", docs)) == []


def test_a_file_put_out_of_bounds_is_not_named() -> None:
    other = row("S-0001", "started", "changed: src/b.py. Out of bounds: src/a.py")
    assert shared(other, MINE) == []


def test_no_file_shared_raises_nothing() -> None:
    other = row("S-0001", "started", "changed: src/b.py")
    assert check_files_free("S-0002", holding([other, MINE]), SHARED) is None


def test_a_file_shared_is_refused_with_the_line_of_the_criterion() -> None:
    other = row("S-0001", "started", "changed: src/a.py")
    with pytest.raises(FilesHeldError) as error:
        check_files_free("S-0002", holding([other, MINE]), SHARED)
    assert str(error.value) == LINE


def test_a_work_item_not_in_backlog_is_left_to_the_start() -> None:
    other = row("S-0001", "started", "changed: src/a.py")
    started = row("S-0002", "started", "changed: src/a.py")
    assert check_files_free("S-0002", holding([other, started]), SHARED) is None


@pytest.mark.parametrize("text", ["T-0001", "F-0001", "no-id"])
def test_a_text_that_is_no_work_item_id_is_left_to_the_start(text: str) -> None:
    assert check_files_free(text, holding([MINE]), SHARED) is None


def test_every_kind_is_read() -> None:
    asked: list[Kind] = []

    def rows(kind: Kind) -> list[WorkItemRow]:
        asked.append(kind)
        return []

    check_files_free("S-0002", replace(holding([]), find_work_item_rows=rows), SHARED)
    assert len(asked) == 5
