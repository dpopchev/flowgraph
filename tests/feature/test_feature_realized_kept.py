"""An amend of the criteria leaves each criterion a completed work item realizes where it was."""

from datetime import UTC, datetime

import pytest

from flowgraph.feature.realizes import check_realized_kept
from flowgraph.parent import RealizesError, make_feature_id
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

ONE = make_feature_id(1)
WAS = ("c1", "c2", "c3")
AT = datetime(2026, 1, 1, tzinfo=UTC)


def row(item: str, state: str, realizes: int | None) -> WorkItemRow:
    """A work item under F-0001 in that state realizing that place."""
    return WorkItemRow(item, "a title", state, parent="F-0001", realizes=realizes, created=AT)


DONE = row("S-0001", "completed", 2)


@pytest.mark.parametrize(
    "now",
    [("c1", "c2"), ("c1", "c2", "c3", "c4"), ("c1x", "c2", "c3x"), WAS],
)
def test_a_text_kept_at_the_place_is_let_through(now: tuple[str, ...]) -> None:
    check_realized_kept(ONE, WAS, now, [DONE])


@pytest.mark.parametrize(
    "now",
    [("c1", "c3"), ("c2", "c3"), ("c0", *WAS), ("c1", "c3", "c2"), ("c1", "c2x", "c3"), ("c1",)],
)
def test_a_text_that_moves_or_changes_is_refused_naming_the_work_item_and_the_criterion(
    now: tuple[str, ...],
) -> None:
    with pytest.raises(
        RealizesError,
        match=r"^F-0001 cannot change its criteria: S-0001 is completed for criterion 2, c2 -- "
        r"keep that text at place 2$",
    ):
        check_realized_kept(ONE, WAS, now, [DONE])


@pytest.mark.parametrize(
    "held",
    [
        row("S-0001", "backlog", 2),
        row("S-0001", "started", 2),
        row("S-0001", "removed", 2),
        row("S-0001", "completed", None),
    ],
)
def test_a_work_item_not_completed_or_naming_no_criterion_asks_nothing(held: WorkItemRow) -> None:
    check_realized_kept(ONE, WAS, ("c3",), [held])
