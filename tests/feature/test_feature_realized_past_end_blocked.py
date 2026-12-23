"""A work item on the last criterion, whose place falls off the end, is named in the state it holds.

The refusal of a place past the end names the state the row holds (B-0265): a blocked work item
reads blocked, a started one started and one in Backlog in backlog.
"""

from datetime import UTC, datetime

import pytest

from flowgraph.feature.realizes import check_realized_kept
from flowgraph.parent import RealizesError, make_feature_id
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

ONE = make_feature_id(1)
WAS = ("an invoice is sent", "the money is paid", "a receipt is kept")
LEFT = ("an invoice is sent", "the money is paid")
AT = datetime(2026, 1, 1, tzinfo=UTC)


def row(state: str) -> WorkItemRow:
    """S-0001 under F-0001 in that state realizing the third criterion."""
    return WorkItemRow("S-0001", "a title", state, parent="F-0001", realizes=3, created=AT)


def test_a_blocked_work_item_whose_criterion_is_taken_away_reads_blocked() -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is blocked for criterion 3, "
        r"a receipt is kept -- point it at another criterion first$",
    ):
        check_realized_kept(ONE, WAS, LEFT, [row("blocked")])


def test_a_started_work_item_whose_criterion_is_taken_away_reads_started() -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is started for criterion 3, "
        r"a receipt is kept -- point it at another criterion first$",
    ):
        check_realized_kept(ONE, WAS, LEFT, [row("started")])


def test_a_work_item_in_backlog_whose_criterion_is_taken_away_reads_in_backlog() -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is in backlog for criterion 3, "
        r"a receipt is kept -- point it at another criterion first$",
    ):
        check_realized_kept(ONE, WAS, LEFT, [row("backlog")])
