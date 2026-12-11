"""The plan of the counterparts of a record in its tracker: one line per Feature and work item.

A pure core: it is given the items of the record as plain rows and the tracker table of the
configuration, and says what each counterpart would be. It makes no call and reads no file.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from flowgraph.record.config import TRACKER_NAME, ConfigError, Tracker, tracker_type

# The kinds of node of the record that have a counterpart, a Feature first.
KINDS = ("feature", "story", "upkeep", "bug", "spike")


@dataclass(frozen=True)
class PlanRow:
    """An item of the record the plan covers: its id, its kind and its bucket."""

    id: str
    kind: str
    bucket: str | None


def plan_text(rows: Iterable[PlanRow], tracker: Tracker) -> str:
    """The plan: one line per item, its id then its type, the Features then the work items by id.

    Raises ConfigError naming the key to set when the record names no tracker, or names no type
    for the kind of an item; nothing is printed then.
    """
    if tracker.name is None:
        raise ConfigError(f"no tracker is set: set {TRACKER_NAME} with fgraph config set")
    ordered = sorted(rows, key=lambda row: (row.kind != "feature", row.id))
    for row in ordered:
        if row.kind not in tracker.types:
            raise ConfigError(
                f"no type is set for {row.id}, a {row.kind}: set {tracker_type(row.kind)}"
            )
    return "".join(f"{row.id}\t{tracker.types[row.kind]}\n" for row in ordered)
