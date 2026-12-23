"""The criteria of a Feature in a worktree are asked against main before a place is amended.

The copy of a Feature a worktree holds is behind main until fgraph sync; the check reads both
through the loads it is given and refuses at the first difference, naming fgraph sync.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.feature import FeatureNotFoundError, FeatureState, make_feature
from flowgraph.feature.realizes import check_synced
from flowgraph.parent import STANDALONE, RealizesError, make_feature_id
from flowgraph.story import STORY
from flowgraph.task import StateName
from flowgraph.work_item import make_work_item_id

pytestmark = pytest.mark.view

ONE = make_feature_id(1)
STORY_ONE = make_work_item_id(STORY, 1)
HERE = ("invoices", "card", "receipts")
MAIN = ("card", "receipts")
LINE = (
    "S-0001 is started: the criteria of F-0001 in its worktree are behind main "
    "-- run fgraph sync in its worktree first"
)


def holding(*criteria: str) -> Callable[[object], FeatureState]:
    """The load of a record that holds F-0001 with those criteria."""
    feature = make_feature(ONE, "Invoices are paid", criteria, "", datetime(2026, 1, 1, tzinfo=UTC))
    return lambda _: feature


def lacking(_: object) -> Never:
    """The load of a main that holds no such Feature."""
    raise FeatureNotFoundError(ONE)


def never(_: object) -> Never:
    """A load that a work item under no Feature never asks."""
    raise AssertionError("a work item under no Feature loads no Feature")


def test_criteria_that_differ_from_those_of_main_are_refused_naming_fgraph_sync() -> None:
    with pytest.raises(RealizesError, match=f"^{LINE}$"):
        check_synced(holding(*HERE), holding(*MAIN), STORY_ONE, StateName.STARTED, ONE)


def test_a_blocked_work_item_is_named_blocked() -> None:
    with pytest.raises(RealizesError, match=r"^S-0001 is blocked: the criteria of F-0001"):
        check_synced(holding(*HERE), holding(*MAIN), STORY_ONE, StateName.BLOCKED, ONE)


def test_criteria_that_are_those_of_main_are_let_through() -> None:
    held = holding(*MAIN)
    assert check_synced(held, held, STORY_ONE, StateName.STARTED, ONE) is None


def test_a_store_that_cannot_read_main_lets_it_through() -> None:
    held = holding(*HERE)
    assert check_synced(held, None, STORY_ONE, StateName.STARTED, ONE) is None


def test_a_main_that_holds_no_such_feature_lets_it_through() -> None:
    held = holding(*HERE)
    assert check_synced(held, lacking, STORY_ONE, StateName.STARTED, ONE) is None


def test_a_work_item_standing_alone_loads_nothing() -> None:
    assert check_synced(never, never, STORY_ONE, StateName.STARTED, STANDALONE) is None
