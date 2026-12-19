"""The outside items in progress, as status lists them after In Progress (S-0363).

Pure: the snapshot of the last pull, the top and the time of the run are given; no file is read
and no clock, so the block is the same bytes at one time.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from flowgraph.snapshot import Snapshot, snapshot_table

# The heading of the block; the key of the JSON that holds the same items is `outside`.
OUTSIDE_HEADING = "Outside in progress"


@dataclass(frozen=True)
class Outside:
    """The snapshot of the last pull, none when no pull kept one, and the time of the run its age
    runs to."""

    snapshot: Snapshot | None
    at: datetime


def age_text(elapsed: timedelta) -> str:
    """The age in its largest whole unit: 2d, 23h or 5m; under 1m for less, or a time ahead."""
    minutes = int(elapsed.total_seconds() // 60)
    if minutes < 1:
        return "under 1m"
    if minutes < 60:
        return f"{minutes}m"
    if minutes < 24 * 60:
        return f"{minutes // 60}h"
    return f"{minutes // (24 * 60)}d"


def outside_block(snapshot: Snapshot | None, top: int | None, at: datetime) -> str:
    """The block of the snapshot: `Outside in progress (N), seen AGE ago`, a line each of the
    external name, type, state, title and who changed it last, the first `top` as seen, then
    `  ... N more`; every item with no top. The heading counts all and its age runs from the
    time of the read to `at`. No snapshot is no text; an empty one is the heading alone."""
    if snapshot is None:
        return ""
    shown = snapshot.items if top is None else snapshot.items[:top]
    heading = (
        f"{OUTSIDE_HEADING} ({len(snapshot.items)}), seen {age_text(at - snapshot.seen_at)} ago\n"
    )
    lines = "".join(
        f"  {each.name}  {each.type}  {each.state}  {each.title}  {each.changed_by}\n"
        for each in shown
    )
    more = len(snapshot.items) - len(shown)
    return f"{heading}{lines}" + (f"  ... {more} more\n" if more else "")


def outside_json(snapshot: Snapshot | None, top: int | None = None) -> dict[str, Any] | None:
    """The snapshot as the JSON of status holds it: the `seen_at` time as text, the `count` of all
    and the `items`, the first `top` or every one; None for no snapshot."""
    if snapshot is None:
        return None
    table = snapshot_table(snapshot)
    items = table["items"] if top is None else table["items"][:top]
    return {"seen_at": snapshot.seen_at.isoformat(), "count": len(snapshot.items), "items": items}
