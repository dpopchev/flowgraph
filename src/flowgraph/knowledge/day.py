"""The day of a time as a text renderer prints it."""

from datetime import UTC, datetime


def utc_day(at: datetime) -> str:
    """The day of at in UTC, then UTC, as 2026-01-01 UTC."""
    return f"{at.astimezone(UTC).date().isoformat()} UTC"
