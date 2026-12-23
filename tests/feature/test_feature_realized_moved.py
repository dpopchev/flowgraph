"""An amend of the criteria never leaves a work item on another criterion than the one it had.

A criterion whose text is still in the list is kept at its place by a work item in Backlog or
started; one reworded at its place, or one past the end, keeps the rules it had (B-0245).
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


@pytest.mark.parametrize("state", ["backlog", "started"])
@pytest.mark.parametrize(
    ("now", "place"),
    [
        (("card", "receipts"), 1),
        (("card", "invoices", "receipts"), 1),
        (("login", "invoices", "card", "receipts"), 3),
    ],
)
def test_a_text_that_moves_is_refused_naming_the_work_item_and_the_new_place(
    state: str, now: tuple[str, ...], place: int
) -> None:
    with pytest.raises(RealizesError, match=rf"^F-0001 cannot change.*S-0001 is .*\b{place}\b"):
        check_realized_kept(ONE, WAS, now, [row(state)])


def test_a_work_item_in_backlog_is_told_to_point_it_at_none_first() -> None:
    with pytest.raises(RealizesError, match=r"in backlog.*point it at none first"):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row("backlog")])


@pytest.mark.parametrize("state", ["started", "blocked"])
def test_a_started_or_blocked_work_item_is_told_to_point_it_at_none_with_its_deviation(
    state: str,
) -> None:
    with pytest.raises(
        RealizesError,
        match=rf"is {state} for.*point it at none first with its deviation, "
        r"then, after fgraph sync in its worktree, at that place$",
    ):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row(state)])


@pytest.mark.parametrize("state", ["backlog", "started"])
@pytest.mark.parametrize(
    "now",
    [
        WAS,
        ("invoices", "card"),
        ("invoices x", "card", "receipts"),
        ("invoices", "cards", "receipts"),
    ],
)
def test_a_text_kept_or_reworded_at_its_place_is_let_through(
    state: str, now: tuple[str, ...]
) -> None:
    check_realized_kept(ONE, WAS, now, [row(state)])
