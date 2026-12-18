"""The snapshot: the outside items in progress that the last fgraph tracker pull read, with the
time of the read, as the file local/outside.toml keeps them (S-0363).

Pure: the types, the table the file holds and the snapshot a table makes; nothing is read or
written here, see flowgraph.tracker.snapshot_file. It stands beside flowgraph.tracker, not in it:
status lists the snapshot, and the package tracker imports status.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

# The keys of the file: the time of the read, and a table of each outside item.
SEEN = "seen"
ITEMS = "items"
FIELDS = ("name", "type", "state", "title", "changed_by")


@dataclass(frozen=True)
class OutsideItem:
    """An outside item in progress: its external name, its type, its state, its title and who
    changed it last, as the tracker gives them, as text."""

    name: str
    type: str
    state: str
    title: str
    changed_by: str


class SnapshotError(ValueError):
    """A table that is no snapshot."""


@dataclass(frozen=True)
class Snapshot:
    """The outside items in progress a pull read, in the order seen, and when it read them."""

    seen_at: datetime
    items: tuple[OutsideItem, ...]


def snapshot_table(snapshot: Snapshot) -> dict[str, Any]:
    """The table the file holds: the time and, for each item, its five fields as text."""
    return {
        SEEN: snapshot.seen_at,
        ITEMS: [
            {
                "name": each.name,
                "type": each.type,
                "state": each.state,
                "title": each.title,
                "changed_by": each.changed_by,
            }
            for each in snapshot.items
        ],
    }


def make_snapshot(table: Mapping[str, Any]) -> Snapshot:
    """The snapshot the table holds. Raises SnapshotError when its time is no time with a zone or
    an item lacks a field or holds one that is no text."""
    seen = table.get(SEEN)
    if not isinstance(seen, datetime) or seen.tzinfo is None:
        raise SnapshotError(f"{SEEN} is no time with a zone")
    held = table.get(ITEMS, [])
    if not isinstance(held, list) or not all(
        isinstance(each, dict) and all(isinstance(each.get(key), str) for key in FIELDS)
        for each in held
    ):
        raise SnapshotError(f"{ITEMS} holds an item with no {', '.join(FIELDS)} as text")
    return Snapshot(seen, tuple(OutsideItem(*(each[key] for key in FIELDS)) for each in held))
