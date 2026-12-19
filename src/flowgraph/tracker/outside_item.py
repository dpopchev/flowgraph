"""The outside items of the tracker: an item of the tracker under the area in progress that no
item of the record names and that no tag of a new item lists, read by fgraph tracker pull and
kept in the snapshot (flowgraph.snapshot).

Pure: the items of the tracker read, the rows of the record and the tracker table are given, the
items come back as data and as text; nothing is read or written here.
"""

from collections.abc import Iterable

from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker, bucket_of
from flowgraph.snapshot import OutsideItem
from flowgraph.tracker.drift import DriftRow
from flowgraph.tracker.port import Seen


def _tags(tags: str) -> list[str]:
    """The entries of a tags text, split on ";" and stripped."""
    return [each.strip() for each in tags.split(";")]


def outside_items_of(
    seen: Iterable[Seen], rows: Iterable[DriftRow], tracker: Tracker
) -> tuple[OutsideItem, ...]:
    """The items of the tracker in a state read as in progress (bucket_of) that no row names
    and that tracker.tag_new does not list, in the order seen."""
    named = {row.name for row in rows}
    return tuple(
        OutsideItem(str(each.name), each.type, each.state, each.title, each.changed_by)
        for each in seen
        if str(each.name) not in named
        and bucket_of(tracker, each.state) == Bucket.IN_PROGRESS.value
        and tracker.tag_new not in _tags(each.tags)
    )


def outside_text(found: Iterable[OutsideItem]) -> str:
    """One tab-separated line per outside item: its external name, the word outside, its type,
    its state and its title, never who changed it; the empty text for none."""
    return "".join(
        "\t".join((each.name, "outside", each.type, each.state, each.title)) + "\n"
        for each in found
    )
