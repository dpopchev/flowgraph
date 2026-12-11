"""The day of a time in the zone of the configuration, then the zone's abbreviation (S-0277)."""

from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from flowgraph.knowledge import zoned_day

pytestmark = pytest.mark.model

SOFIA = ZoneInfo("Europe/Sofia")


def test_a_utc_time_gives_its_day_then_utc() -> None:
    assert zoned_day(datetime(2026, 1, 1, 12, 30, tzinfo=UTC)) == "2026-01-01 UTC"


def test_a_winter_time_in_sofia_gives_the_next_day_then_eet() -> None:
    assert zoned_day(datetime(2026, 1, 1, 23, 30, tzinfo=UTC), SOFIA) == "2026-01-02 EET"


def test_a_summer_time_in_sofia_gives_the_next_day_then_eest() -> None:
    assert zoned_day(datetime(2026, 7, 1, 23, 30, tzinfo=UTC), SOFIA) == "2026-07-02 EEST"


def test_a_time_at_another_offset_gives_the_day_in_utc() -> None:
    late = datetime(2026, 1, 1, 23, 30, tzinfo=timezone(timedelta(hours=-2)))
    assert zoned_day(late) == "2026-01-02 UTC"
