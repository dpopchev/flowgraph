"""The zone the times fgraph prints in text are shown in: `[time] zone` of config.toml.

`time.zone` is an IANA name, as Europe/Sofia; left out, every time is shown in UTC (the Decision
on S-0277). Times stay stored in UTC. The table is a strict, closed model: this module cannot
import `flowgraph.record.config`, which imports it.
"""

from dataclasses import dataclass
from datetime import UTC, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, field_validator

# The key that names the zone, as a refusal and a listing name it.
TIME_ZONE = "time.zone"

# What the key takes.
ZONE_TAKEN = "an IANA time zone name, as Europe/Sofia"

# What each key takes, by its dotted name.
TAKES = {TIME_ZONE: ZONE_TAKEN}


@dataclass(frozen=True)
class TimeZone:
    """The zone of the configuration: its tzinfo, and its name as written, none when unset."""

    zone: tzinfo
    name: str | None


# The zone of a record that names none.
UTC_ZONE = TimeZone(UTC, None)


class TimeTable(BaseModel):
    """What `[time]` holds; a key left out is none, which is UTC."""

    model_config = ConfigDict(extra="forbid", strict=True)

    zone: str | None = None

    @field_validator("zone", mode="plain")
    @classmethod
    def _checked(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError(ZONE_TAKEN)
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise ValueError(ZONE_TAKEN) from error
        return value


def make_time_zone(table: TimeTable) -> TimeZone:
    """The zone the table names, UTC with no name when it names none."""
    return UTC_ZONE if table.zone is None else TimeZone(ZoneInfo(table.zone), table.zone)
