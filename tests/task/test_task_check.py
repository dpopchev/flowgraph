"""The check of a Task: the command that checks it, kept by every move of the Task."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import EmptyPartError, make_commit
from flowgraph.task import (
    NO_CHECK,
    Guard,
    GuardError,
    RedFirst,
    Task,
    TaskState,
    blocked_task,
    completed_task,
    make_task,
    make_task_id,
    removed_task,
    row_of,
    started_task,
    unblocked_task,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
CHECKED = make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test", guard=True)
BEGUN = started_task(CHECKED, ON)
STUCK = blocked_task(BEGUN, "a reason", "someone", ON)
MOVED: list[TaskState] = [
    CHECKED,
    BEGUN,
    STUCK,
    unblocked_task(STUCK),
    completed_task(BEGUN, ON, make_commit("abc1234")),
    removed_task(BEGUN, "a reason", ON),
]


def test_a_task_made_with_no_check_holds_no_check() -> None:
    assert make_task(make_task_id(1), "a task", "an output", "", CREATED).check == NO_CHECK


def test_a_task_made_with_a_check_holds_it_red_first() -> None:
    task = make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test")
    assert task.check == RedFirst("make test")


def test_a_task_made_as_a_guard_holds_a_guard() -> None:
    assert CHECKED.check == Guard("make test")


def test_a_guard_with_no_check_is_refused_by_name() -> None:
    with pytest.raises(GuardError, match=r"^a guard needs its check"):
        make_task(make_task_id(1), "a task", "an output", "", CREATED, guard=True)


@pytest.mark.parametrize(
    "task", MOVED, ids=["backlog", "started", "blocked", "unblocked", "done", "removed"]
)
def test_every_move_of_a_task_carries_its_check(task: TaskState) -> None:
    assert task.check == Guard("make test")


@pytest.mark.parametrize("check", ["", "  ", "\n"])
def test_a_blank_check_is_refused_by_name(check: str) -> None:
    with pytest.raises(EmptyPartError, match=r"^check is empty$"):
        make_task(make_task_id(1), "a task", "an output", "", CREATED, check)


def test_the_row_of_a_task_reads_its_check() -> None:
    assert row_of(BEGUN).check == "make test"


def test_the_row_of_a_guard_has_guard_true() -> None:
    assert row_of(BEGUN).guard is True


def test_the_row_of_a_red_first_task_has_guard_false() -> None:
    task = make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test")
    assert row_of(task).guard is False


def test_the_row_of_a_task_with_no_check_reads_none() -> None:
    task: Task = make_task(make_task_id(1), "a task", "an output", "", CREATED)
    assert row_of(task).check == ""


def test_a_task_made_with_an_arrow_check_still_holds_it() -> None:
    arrow = "grep -c 'hello' work.txt -> 1"
    task = make_task(make_task_id(1), "a task", "an output", "", CREATED, arrow)
    assert task.check == RedFirst(arrow)
