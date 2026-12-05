"""The text of status for a work item and a Feature in Backlog: the line of what it depends on
opens with `--`."""

from datetime import UTC, datetime

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status import status_text
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def test_a_work_item_in_backlog_that_depends_on_another_has_the_dashes_on_its_line() -> None:
    row = WorkItemRow("S-0002", "a title", "backlog", created=CREATED, waits_for=["S-0001"])
    assert status_text([row]).splitlines()[1:3] == [
        "~ S-0002  []  a title",
        "  -- depends on S-0001",
    ]


def test_a_feature_in_backlog_that_depends_on_another_has_the_dashes_on_its_line() -> None:
    row = FeatureRow("F-0001", "a feature", "backlog", 0, 1, waits_for=["S-0001"])
    assert status_text([row]).splitlines()[1:3] == [
        "~ F-0001  [1 W]  a feature",
        "  -- depends on S-0001",
    ]


def test_a_blocked_work_item_keeps_its_waiting_line_without_dashes() -> None:
    row = WorkItemRow(
        "S-0002",
        "a title",
        "blocked",
        created=CREATED,
        started=CREATED,
        block_reason="no key",
        waiting_on="developer",
    )
    assert "  waiting on developer: no key" in status_text([row]).splitlines()
