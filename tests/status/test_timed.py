"""The times of the flow of the rows of the store: set up to the clock, never refused."""

from datetime import UTC, datetime, timedelta
from typing import Never

import pytest

from flowgraph.record.store import Store
from flowgraph.status.timed import timed
from flowgraph.story import STORY
from flowgraph.work_item import FlowTimes, WorkItemRow

pytestmark = pytest.mark.command

DAY0 = datetime(2026, 1, 1, tzinfo=UTC)
DAY = timedelta(days=1)
NOW = DAY0 + 4 * DAY
ROWS = [
    WorkItemRow("S-0001", "started", "started", created=DAY0, started=DAY0 + DAY),
    WorkItemRow(
        "S-0002",
        "completed",
        "completed",
        "abc1234",
        created=DAY0,
        started=DAY0 + DAY,
        completed=DAY0 + 2 * DAY,
    ),
    WorkItemRow("S-0003", "backlog", "backlog", created=DAY0),
]


def never(*_: object) -> Never:
    """A read of the record that the check never asks for."""
    raise AssertionError("the store is asked for what the check never asks")


def listing() -> Store:
    """A store whose rows are ROWS and whose every other callable is never."""
    return Store(
        find_work_item_rows=lambda kind: list(ROWS),
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def flows(clock: list[datetime] | None = None) -> dict[str, FlowTimes | None]:
    """The times each Story row of the timed store holds, by id, the clock at NOW."""

    def now() -> datetime:
        if clock is not None:
            clock.append(NOW)
        return NOW

    return {row.id: row.flow for row in timed(listing(), now).find_work_item_rows(STORY)}


def test_a_started_row_is_given_the_times_up_to_the_clock() -> None:
    assert flows()["S-0001"] == FlowTimes(4 * DAY, 3 * DAY, 0.25)


def test_a_completed_row_is_given_the_times_between_its_own() -> None:
    assert flows()["S-0002"] == FlowTimes(2 * DAY, DAY, 0.5)


def test_a_row_in_backlog_is_given_none() -> None:
    assert flows()["S-0003"] is None


def test_the_clock_is_read_once_per_listing() -> None:
    reads: list[datetime] = []
    flows(reads)
    assert len(reads) == 1
