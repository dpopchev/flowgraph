"""The heading of In Progress under limits.started: the work items started against the limit."""

from datetime import UTC, datetime

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.buckets import BACKLOG_BUCKET, IN_PROGRESS_BUCKET
from flowgraph.status.headed import Limited, headed, started_count
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

DAY0 = datetime(2026, 1, 1, tzinfo=UTC)


def item(number: int, state: str) -> WorkItemRow:
    """A work item of that number in that state."""
    return WorkItemRow(f"S-{number:04}", "t", state, created=DAY0)


def test_the_started_work_items_are_written_against_the_limit() -> None:
    assert headed(IN_PROGRESS_BUCKET, 2, Limited(2, 3)) == "In Progress (2/3)"


def test_a_blocked_work_item_is_not_counted() -> None:
    rows = [item(1, "started"), item(2, "blocked")]
    assert started_count(rows) == 1


def test_a_work_item_under_a_feature_is_counted() -> None:
    feature = FeatureRow("F-0001", "f", "in-progress", 0, 1, started=[item(1, "started")])
    assert started_count([feature]) == 1


def test_the_backlog_heading_is_unchanged_under_a_limit() -> None:
    assert headed(BACKLOG_BUCKET, 2, Limited(1, 3)) == "Backlog (2)"


def test_with_no_limit_the_heading_is_the_plain_count() -> None:
    assert headed(IN_PROGRESS_BUCKET, 2, None) == "In Progress (2)"


def test_past_the_limit_it_is_written_as_it_is() -> None:
    assert headed(IN_PROGRESS_BUCKET, 4, Limited(4, 3)) == "In Progress (4/3)"
