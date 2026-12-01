"""The JSON document of status holds the times of the flow of a work item, or null."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.document import status_json
from flowgraph.work_item import FlowTimes, WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
FLOW = FlowTimes(timedelta(days=4), timedelta(days=3), 0.25)


def story(flow: FlowTimes | None) -> WorkItemRow:
    """A Story started, with the times given."""
    return WorkItemRow("S-0001", "a title", "started", created=CREATED, flow=flow)


def only(row: WorkItemRow | FeatureRow) -> dict[str, Any]:
    """The one item of the document of the row, whatever its bucket."""
    buckets = json.loads(status_json([row]))["buckets"]
    return next(item for each in buckets for item in each["items"])


def test_a_work_item_with_a_flow_holds_the_three_keys() -> None:
    assert only(story(FLOW))["flow"] == {
        "cycle_seconds": 259200,
        "held_share": 0.25,
        "lead_seconds": 345600,
    }


def test_a_work_item_without_a_flow_holds_null() -> None:
    assert only(story(None))["flow"] is None


def test_a_work_item_under_a_feature_holds_its_own() -> None:
    feature = FeatureRow("F-0001", "a feature", "in-progress", 0, 1, work_items=[story(FLOW)])
    assert only(feature)["work_items"][0]["flow"]["lead_seconds"] == 345600
