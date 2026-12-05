"""The head of a frame of watch: the progress of the rows status lists and the time of the frame."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.frame import Progress, frame_head, record_progress
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
DONE = WorkItemRow("S-0001", "a done title", "completed", "abc1234", created=CREATED)
BEGUN = WorkItemRow("S-0002", "a begun title", "started", created=CREATED)
WAITING = WorkItemRow("S-0003", "a waiting title", "backlog", created=CREATED)
GONE = WorkItemRow("S-0004", "a gone title", "removed", created=CREATED)
UNDER_GONE = WorkItemRow("S-0005", "gone under", "removed", parent="F-0001", created=CREATED)
FEATURE = FeatureRow("F-0001", "a feature title", "in-progress", 2, 5)


def test_no_row_is_no_progress() -> None:
    assert record_progress([]) == Progress(0, 0)


def test_a_completed_a_started_and_a_backlog_row_are_one_of_three() -> None:
    assert record_progress([DONE, BEGUN, WAITING]) == Progress(1, 3)


def test_a_removed_row_is_not_held() -> None:
    assert record_progress([DONE, GONE]) == Progress(1, 1)


def test_a_feature_adds_its_own_count() -> None:
    assert record_progress([FEATURE]) == Progress(2, 5)


def test_a_feature_beside_a_row_standing_alone_sums_both() -> None:
    assert record_progress([FEATURE, DONE, BEGUN]) == Progress(3, 7)


def test_a_removed_row_under_a_feature_adds_nothing() -> None:
    assert record_progress([FEATURE, UNDER_GONE]) == record_progress([FEATURE])


def test_the_head_is_the_progress_then_the_time_and_the_record_of_the_frame() -> None:
    at = datetime(2026, 1, 1, 12, 30, 5, tzinfo=UTC)
    head = frame_head(Progress(1, 3), at, Path("/a/project/.fgraph"))
    assert head == "1/3 W  2026-01-01 12:30:05+00:00\nrecord: /a/project/.fgraph\n"
