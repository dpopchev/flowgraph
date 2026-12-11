"""The text of fgraph knowledge lists the day of a line in the zone of the configuration."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry, knowledge_text

pytestmark = pytest.mark.view

LATE = datetime(2026, 1, 1, 23, 30, tzinfo=UTC)
SOFIA = ZoneInfo("Europe/Sofia")


def test_an_entry_noted_late_in_utc_is_listed_on_the_next_day_in_sofia() -> None:
    entry = KnowledgeEntry("S-0001", "finding", LATE, "a text")
    assert knowledge_text([entry], None, None, zone=SOFIA) == (
        "2026-01-02 EET  finding  S-0001  a text\n"
    )


def test_an_entry_noted_late_in_utc_is_listed_on_its_day_in_utc_with_no_zone() -> None:
    entry = KnowledgeEntry("S-0001", "finding", LATE, "a text")
    assert knowledge_text([entry], None, None) == "2026-01-01 UTC  finding  S-0001  a text\n"
