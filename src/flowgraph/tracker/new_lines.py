"""The lines of a counterpart gone from the area, and of one no item of the record names: its
kind read back, its add line.

Pure: the gone and the new items and the tracker table are given, the text comes back;
nothing is written.
"""

import shlex
from collections.abc import Container, Iterable

from flowgraph.criterion import CriterionPart
from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker, reads_as
from flowgraph.spike.description import missing_lines
from flowgraph.tracker.drift import Found, Gone, New
from flowgraph.tracker.plain_text import taken_text
from flowgraph.tracker.port import Seen
from flowgraph.work_kind import WorkKind

# The parts of the criterion of each kind an add takes, each left as TODO in the line; each is
# the flag of the add with its underscore a hyphen.
_PARTS: dict[str, tuple[str, ...]] = {
    WorkKind.STORY: (CriterionPart.GIVEN, CriterionPart.WHEN, CriterionPart.THEN),
    WorkKind.UPKEEP: (CriterionPart.GIVEN, CriterionPart.WHEN, CriterionPart.THEN),
    WorkKind.BUG: (
        CriterionPart.OBSERVED,
        CriterionPart.EXPECTED,
        CriterionPart.STEPS,
        CriterionPart.SEEN_ON,
    ),
    WorkKind.SPIKE: (CriterionPart.HYPOTHESIS,),
    WorkKind.FEATURE: ("criterion",),
}
FALLBACK = WorkKind.STORY


def _tags(tags: str) -> list[str]:
    """The entries of a tags text, split on ";" and stripped."""
    return [each.strip() for each in tags.split(";")]


def kind_of(type_: str, tags: str, tracker: Tracker) -> str | None:
    """The kind of the item a counterpart of that type and tags raises; None for an unmapped type.

    A type the mapping gives one kind is that kind; one shared by several is the one whose kind
    tag (tracker.tag-KIND) the tags hold alone, else a Story.
    """
    mapped = [kind for kind, held in tracker.types.items() if held == type_]
    if len(mapped) <= 1:
        return mapped[0] if mapped else None
    held = _tags(tags)
    told = [kind for kind in mapped if tracker.tags.get(kind) in held]
    return told[0] if len(told) == 1 else FALLBACK


def _description(kind: str, new: New) -> str:
    """The plain text of the counterpart; for a Spike, each line its text lacks, as its word with
    nothing after the colon, so fgraph add spike refuses the line until they are written."""
    text = taken_text(new.description)
    if kind != WorkKind.SPIKE:
        return text
    lacking = [line.value for line in missing_lines(text)]
    return "\n".join(part for part in [text, *lacking] if part)


def add_line(kind: str, new: New) -> str:
    """The fgraph add line of the kind that raises the new item: the parts of its criterion as
    TODO, its description, its external name and its title, each argument quoted."""
    parts = " ".join(f"--{part.replace('_', '-')} TODO" for part in _PARTS[kind])
    description = shlex.quote(_description(kind, new))
    name = shlex.quote(new.name)
    return (
        f"fgraph add {kind} {parts} --description {description} --external-name {name} "
        f"-- {shlex.quote(new.title)}"
    )


def removed_names(seen: Iterable[Seen], tracker: Tracker) -> frozenset[str]:
    """The external name of each counterpart in a state read as removed: the one the key names
    or one its list holds."""
    return frozenset(
        str(each.name) for each in seen if reads_as(tracker, each.state, Bucket.REMOVED)
    )


def new_text(found: Iterable[Found], tracker: Tracker, removed: Container[str] = ()) -> str:
    """One line per new item among the drifts found, but a counterpart in the removed state:
    its name, new, its title and its add line, tab-separated; an unmapped type gives the line
    with no add line."""
    lines = []
    for each in found:
        if not isinstance(each, New) or each.name in removed:
            continue
        kind = kind_of(each.type, each.tags, tracker)
        line = [each.name, "new", each.title]
        line = line if kind in (None, WorkKind.RISK) else [*line, add_line(kind, each)]
        lines.append("\t".join(line) + "\n")
    return "".join(lines)


def gone_text(found: Iterable[Found]) -> str:
    """One line per counterpart gone among the drifts found: the item's id, its external name
    and the word gone, tab-separated."""
    return "".join(f"{each.id}\t{each.name}\tgone\n" for each in found if isinstance(each, Gone))


def listed_text(found: Iterable[Found], tracker: Tracker, removed: Container[str] = ()) -> str:
    """The lines a read lists besides the drifts: the counterparts gone, then the new items."""
    found = list(found)
    return gone_text(found) + new_text(found, tracker, removed)
