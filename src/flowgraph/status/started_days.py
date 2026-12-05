"""The store whose rows in progress hold the whole days since their start, up to the clock."""

from dataclasses import replace
from datetime import datetime

from flowgraph.record import Now
from flowgraph.record.layers import Limit, Unlimited
from flowgraph.store.store import FindKindRows, Store
from flowgraph.work_item import IN_PROGRESS, Kind, WorkItemRow


def whole_days(started: datetime | None, now: datetime) -> int | None:
    """The whole 24-hour periods from the start to the clock, never negative; none for no start."""
    return None if started is None else max((now - started).days, 0)


def day_counted(store: Store, limit: Limit, now: Now) -> Store:
    """The store whose rows started or blocked each hold the whole days since their start.

    The store itself, the clock never read, for an unset limit; the clock is read once per
    listing.
    """
    if isinstance(limit, Unlimited):
        return store
    find: FindKindRows = store.find_work_item_rows

    def find_work_item_rows(kind: Kind) -> list[WorkItemRow]:
        rows = find(kind)
        at = now()
        return [
            replace(row, started_days=whole_days(row.started, at))
            if row.state in IN_PROGRESS
            else row
            for row in rows
        ]

    return replace(store, find_work_item_rows=find_work_item_rows)
