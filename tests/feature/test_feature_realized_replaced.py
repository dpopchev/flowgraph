"""An amend never leaves a work item on the text of another place after its own was taken away.

A work item in Backlog, started or blocked whose text is gone from the list, the text now at its
place having stood at another place of the old list, is refused naming it and the way out of its
state; a text reworded at its place, or taken away with its place gone, keeps its rules (B-0264).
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
TAKEN = "that text is taken away and another takes its place"


def row(state: str, realizes: int = 1) -> WorkItemRow:
    """S-0001 under F-0001 in that state realizing that place."""
    return WorkItemRow("S-0001", "a title", state, parent="F-0001", realizes=realizes, created=AT)


def test_a_work_item_in_backlog_is_told_to_point_it_at_none_first() -> None:
    with pytest.raises(
        RealizesError,
        match=rf"^F-0001 cannot change its criteria: S-0001 is in backlog for criterion 1, "
        rf"invoices -- {TAKEN}; point it at none first, then at another criterion$",
    ):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row("backlog")])


@pytest.mark.parametrize("state", ["started", "blocked"])
def test_a_started_or_blocked_work_item_is_told_to_point_it_at_none_with_its_deviation(
    state: str,
) -> None:
    with pytest.raises(
        RealizesError,
        match=rf"is {state} for criterion 1, invoices -- {TAKEN}; point it at none first with its "
        r"deviation, then, after fgraph sync in its worktree, at another criterion$",
    ):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row(state)])


@pytest.mark.parametrize("state", ["backlog", "started"])
def test_the_text_of_a_later_place_taking_the_place_over_is_refused_at_a_middle_place(
    state: str,
) -> None:
    with pytest.raises(RealizesError, match=rf"is (in )?{state} for criterion 2, card -- {TAKEN}"):
        check_realized_kept(ONE, WAS, ("invoices", "receipts", "x"), [row(state, 2)])


def test_a_text_moving_is_asked_before_this_check() -> None:
    with pytest.raises(RealizesError, match=r"that text moves to place 1;"):
        check_realized_kept(ONE, WAS, ("card", "invoices"), [row("backlog", 2)])


def test_a_text_gone_with_its_place_keeps_the_line_of_a_criterion_taken_away() -> None:
    with pytest.raises(RealizesError, match=r"receipts -- point it at another criterion first$"):
        check_realized_kept(ONE, WAS, ("invoices", "card"), [row("backlog", 3)])


@pytest.mark.parametrize("state", ["backlog", "started"])
def test_a_text_reworded_at_its_place_is_let_through(state: str) -> None:
    check_realized_kept(ONE, WAS, ("invoices x", "card", "receipts"), [row(state)])


@pytest.mark.parametrize("state", ["backlog", "started"])
def test_a_drop_with_a_rewording_in_one_amend_is_not_told_from_a_rewording(state: str) -> None:
    check_realized_kept(ONE, WAS, ("invoices", "mail", "x"), [row(state, 2)])


def test_a_completed_work_item_keeps_the_line_of_a_text_kept_at_its_place() -> None:
    with pytest.raises(RealizesError, match=r"is completed for criterion 1, invoices -- keep"):
        check_realized_kept(ONE, WAS, ("card", "receipts"), [row("completed")])


def test_a_removed_work_item_asks_nothing() -> None:
    check_realized_kept(ONE, WAS, ("card", "receipts"), [row("removed")])
