"""A counterpart the read of the area did not return is gone, pure: its rows and what is seen."""

import pytest

from flowgraph.tracker.drift import Drift, DriftRow, Gone, drifts_of
from flowgraph.tracker.port import ExternalName
from tests.tracker.test_drift import LAST, ROW, TRACKER, seen

ELSEWHERE = ExternalName("AB#99")


def row(item: str, name: str, bucket: str | None) -> DriftRow:
    """A row of the record under that id, counterpart and bucket."""
    return DriftRow(item, name, "A story", "text", bucket)


@pytest.mark.parametrize("bucket", ["backlog", "in-progress"])
def test_an_open_item_whose_counterpart_was_not_read_is_gone(bucket: str) -> None:
    rows = [row("S-0001", "AB#7", bucket)]
    assert drifts_of(rows, LAST, [seen(name=ELSEWHERE)], TRACKER) == (Gone("S-0001", "AB#7"),)


@pytest.mark.parametrize("bucket", ["backlog", "in-progress"])
def test_an_open_feature_whose_counterpart_was_not_read_is_gone(bucket: str) -> None:
    rows = [row("F-0001", "AB#1", bucket)]
    assert drifts_of(rows, LAST, [seen(name=ELSEWHERE)], TRACKER) == (Gone("F-0001", "AB#1"),)


@pytest.mark.parametrize("bucket", ["completed", "removed", None])
def test_a_completed_or_removed_item_whose_counterpart_was_not_read_is_not_judged(
    bucket: str | None,
) -> None:
    rows = [row("S-0001", "AB#7", bucket)]
    assert drifts_of(rows, LAST, [seen(name=ELSEWHERE)], TRACKER) == ()


def test_a_read_that_returned_nothing_makes_each_open_item_gone() -> None:
    rows = [row("S-0002", "AB#8", "backlog"), ROW]
    assert drifts_of(rows, LAST, [], TRACKER) == (Gone("S-0001", "AB#7"), Gone("S-0002", "AB#8"))


def test_a_read_that_returned_nothing_judges_no_completed_item() -> None:
    rows = [row("S-0001", "AB#7", "completed"), row("S-0002", "AB#8", "removed")]
    assert drifts_of(rows, LAST, [], TRACKER) == ()


def test_a_counterpart_that_was_read_is_never_gone() -> None:
    found = drifts_of([ROW], LAST, [seen("Edited")], TRACKER)
    assert [each for each in found if isinstance(each, Gone)] == []


def test_the_gone_follow_the_drifts_of_the_counterparts_read() -> None:
    rows = [row("S-0001", "AB#8", "backlog"), row("S-0002", "AB#7", "in-progress")]
    found = drifts_of(rows, LAST, [seen("Edited")], TRACKER)
    assert found == (
        Drift("S-0002", "AB#7", "title", "A story", "Edited", "Ada", "2026-12-11T10:00:00Z"),
        Gone("S-0001", "AB#8"),
    )
