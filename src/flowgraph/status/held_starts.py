"""The places of status that can start now and that no start would refuse for a shared file.

A start is refused when a Task of its work item names a file that a started or blocked work item
names, outside development.shared_paths (development/overlap.py, B-0129). The lines status lists
as able to start are cut by the same check, shared_files of flowgraph.work_item.overlap, so a line
status names is one fgraph start would take (B-0132). A place taken counts as started for the
places after it, as a start of it would make it.
"""

from collections.abc import Iterable, Sequence
from dataclasses import replace

from flowgraph.feature import FeatureRow
from flowgraph.status.rows import BACKLOG
from flowgraph.work_item import STARTED, WorkItemRow
from flowgraph.work_item.overlap import shared_files

type Row = WorkItemRow | FeatureRow
# A place taken: the index of a row, and that of its work item when it is one under a Feature.
type Place = tuple[int, int | None]


def items_of(rows: Iterable[Row]) -> list[WorkItemRow]:
    """The work items of the rows: each one standing alone, and each under a Feature."""
    return [
        item for row in rows for item in (row.work_items if isinstance(row, FeatureRow) else [row])
    ]


def start_item(row: Row) -> WorkItemRow | None:
    """The work item a start of the line takes: the line itself, or a Feature's first in Backlog."""
    if isinstance(row, FeatureRow):
        return next((item for item in row.work_items if item.state == BACKLOG), None)
    return row


def free_places(
    rows: Sequence[Row],
    candidates: Sequence[tuple[Place, WorkItemRow | None]],
    shared: tuple[str, ...],
) -> list[Place]:
    """The places, in order, whose work item shares no file with a started one or an earlier one.

    A place whose work item is not known (a Feature listed with none of its work items) is free.
    """
    items = items_of(rows)
    taken: set[str] = set()
    free: list[Place] = []
    for place, item in candidates:
        if item is None:
            free.append(place)
            continue
        now = [replace(each, state=STARTED) if each.id in taken else each for each in items]
        if not shared_files(now, item, shared):
            free.append(place)
            taken.add(item.id)
    return free
