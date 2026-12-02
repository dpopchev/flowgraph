"""The text of status under a work item whose row holds the times of its flow.

The times are set on the row by the store that reads the clock; each is written by its largest
whole unit, on a line below the item, under its id, before its Tasks.
"""

from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status import status_text
from flowgraph.task import TaskRow
from flowgraph.work_item import FlowTimes, WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
FLOW = FlowTimes(timedelta(days=4), timedelta(days=3), 0.25)
LINE = "  lead 4d, cycle 3d, held 25%"
TASKS = [
    TaskRow("T-0001", "a task title", "an output", "", "completed", "abc1234"),
    TaskRow("T-0002", "a begun task", "an output", "", "started"),
]


def row(
    state: str = "started", flow: FlowTimes | None = FLOW, older: str = "", waiting_on: str = ""
) -> WorkItemRow:
    """The Story S-0001 in that state with the times, the age and the one it waits on given."""
    commit = "abc1234" if state == "completed" else ""
    return WorkItemRow(
        "S-0001",
        "a title",
        state,
        commit,
        created=CREATED,
        tasks=TASKS,
        flow=flow,
        branch_older_than=older,
        waiting_on=waiting_on,
        block_reason="no key" if waiting_on else "",
    )


def lines(*rows: WorkItemRow | FeatureRow) -> list[str]:
    """The lines of the text of status of the rows."""
    return status_text(list(rows)).splitlines()


def after(out: list[str], first: str) -> str:
    """The line right after the first line that holds the text."""
    return out[next(i for i, line in enumerate(out) if first in line) + 1]


def minutes(seconds: int) -> str:
    """The line the times of a lead of that many seconds are written as."""
    lead = timedelta(seconds=seconds)
    return after(lines(row(flow=FlowTimes(lead, lead, 0.0))), "S-0001")


def test_a_started_work_item_lists_the_times_on_a_line_below_its_own() -> None:
    assert after(lines(row()), "S-0001") == LINE


def test_the_times_come_after_the_age_of_the_branch() -> None:
    assert after(lines(row(older="1d")), "older than") == LINE


def test_the_times_come_after_a_block() -> None:
    assert after(lines(row("blocked", waiting_on="developer")), "waiting on developer") == LINE


def test_the_times_come_before_the_tasks_of_the_work_item() -> None:
    assert after(lines(row()), "lead 4d") == "    => T-0002  a begun task"


def test_a_completed_work_item_with_a_commit_lists_the_times_below_its_line() -> None:
    assert after(lines(row("completed")), "S-0001") == LINE


def test_a_completed_work_item_under_a_feature_in_progress_lists_the_times_too() -> None:
    feature = FeatureRow("F-0002", "a feature", "in-progress", 1, 2, work_items=[row("completed")])
    assert f"  {LINE}" in lines(feature)


def test_a_row_with_no_flow_lists_none() -> None:
    assert not any("lead " in line for line in lines(row(flow=None)))


def test_ninety_minutes_are_written_as_one_hour() -> None:
    assert minutes(90 * 60) == "  lead 1h, cycle 1h, held 0%"


def test_fifty_nine_seconds_are_written_as_zero_minutes() -> None:
    assert minutes(59) == "  lead 0m, cycle 0m, held 0%"


def test_twenty_six_hours_are_written_as_one_day() -> None:
    assert minutes(26 * 3600) == "  lead 1d, cycle 1d, held 0%"
