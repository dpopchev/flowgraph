"""The pull of the text drifts: each item's edited title and description taken, put back or
asked, by the resolution of text.

Pure: the drifts found, the rows of the record and what the tracker holds now are given, the
pull comes back as data and as text; nothing is read or written here.
"""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import tzinfo
from typing import assert_never

from flowgraph.record.config_file import Resolution
from flowgraph.record.listing import Bucket
from flowgraph.tracker.asked_text import asked_text
from flowgraph.tracker.drift import IN_STEP, Drift, DriftRow, Found, Gone
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.plain_text import taken_text
from flowgraph.tracker.port import Seen

# The fields of a counterpart a pull resolves, in the order they are said.
TEXT_FIELDS = (DriftField.TITLE, DriftField.DESCRIPTION)

# The buckets whose items keep their text: a drift of one is asked whatever the resolution.
_CLOSED = frozenset({Bucket.COMPLETED.value, Bucket.REMOVED.value})


class NoDriftAskedError(ValueError):
    """An answer given for an id with no drift to answer; the pull writes nothing then."""


@dataclass(frozen=True)
class Taken:
    """An item that takes the text of its counterpart: its id, the external name, the fields
    that drifted, the title and the description it takes (its own for a field in step), and
    who changed the counterpart and when, as the tracker says them."""

    id: str
    name: str
    fields: tuple[str, ...]
    title: str
    description: str
    by: str
    at: str


@dataclass(frozen=True)
class PutBack:
    """A counterpart put back to the text of its item: the item's id, the external name, the
    fields that drifted, and the title and the description of the item."""

    id: str
    name: str
    fields: tuple[str, ...]
    title: str
    description: str


@dataclass(frozen=True)
class Pulled:
    """What a pull does: the items that take their text, the counterparts put back, and the
    drifts asked, each left as it is."""

    taken: tuple[Taken, ...]
    put_back: tuple[PutBack, ...]
    asked: tuple[Drift, ...]


def pulled(
    found: Iterable[Found],
    rows: Iterable[DriftRow],
    seen: Iterable[Seen],
    resolution: Resolution,
) -> Pulled:
    """The pull of the title and description drifts found, one item at a time.

    Under tracker an item takes the text of its counterpart, but a completed or removed item
    is asked; under record its counterpart is put back; under ask each drift is asked. A drift
    of a state and a new item are left to fgraph tracker drift.
    """
    by_id: dict[str, list[Drift]] = {}
    for each in found:
        if isinstance(each, Drift) and each.field in TEXT_FIELDS:
            by_id.setdefault(each.id, []).append(each)
    row_of = {row.id: row for row in rows}
    seen_of = {str(each.name): each for each in seen}
    taken: list[Taken] = []
    put_back: list[PutBack] = []
    asked: list[Drift] = []
    for item, drifts in by_id.items():
        row, fields = row_of[item], tuple(each.field for each in drifts)
        match resolution:
            case Resolution.TRACKER if row.bucket not in _CLOSED:
                now = seen_of[row.name]
                title = now.title if DriftField.TITLE in fields else row.title
                text = (
                    taken_text(now.description)
                    if DriftField.DESCRIPTION in fields
                    else row.description
                )
                taken.append(
                    Taken(item, row.name, fields, title, text, now.changed_by, now.changed_at)
                )
            case Resolution.RECORD:
                put_back.append(PutBack(item, row.name, fields, row.title, row.description))
            case Resolution.TRACKER | Resolution.ASK:
                asked.extend(drifts)
            case _ as unreachable:
                assert_never(unreachable)
    return Pulled(tuple(taken), tuple(put_back), tuple(asked))


def answered(
    found: Iterable[Found],
    rows: Iterable[DriftRow],
    seen: Iterable[Seen],
    resolution: Resolution,
    ids: Collection[str],
) -> Pulled:
    """The pull of the drifts found by the resolution; given ids, of their drifts alone, the
    drift of every other item asked, the drifts asked in the order of their ids."""
    if not ids:
        return pulled(found, rows, seen, resolution)
    rows, seen = list(rows), list(seen)
    drifts = [each for each in found if isinstance(each, Drift)]
    given = pulled([each for each in drifts if each.id in ids], rows, seen, resolution)
    rest = pulled([each for each in drifts if each.id not in ids], rows, seen, Resolution.ASK)
    asked = sorted((*given.asked, *rest.asked), key=lambda each: each.id)
    return Pulled(given.taken, given.put_back, tuple(asked))


def unasked_ids(found: Iterable[Found], ids: Collection[str]) -> list[str]:
    """The ids given with no drift and no gone counterpart found, sorted: an answer for one of
    them has nothing to answer."""
    answerable = {each.id for each in found if isinstance(each, Drift | Gone)}
    return sorted(each for each in ids if each not in answerable)


def refuse_unasked(found: Iterable[Found], ids: Collection[str]) -> None:
    """Raise the refusal of the ids given that have no drift to answer; nothing is written then."""
    missing = unasked_ids(found, ids)
    if missing:
        raise NoDriftAskedError(no_drift_text(missing))


def no_drift_text(ids: Sequence[str]) -> str:
    """The line of the refusal: the ids that have no drift to answer, and the command that lists
    the items asked."""
    verb = "has" if len(ids) == 1 else "have"
    named = ", ".join(ids)
    return f"{named} {verb} no drift to answer: fgraph tracker pull lists the items asked"


def pull_text(
    pull: Pulled,
    zone: tzinfo,
    moved: Sequence[str] = (),
    listed: str = "",
    left: Collection[tuple[str, str]] = (),
    removes: Collection[str] = (),
) -> str:
    """One tab-separated line per item taken or put back: id, external name, taken or put back,
    the fields; then the lines moved; then the blocks of the drifts asked with their commands
    and the count of the items (left and removes say what --take leaves and removes); then the
    lines listed, the new items; none of them says they are in step."""
    lines = [f"{each.id}\t{each.name}\ttaken\t{', '.join(each.fields)}\n" for each in pull.taken]
    lines.extend(
        f"{each.id}\t{each.name}\tput back\t{', '.join(each.fields)}\n" for each in pull.put_back
    )
    lines.extend(moved)
    if not lines and not pull.asked and not listed:
        return IN_STEP
    asked = asked_text(pull.asked, zone, left, removes) if pull.asked else ""
    return "".join(lines) + asked + listed
