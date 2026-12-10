"""The text of fgraph shortfall: each kind of the registry with what it found, by bucket.

A view: it reads the record as plain data and writes nothing. A kind with nothing found prints
its heading with the count 0, so every kind of the read shows.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict
from enum import StrEnum
from itertools import groupby

from flowgraph.graph import FormatError, nodes_and_edges
from flowgraph.shortfall.items import items_about_no_term
from flowgraph.shortfall.lines import standing_lines_bare
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.shortfall.terms import terms_nothing_is_about
from flowgraph.store.store import Store


class ShortfallFormat(StrEnum):
    """The two formats of fgraph shortfall."""

    TEXT = "text"
    JSON = "json"


class ShortfallFormatError(FormatError):
    """A format of shortfall that is none there is.

    A FormatError of the graph, which the command line already writes as a usage error.
    """


type Reader = Callable[[Store], list[Finding]]


def _items(store: Store) -> list[Finding]:
    """The items about no term, read from the graph of the record."""
    nodes, edges = nodes_and_edges(store)
    return items_about_no_term(nodes, edges)


# The registry: the reader of each kind; a kind is added with one member of Kind and one entry.
READERS: Mapping[Kind, Reader] = {
    Kind.ITEM_ABOUT_NO_TERM: _items,
    Kind.TERM_NOTHING_IS_ABOUT: terms_nothing_is_about,
    Kind.STANDING_LINE_BARE: standing_lines_bare,
}


def _kind_text(kind: Kind, found: list[Finding]) -> str:
    """One kind: its heading with its count, then its findings by bucket, or flat with no bucket."""
    lines = [f"{kind} ({len(found)})"]
    for bucket, group in groupby(found, key=lambda each: each.bucket):
        members = list(group)
        if bucket is None:
            lines += [f"  {each.subject}  {each.title}" for each in members]
            continue
        lines.append(f"  {bucket} ({len(members)})")
        lines += [f"    {each.subject}  {each.title}" for each in members]
    return "\n".join(lines) + "\n"


def shortfall_text(store: Store) -> str:
    """The kinds of the registry in order, each with its findings, as text."""
    return "".join(_kind_text(kind, READERS[kind](store)) for kind in Kind)


def shortfall_json(store: Store) -> str:
    """The kinds of the registry in order, each with its findings, as one JSON document."""
    document = {
        "kinds": [
            {"kind": str(kind), "found": [asdict(each) for each in READERS[kind](store)]}
            for kind in Kind
        ]
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def shortfall_output(format_: str, store: Store) -> str:
    """What fgraph shortfall prints in that format; the format is chosen before the record is read.

    Raises ShortfallFormatError naming the word and the two formats when it is neither.
    """
    match format_:
        case ShortfallFormat.TEXT:
            return shortfall_text(store)
        case ShortfallFormat.JSON:
            return shortfall_json(store)
    raise ShortfallFormatError(
        f"--format {format_!r} is not {ShortfallFormat.TEXT} or {ShortfallFormat.JSON}, "
        "the two formats of shortfall"
    )
