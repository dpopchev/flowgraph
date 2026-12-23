"""The place a started or blocked work item realizes is checked against main before it is saved.

The check of the criteria of its Feature in its worktree against main is asked for a place given
to a started or blocked work item alone: not for none, nor in Backlog (B-0263).
"""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.knowledge import DEVIATION, make_knowledge_line
from flowgraph.parent import NO_CRITERION, CriterionPlace, Parent, RealizesError, make_feature_id
from flowgraph.task import StateName, make_task, make_task_id
from flowgraph.work_item import (
    Amendment,
    WorkItemId,
    WorkItemState,
    amend_work_item,
    append_task,
    blocked_work_item,
    make_kind,
    make_work_item,
    make_work_item_id,
    started_work_item,
    with_started_task,
)

pytestmark = pytest.mark.command

CHORE = make_kind("Chore", "a", "CH")
ONE = make_work_item_id(CHORE, 1)
ABOVE = make_feature_id(1)
SECOND = CriterionPlace(2)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
FIRST_TASK = make_task_id(1)
IN_BACKLOG = append_task(
    make_work_item(
        ONE, "a title", make_scenario("a", "b", "c"), "", CREATED, ABOVE, realizes=CriterionPlace(1)
    ),
    make_task(FIRST_TASK, "a task title", "an output", "", CREATED),
)
BEGUN = with_started_task(started_work_item(IN_BACKLOG, ON), FIRST_TASK, ON)
STUCK = blocked_work_item(BEGUN, "a reason", "the sponsor", ON)
LINE = make_knowledge_line(DEVIATION, "it names another criterion", ON)

# What the check of the criteria asks: the work item, its state and the Feature it is under.
type Asked = tuple[WorkItemId, StateName, Parent]


def never(*_: object) -> Never:
    """A check that this amend never asks."""
    raise AssertionError("this amend asks no check")


def amended(item: WorkItemState, amendment: Amendment, asked: list[Asked]) -> list[WorkItemState]:
    """What the amend of the item saves, the check of the criteria noting what it is asked."""
    saved: list[WorkItemState] = []
    amend_work_item(
        item_id=ONE,
        amendment=amendment,
        deviation=None if item == IN_BACKLOG else LINE,
        load_work_item=lambda _: item,
        save_work_item=saved.append,
        check_move=never,
        check_realizes=lambda *_: None,
        check_synced=lambda *place: asked.append(place),
    )
    return saved


@pytest.mark.parametrize(
    ("item", "state"), [(BEGUN, StateName.STARTED), (STUCK, StateName.BLOCKED)]
)
def test_a_place_given_to_a_started_or_blocked_work_item_is_checked_against_main(
    item: WorkItemState, state: StateName
) -> None:
    asked: list[Asked] = []
    amended(item, Amendment(realizes=SECOND), asked)
    assert asked == [(ONE, state, ABOVE)]


def test_no_criterion_given_to_a_started_work_item_asks_no_check() -> None:
    asked: list[Asked] = []
    amended(BEGUN, Amendment(realizes=NO_CRITERION), asked)
    assert asked == []


def test_a_place_given_to_a_work_item_in_backlog_asks_no_check() -> None:
    asked: list[Asked] = []
    amended(IN_BACKLOG, Amendment(realizes=SECOND), asked)
    assert asked == []


def test_a_title_amended_in_a_started_work_item_asks_no_check() -> None:
    asked: list[Asked] = []
    amended(BEGUN, Amendment(title="another title"), asked)
    assert asked == []


def test_a_place_refused_by_the_check_saves_nothing() -> None:
    saved: list[WorkItemState] = []

    def refuse(*_: object) -> Never:
        raise RealizesError("the criteria are behind main")

    with pytest.raises(RealizesError, match=r"behind main"):
        amend_work_item(
            item_id=ONE,
            amendment=Amendment(realizes=SECOND),
            deviation=LINE,
            load_work_item=lambda _: BEGUN,
            save_work_item=saved.append,
            check_move=never,
            check_realizes=never,
            check_synced=refuse,
        )
    assert saved == []
