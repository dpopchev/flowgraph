"""The terms knowledge lines reach: those they are about, then every term those are a kind of or
part of, to any depth (S-0178).

The walk goes up, where `terms_under` of src/flowgraph/about/view.py goes down to the terms that
name a term. Pure: it reads plain data and changes nothing.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.term.model import Term

# The relation of a term to what reaches it, spelled as fgraph graph spells its edges.
ABOUT = "about"
IS_A_EDGE = "is a"
PART_OF_EDGE = "part of"


@dataclass(frozen=True)
class TermReached:
    """A term reached, with the relation that reaches it and what it is reached from.

    The source is the ref of the line for about (the id of its item for the decision of a Spike,
    which has no ref), the term for is a and part of.
    """

    name: str
    relation: str
    source: str


def terms_reached(
    entries: Sequence[KnowledgeEntry], terms: Mapping[str, Term]
) -> list[TermReached]:
    """Every term the entries reach, nearest first, each once under the first that reaches it.

    First the terms each entry is about, in order; then, for each term reached in turn, the terms
    it is a kind of and those it is part of. A name the terms do not hold is listed, not followed.
    """
    reached: list[TermReached] = []
    seen: set[str] = set()

    def reach(name: str, relation: str, source: str) -> None:
        if name not in seen:
            seen.add(name)
            reached.append(TermReached(name, relation, source))

    for entry in entries:
        for name in entry.about:
            reach(name, ABOUT, entry.ref or entry.item)
    for each in reached:  # the list grows while it is read: the walk goes up, nearest first
        term = terms.get(each.name)
        if term is not None:
            for other in term.is_a:
                reach(other, IS_A_EDGE, each.name)
            for other in term.part_of:
                reach(other, PART_OF_EDGE, each.name)
    return reached
