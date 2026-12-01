"""What a work item waits for through depends on, directly or through others."""

import pytest

from flowgraph.relation import Standing, WaitedThrough, waits_through

pytestmark = pytest.mark.model

DONE = Standing("completed", True)
FIRST = Standing("backlog", False)
SECOND = Standing("backlog", False, ("S-1",))
THIRD = Standing("backlog", False, ("S-2",))


def test_a_work_item_waits_for_each_one_it_reaches_nearest_first() -> None:
    record = {"S-1": FIRST, "S-2": SECOND, "S-3": THIRD}
    assert waits_through("S-3", record) == [
        WaitedThrough("S-2", "backlog", "S-3"),
        WaitedThrough("S-1", "backlog", "S-2"),
    ]


def test_a_completed_work_item_is_neither_listed_nor_followed() -> None:
    record = {"S-1": FIRST, "S-2": Standing("completed", True, ("S-1",)), "S-3": THIRD}
    assert waits_through("S-3", record) == []


def test_the_walk_goes_on_past_a_work_item_whose_own_dependency_is_completed() -> None:
    record = {"S-1": DONE, "S-2": SECOND, "S-3": THIRD}
    assert waits_through("S-3", record) == [WaitedThrough("S-2", "backlog", "S-3")]


def test_a_work_item_reached_twice_is_listed_once_under_the_first_that_names_it() -> None:
    record = {
        "S-1": FIRST,
        "S-2": SECOND,
        "S-3": Standing("backlog", False, ("S-1",)),
        "S-4": Standing("backlog", False, ("S-2", "S-3")),
    }
    assert waits_through("S-4", record) == [
        WaitedThrough("S-2", "backlog", "S-4"),
        WaitedThrough("S-3", "backlog", "S-4"),
        WaitedThrough("S-1", "backlog", "S-2"),
    ]


def test_a_removed_work_item_is_listed() -> None:
    record = {"S-1": Standing("removed", False), "S-2": SECOND}
    assert waits_through("S-2", record) == [WaitedThrough("S-1", "removed", "S-2")]


def test_an_id_the_record_does_not_hold_is_not_listed() -> None:
    assert waits_through("S-2", {"S-2": SECOND}) == []


def test_an_item_the_record_does_not_hold_waits_for_nothing() -> None:
    assert waits_through("S-9", {"S-1": FIRST}) == []


def test_a_cycle_written_by_hand_ends_the_walk() -> None:
    record = {"S-1": Standing("backlog", False, ("S-2",)), "S-2": SECOND}
    assert waits_through("S-1", record) == [WaitedThrough("S-2", "backlog", "S-1")]
