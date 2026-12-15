"""The line fgraph place sets the side of: found among the lines of the record, held to none.

The side is set once on the line itself, the one exception to a line never being amended
(S-0313#3): a line that holds a side is refused, and nothing else of any line changes.
"""

from dataclasses import dataclass, replace

from flowgraph.across.knowledge_list import KnowledgeEntry, collected
from flowgraph.across.knowledge_supersede import LineRefError
from flowgraph.item.id import id_spelled
from flowgraph.knowledge.model import KnowledgeLine
from flowgraph.store.store import Store


class SideHeldError(ValueError):
    """A line to place that holds a side already: a side is set once."""


@dataclass(frozen=True)
class LinePlace:
    """Where a line is kept: the id of its item, spelled in full, and its place counted from 1."""

    item: str
    place: int

    @property
    def ref(self) -> str:
        """The ref of the line, as S-0001#2."""
        return f"{self.item}#{self.place}"


def line_found(text: str, store: Store) -> tuple[LinePlace, KnowledgeEntry]:
    """The place and the entry of the line of that ref, read in any spelling of its id.

    Raises LineRefError naming fgraph knowledge when the record holds no line of that ref, the
    decision of a Spike with no ref and a Task included, and SideHeldError naming its ref and its
    side when the line holds a side. Nothing is written.
    """
    item, _, number = text.rpartition("#")
    ref = f"{id_spelled(item)}#{number}"
    found = [entry for entry in collected(store) if entry.ref == ref]
    if not found:
        named = "fgraph knowledge lists each line with its ref"
        raise LineRefError(f"{text} is no knowledge line of the record: {named}")
    entry = found[0]
    if entry.side:
        raise SideHeldError(f"{ref} holds the side {entry.side} already: a side is set once")
    return LinePlace(entry.item, int(number)), entry


def side_set(lines: tuple[KnowledgeLine, ...], place: int, side: str) -> tuple[KnowledgeLine, ...]:
    """The lines with the line at that place, counted from 1, on that side; no other changes."""
    return tuple(
        replace(line, side=side) if number == place else line
        for number, line in enumerate(lines, start=1)
    )
