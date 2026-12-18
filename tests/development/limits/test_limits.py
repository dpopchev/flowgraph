"""The start and the hand within `[limits]`: what the checks let pass and what they name.

The start of a Feature starts one work item, so it is checked as one more.
"""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.bug import BUG
from flowgraph.development.limits import (
    LimitError,
    check_agent_limit,
    check_feature_started_limit,
    check_started_limit,
)
from flowgraph.parent import make_feature_id
from flowgraph.record import Config, make_config
from flowgraph.spike import SPIKE
from flowgraph.story import STORY
from flowgraph.upkeep import UPKEEP
from flowgraph.work_item import Kind, WorkItemRow

pytestmark = pytest.mark.command

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
F1 = make_feature_id(1)
ALL_STARTED = '[limits]\nstarted = "all"\n'
ROWS = {
    STORY: [
        WorkItemRow("S-0001", "a started story", "started", created=CREATED, started=CREATED),
        WorkItemRow("S-0002", "a story", "backlog", created=CREATED),
        WorkItemRow("S-0003", "a done story", "completed", "abc1234", created=CREATED),
        WorkItemRow("S-0004", "a removed story", "removed", reason="a reason", created=CREATED),
    ],
    UPKEEP: [WorkItemRow("U-0001", "an upkeep", "started", created=CREATED, started=CREATED)],
    BUG: [WorkItemRow("B-0001", "a bug", "started", created=CREATED, started=CREATED)],
    SPIKE: [
        WorkItemRow("Q-0001", "a spike", "started", created=CREATED, started=CREATED),
        WorkItemRow("Q-0002", "another spike", "backlog", created=CREATED),
    ],
}
HELD = {
    STORY: [
        WorkItemRow(
            "S-0001", "a started story", "started", created=CREATED, started=CREATED, agent="a1"
        ),
        WorkItemRow("S-0002", "a story", "started", created=CREATED, started=CREATED, agent="b1"),
        WorkItemRow("S-0003", "a story", "backlog", created=CREATED),
    ],
    UPKEEP: [
        WorkItemRow(
            "U-0001", "a blocked upkeep", "blocked", created=CREATED, started=CREATED, agent="a1"
        )
    ],
    BUG: [WorkItemRow("B-0001", "a bug", "started", created=CREATED, started=CREATED)],
}


def never(*_: object) -> Never:
    """The read of the rows, for a check that passes without counting."""
    raise AssertionError("the check reads the rows of a key that is set alone")


def rows(kind: Kind) -> list[WorkItemRow]:
    """The rows of a record that holds ROWS: four work items started, one of every kind."""
    return ROWS.get(kind, [])


def held(kind: Kind) -> list[WorkItemRow]:
    """The rows of a record that holds HELD: a1 holds two work items, one blocked, b1 one."""
    return HELD.get(kind, [])


def started_at_most(most: int, development: bool = True) -> Config:
    """The configuration with limits.started = most, the development on or off."""
    return make_config(
        f"[development]\nenabled = {str(development).lower()}\n[limits]\nstarted = {most}\n"
    )


def agent_at_most(most: int) -> Config:
    """The configuration with limits.agent = most."""
    return make_config(f"[limits]\nagent = {most}\n")


@pytest.mark.parametrize("most", [1, 4], ids=["beyond", "as-many"])
def test_a_start_beside_as_many_started_as_the_limit_names_each_of_every_kind(most: int) -> None:
    with pytest.raises(LimitError) as error:
        check_started_limit("S-0002", rows, started_at_most(most))
    assert str(error.value) == (
        f"S-0002 cannot start: limits.started = {most},"
        " started already: S-0001, U-0001, B-0001, Q-0001"
    )


def test_a_start_beside_fewer_started_than_the_limit_passes() -> None:
    assert check_started_limit("S-0002", rows, started_at_most(5)) is None


def test_a_blocked_work_item_is_not_counted() -> None:
    blocked = {
        STORY: [
            WorkItemRow("S-0001", "a blocked story", "blocked", created=CREATED, started=CREATED),
            WorkItemRow("S-0002", "a story", "backlog", created=CREATED),
        ]
    }
    assert (
        check_started_limit("S-0002", lambda kind: blocked.get(kind, []), started_at_most(1))
        is None
    )


def test_the_limit_refuses_with_the_development_off() -> None:
    with pytest.raises(LimitError, match=r"^S-0002 cannot start: limits\.started = 4,"):
        check_started_limit("S-0002", rows, started_at_most(4, development=False))


def test_a_start_with_the_key_left_out_reads_no_row() -> None:
    assert check_started_limit("S-0002", never, make_config(ALL_STARTED)) is None


def test_a_task_started_passes() -> None:
    assert check_started_limit("T-0001", never, started_at_most(1)) is None


def test_a_text_that_is_no_id_passes_to_the_start_that_refuses_it() -> None:
    assert check_started_limit("no-id", never, started_at_most(1)) is None


def test_a_feature_id_passes_to_the_start_that_checks_it() -> None:
    assert check_started_limit("F-0001", never, started_at_most(1)) is None


@pytest.mark.parametrize(
    "item",
    ["S-0001", "S-0003", "S-0004", "S-0099"],
    ids=["started", "completed", "removed", "not-in-the-record"],
)
def test_a_work_item_not_in_backlog_passes_to_the_start_that_refuses_it(item: str) -> None:
    assert check_started_limit(item, rows, started_at_most(1)) is None


def test_a_feature_started_beside_as_many_started_names_the_feature_and_each() -> None:
    with pytest.raises(LimitError) as error:
        check_feature_started_limit(F1, rows, started_at_most(4))
    assert str(error.value) == (
        "F-0001 cannot start: limits.started = 4, started already: S-0001, U-0001, B-0001, Q-0001"
    )


def test_a_feature_started_beside_fewer_started_than_the_limit_passes() -> None:
    assert check_feature_started_limit(F1, rows, started_at_most(5)) is None


def test_a_feature_started_with_the_key_left_out_reads_no_row() -> None:
    assert check_feature_started_limit(F1, never, make_config(ALL_STARTED)) is None


def test_a_hand_to_an_agent_at_its_limit_names_each_it_holds_a_blocked_one_too() -> None:
    with pytest.raises(LimitError) as error:
        check_agent_limit("S-0003", "a1", held, agent_at_most(2))
    assert str(error.value) == (
        "S-0003 cannot be handed to a1: limits.agent = 2, held already: S-0001, U-0001"
    )


def test_a_hand_to_an_agent_below_its_limit_passes() -> None:
    assert check_agent_limit("S-0003", "a1", held, agent_at_most(3)) is None


def test_the_work_item_named_is_not_counted_against_itself() -> None:
    assert check_agent_limit("S-0001", "a1", held, agent_at_most(2)) is None


def test_the_work_items_of_another_agent_are_not_counted() -> None:
    assert check_agent_limit("S-0003", "c1", held, agent_at_most(1)) is None


def test_no_agent_passes_without_a_read() -> None:
    assert check_agent_limit("S-0003", None, never, agent_at_most(1)) is None


def test_a_hand_with_the_key_left_out_reads_no_row() -> None:
    assert check_agent_limit("S-0003", "a1", never, make_config("")) is None
