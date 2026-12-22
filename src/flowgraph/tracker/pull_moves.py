"""The moves a pull takes from the tracker: under the resolution tracker a counterpart moved to
the removed state removes its item, the blocked tag put on or taken off blocks or unblocks its
started work item under every one; any other drift of a state or of the tag, a removal under ask
or record among them, is put back or asked by the resolution.

Pure: the drifts found, the rows of the push and the tracker table are given, the moves come
back as data and as text; nothing is read or written here.
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import tzinfo
from typing import assert_never

from flowgraph.record.config_file import Resolution
from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker, reads_as
from flowgraph.tracker.drift import Drift, DriftRow, Found, New, shown_at
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.last import Last, flag
from flowgraph.tracker.port import Seen, Step
from flowgraph.tracker.pull import Pulled, answered
from flowgraph.tracker.push import PushRow
from flowgraph.tracker.step import steps_of
from flowgraph.work_kind import WorkKind

# The fields of a counterpart a pull moves its item by, in the order they are said.
MOVED_FIELDS = (DriftField.STATE, DriftField.BLOCKED)

# The buckets whose items a removal in the tracker removes.
_OPEN = frozenset({Bucket.BACKLOG.value, Bucket.IN_PROGRESS.value})

# What a block taken from the tracker waits on.
WAITING_ON = "the tracker"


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
class Blocking:
    """A started work item blocked, or unblocked, as the blocked tag was put on its counterpart
    or taken off: its id, the external name, whether it is blocked, who and when."""

    id: str
    name: str
    blocked: bool
    by: str
    at: str


@dataclass(frozen=True)
class StepBack:
    """A counterpart put back to the state and the tag of its item: the item's id, the fields
    that drifted, and the step that writes them."""

    id: str
    fields: tuple[str, ...]
    step: Step


@dataclass(frozen=True)
class Moves:
    """What a pull moves: the items removed, the items blocked or unblocked, the counterparts
    put back to the state and the tag of their items, and the drifts asked."""

    removed: tuple[Removal, ...] = ()
    blocks: tuple[Blocking, ...] = ()
    put_back: tuple[StepBack, ...] = ()
    asked: tuple[Drift, ...] = ()


def _removable(row: PushRow, rows: Iterable[PushRow]) -> bool:
    """Whether the record takes the removal of the item: in Backlog or started, a Feature with
    no work item of it started or blocked, and none completed under one in Backlog."""
    if row.bucket not in _OPEN:
        return False
    if row.kind != WorkKind.FEATURE:
        return True
    under = {each.bucket for each in rows if each.under == row.id}
    if Bucket.IN_PROGRESS.value in under:
        return False
    return not (row.bucket == Bucket.BACKLOG.value and Bucket.COMPLETED.value in under)


def _taken(
    drift: Drift, row: PushRow, rows: Sequence[PushRow], tracker: Tracker, resolution: Resolution
) -> Removal | Blocking | None:
    """The move the record takes for the drift; none when it takes none. A removal is taken
    under the resolution tracker alone, the blocked tag under every one."""
    removed = reads_as(tracker, drift.tracker, Bucket.REMOVED.value)
    gone = drift.field == DriftField.STATE and removed and _removable(row, rows)
    if gone and resolution is Resolution.TRACKER:
        return Removal(drift.id, drift.name, drift.tracker, drift.by, drift.at)
    started = row.kind != WorkKind.FEATURE and row.bucket == Bucket.IN_PROGRESS.value
    if drift.field == DriftField.BLOCKED and started:
        return Blocking(drift.id, drift.name, drift.tracker == flag(True), drift.by, drift.at)
    return None


def moves_of(
    found: Iterable[Found],
    rows: Sequence[PushRow],
    tracker: Tracker,
    resolution: Resolution,
    ids: Collection[str],
) -> Moves:
    """The moves of the state and blocked drifts found, one item at a time.

    Given ids, the drift of an item not among them is asked. Under the resolution tracker a
    counterpart moved to the removed state removes an item the record lets go; the blocked tag
    blocks or unblocks a started work item under every resolution; every other such drift, a
    removal under record or ask, a Feature's tag and a completed state among them, is put back
    under the resolution record and asked under tracker and ask. An item removed moves no more.
    """
    row_of = {row.id: row for row in rows}
    removed: list[Removal] = []
    blocks: list[Blocking] = []
    back: dict[str, list[str]] = {}
    asked: list[Drift] = []
    for each in found:
        if not isinstance(each, Drift) or each.field not in MOVED_FIELDS:
            continue
        named = not ids or each.id in ids
        taken = _taken(each, row_of[each.id], rows, tracker, resolution) if named else None
        match taken:
            case Removal():
                removed.append(taken)
            case Blocking():
                blocks.append(taken)
            case None if named and resolution is Resolution.RECORD:
                back.setdefault(each.id, []).append(each.field)
            case None:
                asked.append(each)
            case _ as unreachable:
                assert_never(unreachable)
    gone = {each.id for each in removed}
    blocked = {each.id: each.blocked for each in blocks if each.id not in gone}
    return Moves(
        tuple(removed),
        tuple(each for each in blocks if each.id not in gone),
        tuple(
            StepBack(item, tuple(fields), _step(row_of[item], blocked, tracker))
            for item, fields in back.items()
            if item not in gone
        ),
        tuple(each for each in asked if each.id not in gone),
    )


def _step(row: PushRow, blocked: Mapping[str, bool], tracker: Tracker) -> Step:
    """The step that puts the counterpart back to its item, blocked as the pull leaves it."""
    (step,) = steps_of(None, [replace(row, blocked=blocked.get(row.id, row.blocked))], tracker)
    return step


def removal_reason(each: Removal, zone: tzinfo) -> str:
    """The reason of an item removed: the counterpart, its state, who moved it and when."""
    when = shown_at(each.at, zone)
    return f"{each.name} was moved to {each.state} in the tracker by {each.by} at {when}"


def block_reason(each: Blocking, tag: str, zone: tzinfo) -> str:
    """The reason of an item blocked: the counterpart, the tag, who put it on and when."""
    return f"{each.name} was tagged {tag} in the tracker by {each.by} at {shown_at(each.at, zone)}"


def moves_last(moves: Moves, put_back: Iterable[StepBack]) -> Last:
    """What a pull last wrote or took of each counterpart it moved, or put back of those given."""
    last: Last = {each.name: {DriftField.STATE: each.state} for each in moves.removed}
    last |= {each.name: {DriftField.BLOCKED: flag(each.blocked)} for each in moves.blocks}
    last |= {
        str(each.step.name): {
            DriftField.STATE: each.step.state,
            DriftField.BLOCKED: flag(each.step.blocked),
        }
        for each in put_back
    }
    return last


def moves_lines(moves: Moves, put_back: Iterable[StepBack]) -> list[str]:
    """One tab-separated line per item removed, blocked, unblocked, or put back of those given:
    id, external name, what was done, the fields."""
    field = DriftField
    lines = [f"{each.id}\t{each.name}\tremoved\t{field.STATE}\n" for each in moves.removed]
    lines.extend(
        f"{each.id}\t{each.name}\t{'blocked' if each.blocked else 'unblocked'}\t{field.BLOCKED}\n"
        for each in moves.blocks
    )
    lines.extend(
        f"{each.id}\t{each.step.name}\tput back\t{', '.join(each.fields)}\n" for each in put_back
    )
    return lines


def left_by_take(
    found: Sequence[Found],
    drift_rows: Iterable[DriftRow],
    seen: Iterable[Seen],
    rows: Sequence[PushRow],
    tracker: Tracker,
) -> tuple[frozenset[tuple[str, str]], frozenset[str]]:
    """What --take leaves and removes: the (item, field) of each drift the pull under the
    resolution tracker with no ids leaves asked, and the items it removes. Found by running the
    code that answers, so no list of cases says what --take answers."""
    moves = moves_of(found, rows, tracker, Resolution.TRACKER, ())
    gone = frozenset(each.id for each in moves.removed)
    texts = [each for each in found if isinstance(each, New) or each.id not in gone]
    pull = with_moves(answered(texts, drift_rows, seen, Resolution.TRACKER, ()), moves)
    return frozenset((each.id, each.field) for each in pull.asked), gone


def with_moves(pull: Pulled, moves: Moves) -> Pulled:
    """The pull of the text with the drifts the moves ask, every drift asked in id order."""
    asked = sorted((*pull.asked, *moves.asked), key=lambda each: each.id)
    return Pulled(pull.taken, pull.put_back, tuple(asked))
