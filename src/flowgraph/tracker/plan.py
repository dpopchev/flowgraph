"""The plan of the counterparts of a record in its tracker: one line per Feature and work item.

A pure core: it is given the items of the record as plain rows and the tracker table of the
configuration, and says what each counterpart would be. It makes no call and reads no file.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import TRACKER_NAME, tracker_state, tracker_type
from flowgraph.record.tracker import Tracker
from flowgraph.work_kind import WorkKind

# What a column holds when its key is unset.
UNSET = "-"

# The kinds of node of the record that have a counterpart, a Feature first.
KINDS = tuple(WorkKind)


@dataclass(frozen=True)
class PlanRow:
    """An item of the record the plan covers: its id, its kind and its bucket."""

    id: str
    kind: str
    bucket: str | None


def _line(row: PlanRow, tracker: Tracker) -> str:
    """The line of an item: its id, type, state, tag, area and iteration, a tab between.

    Raises ConfigError naming the key to set when its kind has no type or its bucket no state.
    """
    if row.kind not in tracker.types:
        raise ConfigError(
            f"no type is set for {row.id}, a {row.kind}: set {tracker_type(row.kind)}"
        )
    if row.bucket is None:
        raise ConfigError(f"{row.id} is in no bucket, so no state is set for it")
    if row.bucket not in tracker.states:
        raise ConfigError(
            f"no state is set for {row.id}, in {row.bucket}: set {tracker_state(row.bucket)}"
        )
    type_, state = tracker.types[row.kind], tracker.states[row.bucket]
    columns = (
        row.id,
        type_,
        state,
        tracker.tags.get(row.kind, UNSET),
        tracker.area or UNSET,
        tracker.iteration or UNSET,
    )
    return "\t".join(columns) + "\n"


def plan_text(rows: Iterable[PlanRow], tracker: Tracker) -> str:
    """The plan: one line per item, the columns of `_line`; the Features first, then the rest by id.

    Raises ConfigError naming the key to set when the record names no tracker, or names no type
    for the kind of an item or no state for its bucket; nothing is printed then.
    """
    if tracker.name is None:
        raise ConfigError(f"no tracker is set: set {TRACKER_NAME} with fgraph config set")
    ordered = sorted(rows, key=lambda row: (row.kind != WorkKind.FEATURE, row.id))
    return "".join(_line(row, tracker) for row in ordered)
