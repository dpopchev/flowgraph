"""The lines that can start now leave room under limits.started, a started work item counts."""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.record.queue import make_queue
from flowgraph.record.store import Store
from flowgraph.status import same_top, status_text
from flowgraph.status.next import NextOnly, NoLimit, Within, start_now_ids, with_start_now
from flowgraph.status.view import status_rows
from flowgraph.story import STORY
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
TASK = TaskRow("T-0001", "a task", "an output", "", "backlog")
FOUR = [
    WorkItemRow("S-0001", "a title", "backlog", created=CREATED, tasks=[TASK]),
    WorkItemRow(
        "S-0002", "a title", "backlog", created=CREATED, waits_for=["S-0004"], tasks=[TASK]
    ),
    WorkItemRow("S-0003", "a title", "backlog", created=CREATED, tasks=[TASK]),
    WorkItemRow("S-0004", "a title", "backlog", created=CREATED, tasks=[TASK]),
]
ROWS = [
    WorkItemRow(
        "S-0001",
        "a blocked title",
        "blocked",
        created=CREATED,
        started=CREATED,
        block_reason="no key",
        waiting_on="developer",
        tasks=[TaskRow("T-0002", "a task", "an output", "", "started")],
    ),
    WorkItemRow("S-0002", "a title", "backlog", created=CREATED, tasks=[TASK]),
]


def never(*_: object) -> Never:
    """A read or a write that listing the record never asks for."""
    raise AssertionError("status reads the rows and the queue only")


def test_the_room_is_the_smaller_of_the_parallel_left_and_the_started_left() -> None:
    assert start_now_ids(with_start_now(FOUR, Within(3, started_most=2), 1, 1)) == ["S-0001"]


def test_no_line_is_named_when_the_started_room_is_none() -> None:
    assert start_now_ids(with_start_now(FOUR, NoLimit(started_most=2), 2, 2)) == []


def test_a_blocked_work_item_is_not_counted_in_limits_started() -> None:
    assert start_now_ids(with_start_now(FOUR, Within(3, started_most=1), 1, 0)) == ["S-0001"]


def test_a_blocked_work_item_is_counted_in_development_parallel() -> None:
    assert start_now_ids(with_start_now(FOUR, Within(1, started_most=5), 1, 0)) == []


def test_limits_started_with_the_development_off_names_no_next_line_at_its_room_of_none() -> None:
    assert start_now_ids(with_start_now(FOUR, NextOnly(started_most=1), 0, 1)) == []


def test_limits_started_with_the_development_off_names_the_next_line_while_it_has_room() -> None:
    assert start_now_ids(with_start_now(FOUR, NextOnly(started_most=2), 0, 1)) == ["S-0001"]


def test_the_status_of_a_blocked_work_item_leaves_room_under_limits_started() -> None:
    store = Store(
        find_work_item_rows=lambda kind: ROWS if kind == STORY else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )
    assert start_now_ids(status_rows(store, Within(3, started_most=1))) == ["S-0002"]


def test_the_text_names_no_count_of_what_can_start_when_nothing_can() -> None:
    rows = [WorkItemRow(f"S-000{n}", "a title", "backlog", created=CREATED) for n in (1, 2, 3)]
    assert "can start" not in status_text(rows, same_top(1))
