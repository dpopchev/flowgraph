"""A work item on the last criterion, whose place falls off the end, is told where its text went.

The check of a text that moves is made before that of a place past the end: the text still in the
list is refused with its new place and the way out of B-0262, and one gone keeps the line of
B-0245 (B-0263).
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
LAST = ("card", "receipts")


def row(state: str) -> WorkItemRow:
    """S-0001 under F-0001 in that state realizing the third criterion."""
    return WorkItemRow("S-0001", "a title", state, parent="F-0001", realizes=3, created=AT)


def test_a_started_work_item_on_the_last_criterion_is_told_its_new_place_and_to_sync() -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is started for criterion 3, receipts "
        r"-- that text moves to place 2; point it at none first with its deviation, "
        r"then, after fgraph sync in its worktree, at that place$",
    ):
        check_realized_kept(ONE, WAS, LAST, [row("started")])


def test_a_blocked_work_item_on_the_last_criterion_is_told_its_new_place() -> None:
    with pytest.raises(RealizesError, match=r"is blocked for criterion 3.*moves to place 2"):
        check_realized_kept(ONE, WAS, LAST, [row("blocked")])


def test_a_work_item_in_backlog_on_the_last_criterion_is_told_its_new_place() -> None:
    with pytest.raises(
        RealizesError, match=r"in backlog for criterion 3, receipts -- that text moves to place 2;"
    ):
        check_realized_kept(ONE, WAS, LAST, [row("backlog")])


def test_a_text_that_is_gone_keeps_the_line_of_a_criterion_taken_away() -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is started for criterion 3, receipts "
        r"-- point it at another criterion first$",
    ):
        check_realized_kept(ONE, WAS, ("invoices", "card"), [row("started")])
