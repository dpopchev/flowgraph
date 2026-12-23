"""The ids of the Task a message ends with are cited once, in either spelling, with a warning.

The fake work tree answers uncommitted_files with a list and keeps what commit_files is given.
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.commit_task import commit_task
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    make_work_item,
    started_work_item,
    with_started_task,
    work_item_row,
)

pytestmark = pytest.mark.command

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"
SHA = "3e9ae5c"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
WARNING = "fgraph: warning: T-0001: the ids at the end of the message are put once\n"


def started_one_task() -> WorkItemState:
    """A started Story whose one Task, T-0001, is started and names src/a.py."""
    task = make_task(make_task_id(1), "a title", "changed: src/a.py", "", CREATED, "true")
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    started = started_work_item(append_task(story, task), CREATED)
    return with_started_task(started, make_task_id(1), CREATED)


STARTED = started_one_task()


def never(*_: object) -> Never:
    """A read or a step that the test never reaches."""
    raise AssertionError("the commit asks nothing here")


def holding(item: WorkItemState) -> Store:
    """The store of a record holding that Story alone."""
    return Store(
        find_work_item_rows=lambda kind: [work_item_row(item)] if kind == STORY else [],
        load_work_item=lambda _: item,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def work_tree(commit_files: Callable[[Sequence[Path], str], str]) -> WorkTree:
    """A work tree at HERE on a work item branch, with src/a.py changed and that commit_files."""
    return WorkTree(
        path=HERE,
        commit_files=commit_files,
        add_worktree=never,
        current_branch=lambda: "wi/S-0001-a",
        find_branches=never,
        find_worktree=lambda _: None,
        find_worktrees=never,
        uncommitted_files=lambda: ["src/a.py"],
    )


def committed(message: str) -> tuple[list[str], Said]:
    """The subjects the commit of T-0001 is given for that message, and what it says."""
    given: list[str] = []

    def commit_files(_: Sequence[Path], subject: str) -> str:
        given.append(subject)
        return SHA

    said = commit_task(
        "T-0001", message, holding(STARTED), RECORD, lambda _: work_tree(commit_files)
    )
    return given, said


def test_a_message_ending_in_the_ids_with_a_space_is_cited_once() -> None:
    assert committed("fix: a change (S-0001 T-0001)")[0] == ["fix: a change (S-0001, T-0001)"]


def test_a_message_ending_in_the_ids_with_a_comma_is_cited_once() -> None:
    assert committed("fix: a change (S-0001, T-0001)")[0] == ["fix: a change (S-0001, T-0001)"]


def test_a_stripped_citation_says_one_warning_line_for_the_space_spelling() -> None:
    assert committed("fix: a change (S-0001 T-0001)")[1].warning == WARNING


def test_a_stripped_citation_says_one_warning_line_for_the_comma_spelling() -> None:
    assert committed("fix: a change (S-0001, T-0001)")[1].warning == WARNING


def test_a_message_without_the_ids_is_cited_with_no_warning() -> None:
    assert committed("fix: a change")[1].warning == ""


def test_ids_of_another_task_at_the_end_are_not_stripped() -> None:
    assert committed("fix: a change (S-0002, T-0002)")[0] == [
        "fix: a change (S-0002, T-0002) (S-0001, T-0001)"
    ]
