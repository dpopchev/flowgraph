"""The times of the flow of a work item: lead time, cycle time and held share."""

from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.work_item import FlowTimes, flow_times

pytestmark = pytest.mark.model

DAY0 = datetime(2026, 1, 1, tzinfo=UTC)
ONE_DAY = timedelta(days=1)


def times(started: int | None, completed: int | None, now: int = 10) -> FlowTimes | None:
    """The times of a work item created at day 0, started and completed at those days."""
    return flow_times(
        DAY0,
        None if started is None else DAY0 + started * ONE_DAY,
        None if completed is None else DAY0 + completed * ONE_DAY,
        DAY0 + now * ONE_DAY,
    )


def known(found: FlowTimes | None) -> FlowTimes:
    assert found is not None
    return found


def test_a_work_item_never_started_has_none() -> None:
    assert times(None, None) is None


def test_a_completed_work_item_has_a_lead_time_to_its_completion() -> None:
    assert known(times(1, 4)).lead == 4 * ONE_DAY


def test_a_completed_work_item_has_a_cycle_time_from_its_start() -> None:
    assert known(times(1, 4)).cycle == 3 * ONE_DAY


def test_a_completed_work_item_has_the_share_of_its_lead_it_waited() -> None:
    assert known(times(1, 4)).held_share == 0.25


def test_a_work_item_in_progress_is_measured_to_now() -> None:
    assert known(times(2, None, now=4)).lead == 4 * ONE_DAY


def test_a_work_item_created_started_and_completed_at_one_time_has_no_share() -> None:
    assert known(times(0, 0)).held_share == 0.0


def test_a_now_before_the_start_gives_a_cycle_of_nothing() -> None:
    assert known(times(5, None, now=3)).cycle == timedelta(0)


def test_a_held_share_is_kept_to_two_places() -> None:
    assert known(times(1, 3)).held_share == 0.33
