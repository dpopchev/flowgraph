"""The block of the outside items in progress that status lists after In Progress (S-0363).

Pure: the snapshot, the top and the time given are all it reads; no clock and no file.
"""

import json
from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.snapshot import OutsideItem, Snapshot
from flowgraph.status import same_top, status_text
from flowgraph.status.document import status_json, status_short_json
from flowgraph.status.outside import age_text, outside_block
from flowgraph.status.tops import Tops
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

SEEN = datetime(2026, 12, 19, 9, 0, tzinfo=UTC)
LATER = SEEN + timedelta(hours=3, minutes=20)
SEVEN = Snapshot(
    SEEN,
    tuple(
        OutsideItem(f"AB#{n}", "Impediment", "Doing", f"Outside work {n}", "Ada")
        for n in range(10, 17)
    ),
)
STARTED = [WorkItemRow("S-0001", "first", "started", created=SEEN)]


def test_the_block_is_headed_with_its_count_and_the_age_of_the_read() -> None:
    assert (
        outside_block(SEVEN, None, LATER).splitlines()[0] == "Outside in progress (7), seen 3h ago"
    )


def test_a_line_is_the_name_type_state_title_and_who_changed_it() -> None:
    assert outside_block(SEVEN, None, LATER).splitlines()[1] == (
        "  AB#10  Impediment  Doing  Outside work 10  Ada"
    )


def test_a_top_lists_the_first_lines_then_how_many_more() -> None:
    lines = outside_block(SEVEN, 5, LATER).splitlines()
    assert (len(lines), lines[5], lines[6]) == (
        7,
        "  AB#14  Impediment  Doing  Outside work 14  Ada",
        "  ... 2 more",
    )


def test_no_top_lists_every_line() -> None:
    assert len(outside_block(SEVEN, None, LATER).splitlines()) == 8


def test_an_empty_snapshot_says_none_seen_and_how_long_ago() -> None:
    assert outside_block(Snapshot(SEEN, ()), 5, LATER) == "Outside in progress (0), seen 3h ago\n"


def test_no_snapshot_is_no_block() -> None:
    assert outside_block(None, 5, LATER) == ""


@pytest.mark.parametrize(
    ("elapsed", "age"),
    [
        (timedelta(seconds=59), "under 1m"),
        (timedelta(minutes=5), "5m"),
        (timedelta(hours=23, minutes=59), "23h"),
        (timedelta(days=2, hours=5), "2d"),
        (timedelta(seconds=-30), "under 1m"),
    ],
)
def test_the_age_is_in_the_largest_whole_unit(elapsed: timedelta, age: str) -> None:
    assert age_text(elapsed) == age


def test_the_block_stands_after_in_progress_and_before_completed() -> None:
    block = outside_block(SEVEN, 5, LATER)
    text = status_text(STARTED, same_top(5), outside=block, started_most=3)
    assert text.splitlines()[:2] == ["Backlog (0)", "In Progress (1/3)"]
    assert text.index("Outside in progress (7)") > text.index("In Progress (1/3)")
    assert text.index("Outside in progress (7)") < text.index("Completed (0)")


def test_in_progress_keeps_its_count_of_the_record_with_seven_outside_items() -> None:
    text = status_text(STARTED, same_top(5), outside=outside_block(SEVEN, 5, LATER), started_most=3)
    assert "In Progress (1/3)\n" in text


def test_a_bucket_not_shown_takes_the_block_with_it() -> None:
    text = status_text(STARTED, same_top(5), {"backlog"}, outside=outside_block(SEVEN, 5, LATER))
    assert "Outside" not in text


def test_the_json_holds_the_time_the_count_and_every_item_under_the_key_outside() -> None:
    held = json.loads(status_json([], outside=SEVEN))["outside"]
    assert (held["seen_at"], held["count"], len(held["items"]), held["items"][0]) == (
        "2026-12-19T09:00:00+00:00",
        7,
        7,
        {
            "name": "AB#10",
            "type": "Impediment",
            "state": "Doing",
            "title": "Outside work 10",
            "changed_by": "Ada",
        },
    )


def test_the_json_of_no_snapshot_holds_null() -> None:
    assert json.loads(status_json([]))["outside"] is None


def test_the_short_json_lists_the_top_and_counts_all() -> None:
    tops = Tops(5, None, 5, 5, 5, 5, 2)
    held = json.loads(status_short_json([], tops, outside=SEVEN))["outside"]
    assert (held["count"], len(held["items"])) == (7, 2)


def test_a_feature_row_does_not_change_the_block() -> None:
    row = FeatureRow("F-0001", "a feature", "in-progress", 0, 0)
    text = status_text([row], same_top(5), outside="Outside in progress (1), seen 1m ago\n")
    assert text.count("Outside in progress") == 1
