"""The text of status for the work items in Backlog of a Feature in progress: one line each."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status import status_text
from flowgraph.status.watch import framed
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TASKS = [
    TaskRow("T-0001", "a done task", "an output", "", "completed", "abc1234"),
    TaskRow("T-0002", "a begun task", "an output", "", "started"),
    TaskRow("T-0003", "a waiting task", "an output", "", "backlog"),
]
STARTED = WorkItemRow(
    "S-0001", "a started title", "started", parent="F-0001", created=CREATED, tasks=TASKS
)
DONE = WorkItemRow("S-0002", "a done title", "completed", parent="F-0001", created=CREATED)
REMOVED = WorkItemRow(
    "S-0003", "a removed title", "removed", reason="a reason", parent="F-0001", created=CREATED
)
LATER = WorkItemRow("S-0004", "a later title", "backlog", parent="F-0001", created=CREATED)
EARLIER = WorkItemRow(
    "S-0009",
    "an earlier title",
    "backlog",
    parent="F-0001",
    created=CREATED,
    tasks=[TASKS[2]],
)
WAITING = WorkItemRow(
    "S-0005",
    "a waiting title",
    "backlog",
    parent="F-0001",
    created=CREATED,
    waits_for=["S-0001"],
)


def feature(work_items: list[WorkItemRow], bucket: str = "in-progress") -> FeatureRow:
    """A Feature in that bucket over those work items, the started ones listed under it."""
    return FeatureRow(
        "F-0001",
        "a feature",
        bucket,
        1,
        len(work_items),
        work_items=work_items,
        started=[row for row in work_items if row.state == "started"],
    )


def lines(*work_items: WorkItemRow) -> list[str]:
    """The lines of status under the Feature in progress over those work items."""
    return status_text([feature(list(work_items))]).splitlines()


def test_the_started_work_item_comes_first_then_the_backlog_then_the_completed() -> None:
    assert lines(DONE, EARLIER, STARTED, LATER)[3:] == [
        "    S-0001  1/3 T  a started title",
        "      => T-0002  a begun task",
        "    S-0009  [1 T]  an earlier title",
        "    S-0004  []  a later title",
        "    S-0002  0/0 T  a done title",
        "Completed (0)",
    ]


def test_two_backlog_work_items_are_listed_in_the_order_of_the_feature_not_of_their_ids() -> None:
    assert lines(EARLIER, LATER)[3:5] == [
        "    S-0009  [1 T]  an earlier title",
        "    S-0004  []  a later title",
    ]


def test_the_started_work_item_lists_its_started_task_alone() -> None:
    assert lines(STARTED)[3:5] == [
        "    S-0001  1/3 T  a started title",
        "      => T-0002  a begun task",
    ]


def test_a_blocked_task_is_listed_marked_with_a_bang() -> None:
    blocked = TaskRow("T-0004", "a stuck task", "an output", "", "blocked", "", "developer", "why")
    row = replace(STARTED, tasks=[blocked])
    assert "      !  T-0004  a stuck task" in lines(row)


def test_a_backlog_work_item_takes_one_line_with_the_count_of_its_tasks() -> None:
    assert lines(EARLIER)[3:5] == [
        "    S-0009  [1 T]  an earlier title",
        "Completed (0)",
    ]


def test_a_backlog_work_item_with_no_task_reads_empty_brackets() -> None:
    assert lines(LATER)[3] == "    S-0004  []  a later title"


def test_a_waiting_work_item_is_marked_with_a_tilde_and_has_no_line_below() -> None:
    assert lines(WAITING, LATER)[3:5] == [
        "  ~ S-0005  []  a waiting title",
        "    S-0004  []  a later title",
    ]


def test_a_removed_work_item_is_on_no_line() -> None:
    assert [line for line in lines(REMOVED, LATER) if "S-0003" in line] == []


def test_a_feature_in_backlog_lists_no_work_item() -> None:
    text = status_text([feature([LATER], "backlog")])
    assert "S-0004" not in text


def test_a_frame_of_watch_lists_the_feature_in_the_same_lines() -> None:
    text = status_text([feature([STARTED, LATER])])
    assert framed(text, None).splitlines()[-3:] == [
        "      => T-0002  a begun task",
        "    S-0004  []  a later title",
        "Completed (0)",
    ]
