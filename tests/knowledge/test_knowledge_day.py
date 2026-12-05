"""The day of a time as a text renderer prints it: the day in UTC, then UTC."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from flowgraph.knowledge import utc_day

pytestmark = pytest.mark.model


def test_a_utc_time_gives_its_day_then_utc() -> None:
    assert utc_day(datetime(2026, 1, 1, 12, 30, tzinfo=UTC)) == "2026-01-01 UTC"


def test_a_time_at_another_offset_gives_the_day_in_utc() -> None:
    late = datetime(2026, 1, 1, 23, 30, tzinfo=timezone(timedelta(hours=-2)))
    assert utc_day(late) == "2026-01-02 UTC"
