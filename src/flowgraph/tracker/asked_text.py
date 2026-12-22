"""The text of the drifts a pull asks: one block per drift, the commands that answer each item,
the line that counts the items.

Pure: the drifts asked, the zone and what --take leaves asked are given, the text comes back;
nothing is read or written here.
"""

from collections.abc import Collection, Iterable, Sequence
from datetime import tzinfo
from itertools import groupby

from flowgraph.tracker.drift import Drift, shown_at
from flowgraph.tracker.drift_field import DriftField

# The fields of a counterpart in the order the blocks of one item are printed.
ORDER = tuple(DriftField)

RECORD = "<<<<<<< record"
MIDDLE = "======="
TRACKER = ">>>>>>> tracker"


def _lines(text: str) -> list[str]:
    """The lines of a value; an empty one has none."""
    return text.split("\n") if text else []


def block_text(each: Drift, zone: tzinfo) -> str:
    """The block of one drift: its head, then the two values between the markers."""
    head = f"{each.id}  {each.name}  {each.field}  changed in the tracker by {each.by} on "
    return "".join(
        f"{line}\n"
        for line in (
            head + shown_at(each.at, zone),
            RECORD,
            *_lines(each.record_text or each.record),
            MIDDLE,
            *_lines(each.tracker_text or each.tracker),
            TRACKER,
        )
    )


def commands_text(item: str, take: bool, note: str = "") -> str:
    """The commands that answer one item: keep the record, and where --take answers a drift of
    it, take the tracker, its line ending with the note when there is one."""
    text = f"keep the record:   fgraph tracker pull {item} --keep\n"
    if not take:
        return text
    return text + f"take the tracker:  fgraph tracker pull {item} --take{note}\n"


def _note(item: str, fields: Iterable[str], left: Collection[tuple[str, str]], gone: bool) -> str:
    """What the --take line says of the item: that it removes it, or the fields it leaves."""
    if gone:
        return f"  (removes {item} from the record)"
    leaves = [each for each in fields if (item, each) in left]
    return f"  (leaves the {', '.join(leaves)} asked)" if leaves else ""


def asked_text(
    asked: Sequence[Drift],
    zone: tzinfo,
    left: Collection[tuple[str, str]],
    removes: Collection[str],
) -> str:
    """The asked part of a pull: per item, in id order, the blocks of its drifts in the order
    title, description, state, blocked, then its commands and a blank line; last the count line.

    left holds the (item, field) of each drift --take leaves asked; an item all of whose drifts
    it leaves gets the --keep line alone; removes holds the items --take removes."""
    drifts = sorted(asked, key=lambda each: (each.id, ORDER.index(each.field)))
    text = ""
    items: list[str] = []
    for item, group in groupby(drifts, key=lambda each: each.id):
        each_of = list(group)
        items.append(item)
        fields = [each.field for each in each_of]
        take = any((item, field) not in left for field in fields)
        text += "".join(block_text(each, zone) for each in each_of)
        text += commands_text(item, take, _note(item, fields, left, item in removes)) + "\n"
    noun = "item" if len(items) == 1 else "items"
    return text + f"{len(items)} {noun} asked: {', '.join(items)}\n"
