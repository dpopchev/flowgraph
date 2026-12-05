"""The days since the start of the started work items of the rows of the store."""

from datetime import UTC, datetime, timedelta
from typing import Never

import pytest

from flowgraph.record import Parallel
from flowgraph.record.layers import UNLIMITED
from flowgraph.status.started_days import day_counted, whole_days
from flowgraph.store.store import Store
from flowgraph.story import STORY
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

DAY0 = datetime(2026, 1, 1, tzinfo=UTC)
DAY = timedelta(days=1)
ROWS = [
    WorkItemRow("S-0001", "started", "started", created=DAY0, started=DAY0),
    WorkItemRow("S-0002", "backlog", "backlog", created=DAY0),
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


def test_a_work_item_started_at_the_clock_is_0_days_old() -> None:
    assert whole_days(DAY0, DAY0) == 0


def test_the_days_are_whole_days_floored() -> None:
    assert whole_days(DAY0, DAY0 + 3 * DAY + timedelta(hours=23)) == 3


def test_no_start_has_no_days() -> None:
    assert whole_days(None, DAY0) is None


def test_a_start_after_the_clock_is_0_days_old() -> None:
    assert whole_days(DAY0 + DAY, DAY0) == 0


def test_a_started_row_holds_its_days_under_a_limit() -> None:
    store = day_counted(listing(), Parallel(3), lambda: DAY0 + 2 * DAY)
    assert store.find_work_item_rows(STORY)[0].started_days == 2


def test_a_row_in_backlog_is_left_alone() -> None:
    store = day_counted(listing(), Parallel(3), lambda: DAY0 + 2 * DAY)
    assert store.find_work_item_rows(STORY)[1].started_days is None


def test_an_unset_limit_gives_the_same_store() -> None:
    store = listing()
    assert day_counted(store, UNLIMITED, lambda: never()) is store
