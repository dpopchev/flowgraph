"""The board of status: Backlog, In Progress and Completed as columns side by side."""

from datetime import UTC, datetime

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.board import board_text
from flowgraph.status.tops import WHOLE, Tops, same_top
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def row(number: int, title: str, state: str) -> WorkItemRow:
    """The work item of that number in that state."""
    return WorkItemRow(f"S-{number:04d}", title, state, created=CREATED)


EVERY = [
    row(3, "title 3", "backlog"),
    row(2, "title 2", "started"),
    row(1, "title 1", "completed"),
    row(4, "title 4", "removed"),
]


def lines(
    rows: list[WorkItemRow | FeatureRow], width: int | None = 80, tops: Tops = WHOLE
) -> list[str]:
    """The lines of the board of the rows."""
    return board_text(rows, tops, width).splitlines()


def test_the_first_line_heads_each_column() -> None:
    heading = "Backlog (1)              | In Progress (1)          | Completed (1)"
    assert lines(list(EVERY))[0] == heading


def test_the_second_line_is_one_item_of_each_column() -> None:
    item = "S-0003  title 3          | S-0002  title 2          | S-0001  title 1"
    assert lines(list(EVERY))[1] == item


def test_removed_is_left_out() -> None:
    assert [each for each in lines(list(EVERY)) if "S-0004" in each or "Removed" in each] == []


def test_a_title_longer_than_the_column_is_cut_with_three_dots() -> None:
    assert lines([row(1, "a very long title indeed", "backlog")])[1] == "S-0001  a very long t..."


def test_a_column_holding_more_than_its_top_ends_with_how_many_more() -> None:
    rows: list[WorkItemRow | FeatureRow] = [row(n, "t", "backlog") for n in (1, 2, 3)]
    assert lines(rows, tops=same_top(1))[-1] == "... 2 more"


def test_a_shorter_column_is_blank_under_its_items() -> None:
    rows: list[WorkItemRow | FeatureRow] = [
        row(1, "a", "backlog"),
        row(2, "b", "backlog"),
        row(3, "c", "completed"),
    ]
    assert lines(rows)[2] == "S-0002  b"


def test_a_terminal_of_66_columns_keeps_the_board() -> None:
    assert lines(list(EVERY), 66)[0].startswith("Backlog (1)          | In Progress (1)      |")


def test_a_terminal_of_65_columns_gets_the_list_under_its_reason() -> None:
    reason = "board needs 66 columns, this terminal has 65: listed as status lists"
    assert lines(list(EVERY), 65)[0] == reason


def test_no_width_is_80_columns() -> None:
    assert board_text(list(EVERY), WHOLE, None) == board_text(list(EVERY), WHOLE, 80)


def test_a_feature_is_one_line() -> None:
    feature = FeatureRow("F-0001", "a feature", "backlog", 0, 2)
    assert lines([feature])[1] == "F-0001  a feature"
