"""The head of a frame of watch in the zone of the configuration (S-0277)."""

from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from flowgraph.status.frame import Progress, frame_head

pytestmark = pytest.mark.view

AT = datetime(2026, 1, 1, 23, 30, 5, tzinfo=UTC)
RECORD = Path("/a/project/.fgraph")


def test_the_head_in_sofia_is_the_time_there_with_its_offset() -> None:
    head = frame_head(Progress(1, 3), AT, RECORD, ZoneInfo("Europe/Sofia"))
    assert head == "1/3 W  2026-01-02 01:30:05+02:00\nrecord: /a/project/.fgraph\n"


def test_the_head_in_utc_keeps_its_zero_offset() -> None:
    head = frame_head(Progress(1, 3), AT, RECORD, UTC)
    assert head == "1/3 W  2026-01-01 23:30:05+00:00\nrecord: /a/project/.fgraph\n"
