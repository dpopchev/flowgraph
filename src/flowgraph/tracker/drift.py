"""The drift of the counterparts: what was changed in the tracker since the record last wrote it.

Pure: the rows of the record, what a push last wrote and what the tracker holds now are given,
the drifts come back as data and as text; nothing is read or written here.
"""

import dataclasses
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, tzinfo

from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker, reads_as
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.earlier import accepted_states
from flowgraph.tracker.last import flag
from flowgraph.tracker.plain_text import taken_text
from flowgraph.tracker.port import Seen

IN_STEP = "the record and the tracker are in step\n"

# The buckets whose counterpart is expected in the area: an item completed or removed keeps a
# counterpart a team may archive or delete, and says nothing of it.
_JUDGED = frozenset({Bucket.BACKLOG.value, Bucket.IN_PROGRESS.value})


@dataclass(frozen=True)
class DriftRow:
    """An item of the record that has a counterpart: its id, the external name, its title, its
    description, its bucket, none or a name of a bucket, and whether it is blocked."""

    id: str
    name: str
    title: str
    description: str
    bucket: str | None
    blocked: bool = False


@dataclass(frozen=True)
class Drift:
    """One field of a counterpart changed in the tracker: the item and its external name, the
    field, its value in the record and in the tracker, and who changed it there and when.

    A description also keeps the whole plain text of each side, apart from the one-line values;
    the two are left out of equality, and empty for any other field."""

    id: str
    name: str
    field: str
    record: str
    tracker: str
    by: str
    at: str
    record_text: str = dataclasses.field(default="", compare=False)
    tracker_text: str = dataclasses.field(default="", compare=False)


@dataclass(frozen=True)
class New:
    """A counterpart under the area that no item of the record names: its name, title, type,
    tags and description, as the tracker holds them."""

    name: str
    title: str
    type: str = ""
    tags: str = ""
    description: str = ""


@dataclass(frozen=True)
class Gone:
    """A counterpart the read of the area did not return, though the item that names it is in
    Backlog or started, or one a push's read of it answered not found: the item and its external
    name. Whether it was deleted, moved out of the area or is out of reach of the token the read
    does not tell."""

    id: str
    name: str


# What a comparison of the record with the tracker finds.
Found = Drift | New | Gone


def plain(text: str) -> str:
    """The plain text a take makes of the text, on one line, so a description compares with what
    a take makes of it and a drift line stays one line."""
    return " ".join(taken_text(text).split())


def _differs(record: str, tracker: str, written: str | None) -> bool:
    """Whether the tracker value differs from the record and from what was last written."""
    return tracker != record and tracker != written


def _tags(tags: str) -> list[str]:
    """The entries of a tags text as the tracker keeps it, split on ";" and stripped."""
    return [each.strip() for each in tags.split(";")]


def _drifts_of_row(
    row: DriftRow, written: Mapping[str, str], seen: Seen, tracker: Tracker
) -> list[Drift]:
    """The fields of one counterpart changed in the tracker: title, description, state, blocked."""
    state = tracker.states.get(str(row.bucket))
    # field, its value in the record, its value in the tracker, what was last written of it
    fields = [
        (DriftField.TITLE, row.title, seen.title, written.get(DriftField.TITLE)),
        (
            DriftField.DESCRIPTION,
            plain(row.description),
            plain(seen.description),
            plain(written.get(DriftField.DESCRIPTION, "")),
        ),
    ]
    kept = written.get(DriftField.STATE)
    held_by_step = (
        ()
        if kept is None
        else accepted_states(kept, row.bucket, tracker.states, tracker.states_also)
    )
    if (
        state is not None
        and seen.state not in held_by_step
        and not reads_as(tracker, seen.state, str(row.bucket))
    ):
        fields.append((DriftField.STATE, state, seen.state, kept))
    held = flag(tracker.tag_blocked in _tags(seen.tags))
    fields.append((DriftField.BLOCKED, flag(row.blocked), held, written.get(DriftField.BLOCKED)))
    whole = {DriftField.DESCRIPTION: (taken_text(row.description), taken_text(seen.description))}
    return [
        Drift(
            *(row.id, row.name, name, record, held, seen.changed_by, seen.changed_at),
            *whole.get(name, ("", "")),
        )
        for name, record, held, last in fields
        if _differs(record, held, last)
    ]


def drifts_of(
    rows: Sequence[DriftRow],
    last: Mapping[str, Mapping[str, str]],
    seen: Iterable[Seen],
    tracker: Tracker,
) -> tuple[Found, ...]:
    """The drifts of the counterparts, by item id, then those gone, then the ones no item names.

    A title, a description or a state is a drift only when the tracker value differs from what
    the record implies now and from what was last written under the external name, a state
    that its bucket lists (tracker.states_also) being the one the record implies; a
    description compares as plain text, and with none kept an empty one is no drift, since a
    push writes none. A counterpart with nothing kept is compared with the record alone.
    Of the tags, only tracker.tag-blocked is a drift, as blocked, yes or no, its entries split on
    ";" and matched whole. A counterpart no item names is new only when its tags, split on ";",
    hold the tag-new of the tracker whole. An item in Backlog or started whose name the read did
    not return is gone, by id; a completed or removed one is not judged.
    """
    by_name = {str(each.name): each for each in seen}
    named = {row.name for row in rows}
    drifts: list[Found] = []
    gone: list[Found] = []
    for row in sorted(rows, key=lambda each: each.id):
        if row.name in by_name:
            drifts.extend(_drifts_of_row(row, last.get(row.name, {}), by_name[row.name], tracker))
        elif row.bucket in _JUDGED:
            gone.append(Gone(row.id, row.name))
    drifts.extend(gone)
    drifts.extend(
        New(name, each.title, each.type, each.tags, each.description)
        for name, each in by_name.items()
        if name not in named and tracker.tag_new in _tags(each.tags)
    )
    return tuple(drifts)


def shown_at(at: str, zone: tzinfo) -> str:
    """The ISO time as day and minute in the zone; text that is no time is shown as given."""
    try:
        return datetime.fromisoformat(at).astimezone(zone).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return at


def drift_text(found: Sequence[Drift], zone: tzinfo) -> str:
    """One tab-separated line per drift: id, external name, field, record, tracker, by, at; none
    says the record and the tracker are in step."""
    if not found:
        return IN_STEP
    return "".join(
        "\t".join(
            (
                each.id,
                each.name,
                each.field,
                each.record,
                each.tracker,
                each.by,
                shown_at(each.at, zone),
            )
        )
        + "\n"
        for each in found
    )
