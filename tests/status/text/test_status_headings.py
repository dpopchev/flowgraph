"""The text of status heads each bucket with its word: Backlog, In Progress, Completed, Removed."""

from datetime import UTC, datetime

import pytest

from flowgraph.status import status_text
from flowgraph.status.buckets import heading
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ROWS = [
    WorkItemRow("S-0001", "title 1", "backlog", created=CREATED),
    WorkItemRow("S-0002", "title 2", "started", created=CREATED),
    WorkItemRow("S-0003", "title 3", "completed", created=CREATED),
    WorkItemRow("S-0004", "title 4", "removed", created=CREATED, reason="not wanted"),
]


def test_each_bucket_of_one_row_is_headed_with_its_word() -> None:
    headings = [
        line for line in status_text(ROWS).splitlines() if line and not line.startswith(" ")
    ]
    assert headings == ["Backlog (1)", "In Progress (1)", "Completed (1)", "Removed (1)"]


def test_the_heading_of_in_progress_is_the_two_words() -> None:
    assert heading("in-progress") == "In Progress"


def test_a_name_that_is_no_bucket_has_no_heading() -> None:
    with pytest.raises(KeyError):
        heading("nowhere")
