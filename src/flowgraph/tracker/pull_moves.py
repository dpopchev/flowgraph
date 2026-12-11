"""The moves a pull takes from the tracker: a counterpart moved to the removed state removes its
item; a drift of a state the record cannot take is asked.

Pure: the drifts found, the rows of the push and the tracker table are given, the moves come
back as data and as text; nothing is read or written here.
"""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import tzinfo

from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, New, shown_at
from flowgraph.tracker.last import Last
from flowgraph.tracker.pull import Pulled
from flowgraph.tracker.push import PushRow

# The fields of a counterpart a pull moves its item by, in the order they are said.
MOVED_FIELDS = ("state",)

# The buckets whose items a removal in the tracker removes.
_OPEN = frozenset({Bucket.BACKLOG.value, Bucket.IN_PROGRESS.value})


@dataclass(frozen=True)
class Removal:
    """An item removed as its counterpart was moved to the removed state: its id, the external
    name, that state, and who changed the counterpart and when, as the tracker says them."""

    id: str
    name: str
    state: str
    by: str
    at: str


@dataclass(frozen=True)
class Moves:
    """What a pull moves: the items removed, and the drifts asked."""

    removed: tuple[Removal, ...] = ()
    asked: tuple[Drift, ...] = ()


def _removable(row: PushRow, rows: Iterable[PushRow]) -> bool:
    """Whether the record takes the removal of the item: in Backlog or started, a Feature with
    no work item of it started or blocked, and none completed under one in Backlog."""
    if row.bucket not in _OPEN:
        return False
    if row.kind != "feature":
        return True
    under = {each.bucket for each in rows if each.under == row.id}
    if Bucket.IN_PROGRESS.value in under:
        return False
    return not (row.bucket == Bucket.BACKLOG.value and Bucket.COMPLETED.value in under)


def _taken(drift: Drift, row: PushRow, rows: Sequence[PushRow], tracker: Tracker) -> Removal | None:
    """The move the record takes for the drift; none when it takes none."""
    removed = tracker.states.get(Bucket.REMOVED.value)
    if drift.field == "state" and drift.tracker == removed and _removable(row, rows):
        return Removal(drift.id, drift.name, drift.tracker, drift.by, drift.at)
    return None


def moves_of(
    found: Iterable[Drift | New],
    rows: Sequence[PushRow],
    tracker: Tracker,
    ids: Collection[str],
) -> Moves:
    """The moves of the state drifts found, one item at a time.

    Given ids, the drift of an item not among them is asked. A counterpart moved to the removed
    state removes an item the record lets go; every other such drift, a completed state among
    them, is asked. An item removed moves no more.
    """
    row_of = {row.id: row for row in rows}
    removed: list[Removal] = []
    asked: list[Drift] = []
    for each in found:
        if not isinstance(each, Drift) or each.field not in MOVED_FIELDS:
            continue
        taken = None if ids and each.id not in ids else _taken(each, row_of[each.id], rows, tracker)
        match taken:
            case Removal():
                removed.append(taken)
            case None:
                asked.append(each)
    gone = {each.id for each in removed}
    return Moves(tuple(removed), tuple(each for each in asked if each.id not in gone))


def removal_reason(each: Removal, zone: tzinfo) -> str:
    """The reason of an item removed: the counterpart, its state, who moved it and when."""
    when = shown_at(each.at, zone)
    return f"{each.name} was moved to {each.state} in the tracker by {each.by} at {when}"


def moves_last(moves: Moves) -> Last:
    """What a pull last took of each counterpart it moved."""
    return {each.name: {"state": each.state} for each in moves.removed}


def moves_lines(moves: Moves) -> list[str]:
    """One tab-separated line per item removed: id, external name, removed, the field."""
    return [f"{each.id}\t{each.name}\tremoved\tstate\n" for each in moves.removed]


def with_moves(pull: Pulled, moves: Moves) -> Pulled:
    """The pull of the text with the drifts the moves ask, every drift asked in id order."""
    asked = sorted((*pull.asked, *moves.asked), key=lambda each: each.id)
    return Pulled(pull.taken, pull.put_back, tuple(asked))
