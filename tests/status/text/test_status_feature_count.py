"""The text of status lists a Feature of the Backlog with its work items in brackets, S-0198."""

from datetime import UTC, datetime

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status import status_text
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def line_of(text: str, item: str) -> str:
    """The line that lists that item, found by its id."""
    return next(line for line in text.splitlines() if item in line)


def test_a_feature_of_the_backlog_lists_the_count_of_its_work_items_in_brackets() -> None:
    row = FeatureRow("F-0001", "a feature", "backlog", completed=0, held=2)
    assert line_of(status_text([row]), "F-0001") == "  F-0001  [2 W]  a feature"


def test_a_feature_of_the_backlog_holding_no_work_item_lists_empty_brackets() -> None:
    row = FeatureRow("F-0001", "a feature", "backlog", completed=0, held=0)
    assert line_of(status_text([row]), "F-0001") == "  F-0001  []  a feature"


def test_a_feature_in_progress_keeps_its_completed_of_held_count() -> None:
    row = FeatureRow("F-0001", "a feature", "in-progress", completed=0, held=2)
    assert line_of(status_text([row]), "F-0001") == "  F-0001  0/2 W  a feature"


def test_a_work_item_of_the_backlog_keeps_its_empty_brackets() -> None:
    item = WorkItemRow("S-0001", "title", "backlog", created=CREATED)
    assert line_of(status_text([item]), "S-0001") == "  S-0001  []  title"
