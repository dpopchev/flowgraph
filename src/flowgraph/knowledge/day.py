"""The day of a time as a text renderer prints it."""

from datetime import UTC, datetime, tzinfo


def utc_day(at: datetime) -> str:
    """The day of at in UTC, then UTC, as 2026-01-01 UTC."""
    return f"{at.astimezone(UTC).date().isoformat()} UTC"


def zoned_day(at: datetime, zone: tzinfo = UTC) -> str:
    """The day of at in the zone, then the zone's abbreviation, as 2026-01-02 EET."""
    shown = at.astimezone(zone)
    return f"{shown.date().isoformat()} {shown.tzname()}"
