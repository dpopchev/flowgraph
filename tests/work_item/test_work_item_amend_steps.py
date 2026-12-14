"""The amend of the steps and what a Bug was seen on: a Bug filed before takes both at once."""

from datetime import UTC, datetime

import pytest

from flowgraph.bug import BUG
from flowgraph.criterion import (
    Reproduced,
    make_defect,
    make_reproduced,
    make_scenario,
)
from flowgraph.story import STORY
from flowgraph.work_item import (
    Amendment,
    NoSuchPartError,
    amended_work_item,
    make_work_item,
    make_work_item_id,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
BEFORE = make_work_item(
    make_work_item_id(BUG, 1), "t", make_defect("it fails", "it works"), "", CREATED
)
HOLDING = make_work_item(
    make_work_item_id(BUG, 1),
    "t",
    make_reproduced("it fails", "it works", "run it", "0.58.0"),
    "",
    CREATED,
)
STORY_ITEM = make_work_item(
    make_work_item_id(STORY, 1), "t", make_scenario("g", "w", "t"), "", CREATED
)


def test_a_bug_filed_before_given_both_becomes_a_reproduced() -> None:
    amended = amended_work_item(BEFORE, Amendment(steps="run it", seen_on="0.58.0"))
    assert amended.criterion == Reproduced("it fails", "it works", "run it", "0.58.0")


@pytest.mark.parametrize(
    "amendment", [Amendment(steps="run it"), Amendment(seen_on="0.58.0")], ids=["steps", "seen_on"]
)
def test_a_bug_filed_before_given_one_alone_is_refused(amendment: Amendment) -> None:
    with pytest.raises(
        NoSuchPartError,
        match=r"^B-0001 was filed without steps and seen on: amend --steps and --seen-on together$",
    ):
        amended_work_item(BEFORE, amendment)


def test_a_reproduced_given_seen_on_alone_keeps_its_steps() -> None:
    amended = amended_work_item(HOLDING, Amendment(seen_on="0.58.1"))
    assert amended.criterion == Reproduced("it fails", "it works", "run it", "0.58.1")


def test_a_reproduced_given_steps_alone_keeps_what_it_was_seen_on() -> None:
    amended = amended_work_item(HOLDING, Amendment(steps="run that"))
    assert amended.criterion == Reproduced("it fails", "it works", "run that", "0.58.0")


def test_a_reproduced_given_expected_alone_keeps_both() -> None:
    amended = amended_work_item(HOLDING, Amendment(expected="it works well"))
    assert amended.criterion == Reproduced("it fails", "it works well", "run it", "0.58.0")


def test_a_blank_steps_is_not_amended_in() -> None:
    with pytest.raises(Exception, match=r"^steps is empty$"):
        amended_work_item(HOLDING, Amendment(steps=" "))


def test_a_story_refuses_both_options() -> None:
    with pytest.raises(
        NoSuchPartError,
        match=(
            r"^S-0001 has no observed, expected, steps or seen_on: "
            r"it states a Given / When / Then$"
        ),
    ):
        amended_work_item(STORY_ITEM, Amendment(steps="run it", seen_on="0.58.0"))
