"""The way out of a refused move names fgraph sync for a started or blocked work item only.

A work item in Backlog is pointed at none, then at the place; a started or blocked one, with its
deviation, then after fgraph sync in its worktree, at that place (B-0262).
"""

from datetime import UTC, datetime

import pytest

from flowgraph.feature.realizes import check_realized_kept
from flowgraph.parent import RealizesError, make_feature_id
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

ONE = make_feature_id(1)
WAS = ("invoices", "card", "receipts")
AT = datetime(2026, 1, 1, tzinfo=UTC)


def row(state: str) -> WorkItemRow:
    """S-0001 under F-0001 in that state realizing the second criterion."""
    return WorkItemRow("S-0001", "a title", state, parent="F-0001", realizes=2, created=AT)


@pytest.mark.parametrize("state", ["started", "blocked"])
def test_a_started_or_blocked_work_item_is_told_to_sync_before_its_place(state: str) -> None:
    with pytest.raises(
        RealizesError,
        match=rf"is {state} for.*point it at none first with its deviation, "
        r"then, after fgraph sync in its worktree, at that place$",
    ):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row(state)])


def test_a_work_item_in_backlog_is_not_told_to_sync() -> None:
    with pytest.raises(
        RealizesError, match=r"in backlog.*point it at none first, then at that place$"
    ):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row("backlog")])
