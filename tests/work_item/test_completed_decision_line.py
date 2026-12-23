"""The line of the decision of a Spike is kept with the knowledge of the item it completes."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import Decision, make_commit, make_hypothesis
from flowgraph.knowledge import DECISION, STANDING, make_knowledge_line
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    append_task,
    completed_work_item,
    make_kind,
    make_work_item,
    make_work_item_id,
    started_work_item,
    with_completed_task,
    with_started_task,
)

pytestmark = pytest.mark.model

PROBE = make_kind("Probe", "a", "PR", type(make_hypothesis("q")))
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
TASK = make_task(make_task_id(3), "a task title", "an output", "", CREATED)
ITEM = append_task(
    make_work_item(make_work_item_id(PROBE, 1), "a title", make_hypothesis("Can it?"), "", CREATED),
    TASK,
)
READY = with_completed_task(
    with_started_task(started_work_item(ITEM, ON), make_task_id(3), ON), make_task_id(3), ON, COMMIT
)
LINE = make_knowledge_line(DECISION, "yes, one file (answer yes)", ON, mark=STANDING)


def test_a_completion_given_a_line_keeps_it_among_the_knowledge_of_the_item() -> None:
    done = completed_work_item(READY, ON, COMMIT, Decision("yes, one file", "yes"), line=LINE)
    assert done.knowledge == (LINE,)


def test_a_completion_given_no_line_keeps_none() -> None:
    done = completed_work_item(READY, ON, COMMIT, Decision("yes, one file", "yes"))
    assert done.knowledge == ()
