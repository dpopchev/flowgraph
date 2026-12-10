"""The text of fgraph shortfall: each kind of the registry with what it found, by bucket.

A view: it reads the record as plain data and writes nothing. A kind with nothing found prints
its heading with the count 0, so every kind of the read shows.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict
from enum import StrEnum
from itertools import groupby

from flowgraph.across.knowledge_list import listed_knowledge
from flowgraph.graph import nodes_and_edges
from flowgraph.shortfall.disk import Listing
from flowgraph.shortfall.docs import docs_no_standing_line
from flowgraph.shortfall.items import items_about_no_term
from flowgraph.shortfall.lines import standing_lines_bare
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.shortfall.paths import Exists, lines_path_gone
from flowgraph.shortfall.terms import terms_nothing_is_about
from flowgraph.store.store import Store


class ShortfallFormat(StrEnum):
    """The two formats of fgraph shortfall."""

    TEXT = "text"
    JSON = "json"


class ShortfallFormatError(ValueError):
    """A format of shortfall that is none there is.

    A usage refusal of the command line: REFUSED of the parser lists it.
    """


type Reader = Callable[[Store, Exists, Listing], list[Finding]]


def _items(store: Store) -> list[Finding]:
    """The items about no term, read from the graph of the record."""
    nodes, edges = nodes_and_edges(store)
    return items_about_no_term(nodes, edges)


def _record_only(reader: Callable[[Store], list[Finding]]) -> Reader:
    """The reader of a kind that reads the record alone: neither the disk nor the docs are asked."""
    return lambda store, exists, listing: reader(store)


def _docs_no_line(store: Store, exists: Exists, listing: Listing) -> list[Finding]:
    """The docs of the listing that no live standing line governs, the lines read from the store."""
    return docs_no_standing_line(
        listed_knowledge(None, None, store, live=True, mark="standing"), listing()
    )


# The registry: the reader of each kind; a kind is added with one member of Kind and one entry.
READERS: Mapping[Kind, Reader] = {
    Kind.ITEM_ABOUT_NO_TERM: _record_only(_items),
    Kind.TERM_NOTHING_IS_ABOUT: _record_only(terms_nothing_is_about),
    Kind.STANDING_LINE_BARE: _record_only(standing_lines_bare),
    Kind.STANDING_LINE_PATH_GONE: lambda store, exists, listing: lines_path_gone(store, exists),
    Kind.DOC_NO_STANDING_LINE: _docs_no_line,
}


def _finding_text(finding: Finding, indent: str) -> str:
    """One finding on one line: its subject, then its title when it has one."""
    return f"{indent}{finding.subject}" + (f"  {finding.title}" if finding.title else "")


def _kind_text(kind: Kind, found: list[Finding]) -> str:
    """One kind: its heading with its count, then its findings by bucket, or flat with no bucket."""
    lines = [f"{kind} ({len(found)})"]
    for bucket, group in groupby(found, key=lambda each: each.bucket):
        members = list(group)
        if bucket is None:
            lines += [_finding_text(each, "  ") for each in members]
            continue
        lines.append(f"  {bucket} ({len(members)})")
        lines += [_finding_text(each, "    ") for each in members]
    return "\n".join(lines) + "\n"


def shortfall_text(store: Store, exists: Exists, listing: Listing) -> str:
    """The kinds of the registry in order, each with its findings, as text."""
    return "".join(_kind_text(kind, READERS[kind](store, exists, listing)) for kind in Kind)


def shortfall_json(store: Store, exists: Exists, listing: Listing) -> str:
    """The kinds of the registry in order, each with its findings, as one JSON document."""
    document = {
        "kinds": [
            {
                "kind": str(kind),
                "found": [asdict(each) for each in READERS[kind](store, exists, listing)],
            }
            for kind in Kind
        ]
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def shortfall_output(format_: str, store: Store, exists: Exists, listing: Listing) -> str:
    """What fgraph shortfall prints in that format; the format is chosen before the record is read.

    The check of the disk is asked only by the kinds that read paths, the listing of the docs only
    by the kind that reads them. Raises ShortfallFormatError naming the word and the two formats
    when it is neither.
    """
    match format_:
        case ShortfallFormat.TEXT:
            return shortfall_text(store, exists, listing)
        case ShortfallFormat.JSON:
            return shortfall_json(store, exists, listing)
    raise ShortfallFormatError(
        f"--format {format_!r} is not {ShortfallFormat.TEXT} or {ShortfallFormat.JSON}, "
        "the two formats of shortfall"
    )
