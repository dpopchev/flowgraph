"""The Tasks of a started or blocked work item: at least one, at most one of them started."""

from datetime import UTC, datetime

import pytest

from flowgraph.task import (
    NoTaskError,
    TaskInProgressError,
    blocked_task,
    make_started_tasks,
    make_task,
    make_task_id,
    started_task,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
FIRST = make_task(make_task_id(1), "a task", "an output", "", CREATED)
SECOND = make_task(make_task_id(2), "another task", "another output", "", CREATED)
BEGUN = started_task(FIRST, ON)
STUCK = blocked_task(started_task(SECOND, ON), "a reason", "someone", ON)


def test_no_task_is_refused_naming_the_work_item() -> None:
    with pytest.raises(NoTaskError, match=r"^CH-0001 has no Task to start with$"):
        make_started_tasks((), "CH-0001")


def test_two_started_tasks_are_refused_naming_them() -> None:
    with pytest.raises(
        TaskInProgressError, match=r"^more than one Task is started: T-0001, T-0002$"
    ):
        make_started_tasks((BEGUN, started_task(SECOND, ON)), "CH-0001")


def test_one_started_task_beside_one_in_backlog_is_given_back_as_it_is() -> None:
    assert make_started_tasks((BEGUN, SECOND), "CH-0001") == (BEGUN, SECOND)


def test_a_blocked_task_beside_a_started_one_is_given_back_as_it_is() -> None:
    assert make_started_tasks((BEGUN, STUCK), "CH-0001") == (BEGUN, STUCK)
