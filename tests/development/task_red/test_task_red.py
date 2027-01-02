"""The red proof of a Task at its complete (B-0047): its check run at the parent of its first work.

The first work commit is the first of the history whose subject cites the Task, else the commit
given; the check runs in its parent, checked out apart, and a RedFirst check that exits 0 there
is refused.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.development.commit import WorkTree
from flowgraph.development.task_check import TaskCheckError
from flowgraph.development.task_red import check_task_red, first_work_commit
from flowgraph.record import Config, make_config
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import Task, make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    make_work_item,
    started_work_item,
    with_started_task,
    work_item_row,
)

pytestmark = pytest.mark.model

WHERE = Path("/src/project.worktrees/S-0001-a-story")
BEFORE = Path("/before")
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = make_config("[development]\nenabled = true\n")
OFF = make_config("")
CITED = "(S-0001, T-0001)"
# The commit the complete is given: a sha, as the complete takes one; the history is canned.
AT = "c3c3c3c"
HISTORY = [
    ("a1", "chore: start T-0001 of S-0001 in the record"),
    ("b2", "feat: x (S-0001, T-0001)"),
    ("c3", "feat: y (S-0001, T-0001)"),
]
REFUSED = (
    r'^T-0001 cannot complete: its check "make test" exits 0 before its first work commit b2 '
    r"-- nothing is written; if it is a guard, fgraph amend T-0001 --guard --deviation TEXT$"
)
FELL_BACK = REFUSED.replace("b2", AT)


def started_with(task: Task) -> WorkItemState:
    """A started Story holding the Task, started."""
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    return with_started_task(started_work_item(append_task(story, task), CREATED), task.id, CREATED)


STARTED = started_with(make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test"))
GUARDED = started_with(
    make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test", guard=True)
)
UNCHECKED = started_with(make_task(make_task_id(1), "a task", "an output", "", CREATED))


def never(*_: object) -> Never:
    """A step the red proof never asks for."""
    raise AssertionError("the red proof reads the history and checks one commit out alone")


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


def work_tree(history: list[tuple[str, str]], checked: list[tuple[str, str]]) -> WorkTree:
    """A work tree whose history is given; each (parent, commit) it checks out is kept."""

    @contextmanager
    def checked_out_with_tests(parent: str, commit: str, paths: Sequence[str]) -> Iterator[Path]:
        checked.append((parent, commit))
        yield BEFORE

    return WorkTree(
        path=WHERE,
        commit_files=never,
        add_worktree=never,
        current_branch=never,
        find_branches=lambda pattern: [],
        find_worktree=never,
        find_worktrees=never,
        first_parent_subjects=lambda sha: history,
        checked_out_with_tests=checked_out_with_tests,
    )


def proved(
    status: int,
    item: WorkItemState = STARTED,
    sha: str | None = AT,
    config: Config = ON,
    history: list[tuple[str, str]] = HISTORY,
) -> tuple[list[tuple[str, Path]], list[tuple[str, str]]]:
    """The runs the proof asked for and the commits it checked out, every run exiting status."""
    runs: list[tuple[str, Path]] = []
    checked: list[tuple[str, str]] = []

    def run(command: str, directory: Path) -> int:
        runs.append((command, directory))
        return status

    tree = work_tree(history, checked)
    check_task_red("T-0001", sha, holding(item), WHERE, lambda _: tree, config, WHERE, run)
    return runs, checked


def test_the_first_work_commit_is_the_first_whose_subject_cites_the_task() -> None:
    assert first_work_commit(HISTORY, CITED) == "b2"


def test_a_history_citing_another_task_has_no_first_work_commit() -> None:
    assert first_work_commit(HISTORY, "(S-0001, T-0002)") is None


def test_a_merge_of_main_is_no_work_commit() -> None:
    merge = [("m1", "Merge branch 'main' into wi/S-0001-x")]
    assert first_work_commit(merge, CITED) is None


def test_a_check_that_exits_0_at_the_parent_is_refused_naming_the_commit() -> None:
    with pytest.raises(TaskCheckError, match=REFUSED):
        proved(0)


def test_the_refusal_of_a_held_check_names_the_amend_as_the_way_out() -> None:
    with pytest.raises(
        TaskCheckError, match=r"if it is a guard, fgraph amend T-0001 --guard --deviation TEXT$"
    ):
        proved(0)


def test_a_check_that_fails_at_the_parent_is_taken() -> None:
    tree = work_tree(HISTORY, [])
    store = holding(STARTED)
    taken = check_task_red("T-0001", AT, store, WHERE, lambda _: tree, ON, WHERE, lambda *_: 1)
    assert taken is None


def test_the_run_is_given_the_command_and_the_parent_checked_out() -> None:
    runs, _ = proved(1)
    assert runs == [("make test", BEFORE)]


def test_the_checked_out_are_the_parent_of_the_first_work_commit_and_the_given_commit() -> None:
    _, checked = proved(1)
    assert checked == [("b2^", AT)]


def test_a_guard_runs_nothing() -> None:
    assert proved(0, item=GUARDED) == ([], [])


def test_a_task_with_no_check_runs_nothing() -> None:
    assert proved(0, item=UNCHECKED) == ([], [])


def test_a_complete_with_no_commit_runs_nothing() -> None:
    assert proved(0, sha=None) == ([], [])


def test_the_development_off_runs_nothing() -> None:
    assert proved(0, config=OFF) == ([], [])


def test_a_history_that_cites_no_task_falls_back_to_the_parent_of_the_commit_given() -> None:
    with pytest.raises(TaskCheckError, match=FELL_BACK):
        proved(0, history=HISTORY[:1])


def test_the_falls_back_checks_out_the_parent_of_the_commit_given() -> None:
    _, checked = proved(1, history=HISTORY[:1])
    assert checked == [(f"{AT}^", AT)]


def test_a_history_that_cites_no_task_falls_back_and_takes_a_check_that_fails() -> None:
    assert proved(1, history=HISTORY[:1])[0] == [("make test", BEFORE)]
