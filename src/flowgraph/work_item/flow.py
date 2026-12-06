"""The times of the flow of a work item: its lead time, its cycle time and its held share.

Pure, no I/O and no clock of its own: the store that reads the clock gives it. The record keeps
the created, the started and the completed time to the second, and of a block only the since of
the one open now, which the unblock drops, so the held share is the wait in the Backlog before
the start, never the time blocked.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class FlowTimes:
    """The lead time from the creation to the end, the cycle time from the start to the end and
    the held share: the share of the lead time spent in the Backlog before the start, 0 to 1."""

    lead: timedelta
    cycle: timedelta
    held_share: float


def span_text(span: timedelta) -> str:
    """A time by its largest whole unit: `4d`, `5h` or `12m`, `0m` under a minute."""
    minutes = int(span.total_seconds()) // 60
    for unit, size in (("d", 1440), ("h", 60)):
        if minutes >= size:
            return f"{minutes // size}{unit}"
    return f"{minutes}m"


def flow_times(
    created: datetime, started: datetime | None, completed: datetime | None, now: datetime
) -> FlowTimes | None:
    """The times of a work item, none for one never started; it ends at completed, else at now.

    A time before the one it is measured from counts as nothing, so 0 <= cycle <= lead holds.
    """
    if started is None:
        return None
    end = completed if completed is not None else now
    lead = max(end - created, timedelta(0))
    cycle = min(max(end - started, timedelta(0)), lead)
    held = round((lead - cycle) / lead, 2) if lead else 0.0
    return FlowTimes(lead, cycle, held)
