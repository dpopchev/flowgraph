"""The outside items of the tracker: an item of the tracker under the area in progress that no
item of the record names and that no tag of a new item lists, read by fgraph tracker pull and
kept nowhere.

Pure: the items of the tracker read, the rows of the record and the tracker table are given, the
items come back as data and as text; nothing is read or written here.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import DriftRow
from flowgraph.tracker.port import Seen


@dataclass(frozen=True)
class OutsideItem:
    """An outside item in progress: its external name, its type, its state and its title, as
    the tracker gives them, as text."""

    name: str
    type: str
    state: str
    title: str


def _tags(tags: str) -> list[str]:
    """The entries of a tags text, split on ";" and stripped."""
    return [each.strip() for each in tags.split(";")]


def outside_items_of(
    seen: Iterable[Seen], rows: Iterable[DriftRow], tracker: Tracker
) -> tuple[OutsideItem, ...]:
    """The items of the tracker in the state tracker.states names in progress that no row names
    and that tracker.tag_new does not list, in the order seen."""
    in_progress = tracker.states.get("in-progress")
    named = {row.name for row in rows}
    return tuple(
        OutsideItem(str(each.name), each.type, each.state, each.title)
        for each in seen
        if str(each.name) not in named
        and each.state == in_progress
        and tracker.tag_new not in _tags(each.tags)
    )


def outside_text(found: Iterable[OutsideItem]) -> str:
    """One tab-separated line per outside item: its external name, the word outside, its type,
    its state and its title; the empty text for none."""
    return "".join(
        "\t".join((each.name, "outside", each.type, each.state, each.title)) + "\n"
        for each in found
    )
