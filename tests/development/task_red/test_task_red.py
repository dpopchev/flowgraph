"""The red proof of a Task at its complete (B-0047): its check run at the parent of its first work.

The first work commit is the first of the history whose subject cites the Task; the check runs
in that commit's parent, checked out apart, and a RedFirst check that exits 0 there is refused.
"""

from collections.abc import Iterator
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
    started_task,
    started_work_item,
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
    r"-- nothing is written; if it is a guard, remove T-0001 and add it again with fgraph add "
    r"task --guard$"
)
RED_LINE = (
    "fgraph: T-0001 routine red proof: check runs at the parent of b2, "
    "not at it; failure next is expected\n"
)


def started_with(task: Task) -> WorkItemState:
    """A started Story holding the Task, started."""
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    return started_task(started_work_item(append_task(story, task), CREATED), task.id, CREATED)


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


def work_tree(history: list[tuple[str, str]], checked: list[str]) -> WorkTree:
    """A work tree whose history is given; each commit it checks out is kept in checked."""

    @contextmanager
    def checked_out_at(commit: str) -> Iterator[Path]:
        checked.append(commit)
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
        checked_out_at=checked_out_at,
    )


def proved(
    status: int,
    item: WorkItemState = STARTED,
    sha: str | None = AT,
    config: Config = ON,
    history: list[tuple[str, str]] = HISTORY,
) -> tuple[list[tuple[str, Path]], list[str]]:
    """The runs the proof asked for and the commits it checked out, every run exiting status."""
    runs: list[tuple[str, Path]] = []
    checked: list[str] = []

    def run(command: str, directory: Path) -> int:
        runs.append((command, directory))
        return status

    tree = work_tree(history, checked)
    check_task_red(
        "T-0001", sha, holding(item), WHERE, lambda _: tree, config, WHERE, run, lambda _: None
    )
    return runs, checked


def announced(
    item: WorkItemState = STARTED,
    sha: str | None = AT,
    config: Config = ON,
    history: list[tuple[str, str]] = HISTORY,
) -> list[str]:
    """The lines the proof says, its check exiting 1 at the parent."""
    lines: list[str] = []
    tree = work_tree(history, [])
    check_task_red(
        "T-0001",
        sha,
        holding(item),
        WHERE,
        lambda _: tree,
        config,
        WHERE,
        lambda *_: 1,
        lines.append,
    )
    return lines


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


def test_a_check_that_fails_at_the_parent_is_taken() -> None:
    tree = work_tree(HISTORY, [])
    store = holding(STARTED)
    taken = check_task_red(
        "T-0001", AT, store, WHERE, lambda _: tree, ON, WHERE, lambda *_: 1, lambda _: None
    )
    assert taken is None


def test_the_run_is_given_the_command_and_the_parent_checked_out() -> None:
    runs, _ = proved(1)
    assert runs == [("make test", BEFORE)]


def test_the_commit_checked_out_is_the_parent_of_the_first_work_commit() -> None:
    _, checked = proved(1)
    assert checked == ["b2^"]


def test_a_guard_runs_nothing() -> None:
    assert proved(0, item=GUARDED) == ([], [])


def test_a_task_with_no_check_runs_nothing() -> None:
    assert proved(0, item=UNCHECKED) == ([], [])


def test_a_complete_with_no_commit_runs_nothing() -> None:
    assert proved(0, sha=None) == ([], [])


def test_the_development_off_runs_nothing() -> None:
    assert proved(0, config=OFF) == ([], [])


def test_a_history_that_cites_no_task_runs_nothing() -> None:
    assert proved(0, history=HISTORY[:1]) == ([], [])


def test_the_run_at_the_parent_is_announced_by_one_line_before_it() -> None:
    events: list[str] = []
    tree = work_tree(HISTORY, [])

    def run(command: str, directory: Path) -> int:
        events.append(f"run {command}")
        return 1

    check_task_red(
        "T-0001", AT, holding(STARTED), WHERE, lambda _: tree, ON, WHERE, run, events.append
    )
    assert events == [RED_LINE, "run make test"]


@pytest.mark.parametrize(
    ("item", "sha", "config", "history"),
    [
        pytest.param(GUARDED, AT, ON, HISTORY, id="a guard"),
        pytest.param(UNCHECKED, AT, ON, HISTORY, id="no check"),
        pytest.param(STARTED, None, ON, HISTORY, id="no commit"),
        pytest.param(STARTED, AT, OFF, HISTORY, id="the development off"),
        pytest.param(STARTED, AT, ON, HISTORY[:1], id="no citing commit"),
    ],
)
def test_a_complete_with_no_run_at_the_parent_says_nothing(
    item: WorkItemState, sha: str | None, config: Config, history: list[tuple[str, str]]
) -> None:
    assert announced(item, sha, config, history) == []
