"""The pull of the text drifts: each item's edited title and description taken, put back or
asked, by the resolution of text.

Pure: the drifts found, the rows of the record and what the tracker holds now are given, the
pull comes back as data and as text; nothing is read or written here.
"""

import html
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import tzinfo
from typing import assert_never

from flowgraph.record.config_file import Resolution
from flowgraph.record.listing import Bucket
from flowgraph.tracker.drift import IN_STEP, Drift, DriftRow, New, drift_text
from flowgraph.tracker.port import Seen

# The fields of a counterpart a pull resolves, in the order they are said.
TEXT_FIELDS = ("title", "description")

# The buckets whose items keep their text: a drift of one is asked whatever the resolution.
_CLOSED = frozenset({Bucket.COMPLETED.value, Bucket.REMOVED.value})

# The tags that end a line of a description, as Azure DevOps writes it.
_BREAKS = re.compile(r"<br\s*/?>|</p\s*>|</div\s*>", re.IGNORECASE)
_TAGS = re.compile(r"<[^>]*>")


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


def taken_text(description: str) -> str:
    """The plain text of a description of the tracker: br, /p and /div end a line, every other
    tag is stripped, the entities are unescaped, each line stripped, blank ends cut."""
    text = html.unescape(_TAGS.sub("", _BREAKS.sub("\n", description)))
    return "\n".join(line.strip() for line in text.splitlines()).strip("\n")


def pulled(
    found: Iterable[Drift | New],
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
                title = now.title if "title" in fields else row.title
                text = taken_text(now.description) if "description" in fields else row.description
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


def pull_text(pull: Pulled, zone: tzinfo, moved: Sequence[str] = (), listed: str = "") -> str:
    """One tab-separated line per item taken or put back: id, external name, taken or put back,
    the fields; then the lines moved; then the line of each drift asked; then the lines listed,
    the new items; none of them says they are in step."""
    lines = [f"{each.id}\t{each.name}\ttaken\t{', '.join(each.fields)}\n" for each in pull.taken]
    lines.extend(
        f"{each.id}\t{each.name}\tput back\t{', '.join(each.fields)}\n" for each in pull.put_back
    )
    lines.extend(moved)
    if not lines and not pull.asked and not listed:
        return IN_STEP
    return "".join(lines) + (drift_text(pull.asked, zone) if pull.asked else "") + listed
