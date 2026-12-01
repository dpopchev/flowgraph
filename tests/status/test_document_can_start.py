"""Status JSON: `can_start` lists the lines able to start, `next_to_start` the first."""

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.status.document import status_json
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def story(item: int, *, can_start: bool = False) -> WorkItemRow:
    """A Story in Backlog of that number, able to start now or not."""
    return WorkItemRow(
        f"S-{item:04}", "a title", "backlog", created=CREATED, next_to_start=can_start
    )


def document(*rows: WorkItemRow) -> dict[str, Any]:
    """The document of the rows, parsed."""
    return json.loads(status_json(rows))


def test_can_start_lists_the_ids_that_can_start_in_the_order_given() -> None:
    listed = document(story(1, can_start=True), story(2), story(3, can_start=True))
    assert listed["can_start"] == ["S-0001", "S-0003"]


def test_can_start_is_empty_when_no_line_can_start() -> None:
    assert document(story(1), story(2))["can_start"] == []


def test_next_to_start_is_the_first_id_that_can_start() -> None:
    listed = document(story(1), story(2, can_start=True), story(3, can_start=True))
    assert listed["next_to_start"] == "S-0002"


def test_next_to_start_is_null_when_no_line_can_start() -> None:
    assert document(story(1))["next_to_start"] is None
