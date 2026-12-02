"""The store whose rows of a work item hold the times of their flow, up to the clock."""

from dataclasses import replace

from flowgraph.record import Now
from flowgraph.record.store import FindKindRows, Store
from flowgraph.work_item import Kind, WorkItemRow, flow_times


def timed(store: Store, now: Now) -> Store:
    """The store whose rows of a work item each hold their lead time, cycle time and held share.

    The clock is read once per listing; it reads and writes nothing else. A row never started
    holds none, and one in progress is measured to the clock.
    """
    find: FindKindRows = store.find_work_item_rows

    def find_work_item_rows(kind: Kind) -> list[WorkItemRow]:
        rows = find(kind)
        at = now()
        return [
            replace(row, flow=flow_times(row.created, row.started, row.completed, at))
            for row in rows
        ]

    return replace(store, find_work_item_rows=find_work_item_rows)
