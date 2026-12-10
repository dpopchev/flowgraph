"""The text of fgraph shortfall: each kind of the registry with what it found, by bucket.

A view: it reads the record as plain data and writes nothing. A kind with nothing found prints
its heading with the count 0, so every kind of the read shows.
"""

from collections.abc import Callable, Mapping
from itertools import groupby

from flowgraph.graph import nodes_and_edges
from flowgraph.shortfall.items import items_about_no_term
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.store.store import Store

type Reader = Callable[[Store], list[Finding]]


def _items(store: Store) -> list[Finding]:
    """The items about no term, read from the graph of the record."""
    nodes, edges = nodes_and_edges(store)
    return items_about_no_term(nodes, edges)


# The registry: the reader of each kind; a kind is added with one member of Kind and one entry.
READERS: Mapping[Kind, Reader] = {Kind.ITEM_ABOUT_NO_TERM: _items}


def _kind_text(kind: Kind, found: list[Finding]) -> str:
    """One kind: its heading with its count, then each bucket and the lines under it."""
    lines = [f"{kind} ({len(found)})"]
    for bucket, group in groupby(found, key=lambda each: each.bucket):
        members = list(group)
        lines.append(f"  {bucket} ({len(members)})")
        lines += [f"    {each.subject}  {each.title}" for each in members]
    return "\n".join(lines) + "\n"


def shortfall_output(store: Store) -> str:
    """What fgraph shortfall prints: every kind of the registry in order, each with its findings."""
    return "".join(_kind_text(kind, READERS[kind](store)) for kind in Kind)
