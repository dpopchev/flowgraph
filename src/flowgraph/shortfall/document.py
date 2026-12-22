"""The text of fgraph shortfall: each kind of the registry with what it found, by bucket.

A view: it reads the record as plain data and writes nothing. A kind with nothing found prints
its heading with the count 0, so every kind of the read shows.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict
from itertools import groupby
from typing import assert_never

from flowgraph.across.knowledge_list import listed_knowledge
from flowgraph.graph import nodes_and_edges
from flowgraph.output_format import OutputFormat
from flowgraph.shortfall.disk import Listing
from flowgraph.shortfall.docs import docs_no_standing_line
from flowgraph.shortfall.items import items_about_no_term
from flowgraph.shortfall.lines import standing_lines_bare
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.shortfall.modules import Modules, packages_no_term, terms_no_module
from flowgraph.shortfall.paths import Exists, lines_path_gone
from flowgraph.shortfall.terms import terms_nothing_is_about
from flowgraph.store.store import Store
from flowgraph.term.process import TermOf, term_of


class ShortfallFormatError(ValueError):
    """A format of shortfall that is none there is.

    A usage refusal of the command line: REFUSED of the parser lists it.
    """


type Reader = Callable[[Store, Exists, Listing, Modules], list[Finding]]

# The modules known when none are given: none, so the two module kinds list nothing.
NO_MODULES = Modules(frozenset(), frozenset())

# What the text says when no module name was read, beside the two kinds that rest on them.
NO_SRC_LINE = "nothing was read under src/: term-no-module and package-no-term list nothing\n"

# The renames of the history of HEAD, old path to new, read only when a governed path is gone.
type Renamed = Callable[[], dict[str, str]]


def _items(store: Store) -> list[Finding]:
    """The items about no term, read from the graph of the record."""
    nodes, edges = nodes_and_edges(store)
    return items_about_no_term(nodes, edges)


def _record_only(reader: Callable[[Store], list[Finding]]) -> Reader:
    """The reader of a kind that reads the record alone: neither the disk nor the docs are asked."""
    return lambda store, exists, listing, modules: reader(store)


def _docs_no_line(
    store: Store, exists: Exists, listing: Listing, modules: Modules
) -> list[Finding]:
    """The docs of the listing that no live standing line governs, the lines read from the store."""
    return docs_no_standing_line(
        listed_knowledge(None, None, store, live=True, mark="standing"), listing()
    )


def _project_terms(store: Store) -> list[tuple[str, str]]:
    """The project terms as (name, meaning); those of the process and those with a category, which
    name the business and no module, are left out."""
    held = [store.terms.load_term(name) for name in sorted(store.terms.find_term_names())]
    return [
        (term.name, term.meaning)
        for term in held
        if term_of(term.name, term.side) is TermOf.PROJECT and term.category is None
    ]


def _term_no_module(
    store: Store, exists: Exists, listing: Listing, modules: Modules
) -> list[Finding]:
    """The project terms no module is named after; no module known, nothing is listed."""
    part_of = {
        name: store.terms.load_term(name).part_of for name in sorted(store.terms.find_term_names())
    }
    return terms_no_module(_project_terms(store), modules, part_of) if modules.names else []


def _package_no_term(
    store: Store, exists: Exists, listing: Listing, modules: Modules
) -> list[Finding]:
    """The packages named after no term of the record, either side; no module known, none listed."""
    return packages_no_term(store.terms.find_term_names(), modules)


def _path_gone(store: Store, exists: Exists, renamed: Renamed) -> list[Finding]:
    """The gone governed paths with their moved paths; the renames are read when one is gone."""
    found = lines_path_gone(store, exists)
    return lines_path_gone(store, exists, renamed()) if found else found


# The registry: the reader of each kind; a kind is added with one member of Kind and one entry.
READERS: Mapping[Kind, Reader] = {
    Kind.ITEM_ABOUT_NO_TERM: _record_only(_items),
    Kind.TERM_NOTHING_IS_ABOUT: _record_only(terms_nothing_is_about),
    Kind.STANDING_LINE_BARE: _record_only(standing_lines_bare),
    Kind.STANDING_LINE_PATH_GONE: lambda store, exists, listing, modules: lines_path_gone(
        store, exists
    ),
    Kind.DOC_NO_STANDING_LINE: _docs_no_line,
    Kind.TERM_NO_MODULE: _term_no_module,
    Kind.PACKAGE_NO_TERM: _package_no_term,
}


def _finding_text(finding: Finding, indent: str) -> str:
    """One finding on one line: its subject, its title when it has one, the path it moved to."""
    text = f"{indent}{finding.subject}" + (f"  {finding.title}" if finding.title else "")
    return text + (f"  moved to {finding.moved_to}" if finding.moved_to else "")


def _as_json(finding: Finding) -> dict[str, object]:
    """One finding as its JSON object; moved_to is named only when git moved the path."""
    document = asdict(finding)
    if finding.moved_to is None:
        del document["moved_to"]
    return document


def _read(
    kind: Kind,
    store: Store,
    exists: Exists,
    listing: Listing,
    renamed: Renamed | None,
    modules: Modules,
) -> list[Finding]:
    """The findings of one kind; the path kind is given the renames when the caller holds them."""
    if kind is Kind.STANDING_LINE_PATH_GONE and renamed is not None:
        return _path_gone(store, exists, renamed)
    return READERS[kind](store, exists, listing, modules)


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


def shortfall_text(
    store: Store,
    exists: Exists,
    listing: Listing,
    renamed: Renamed | None = None,
    *,
    modules: Modules = NO_MODULES,
) -> str:
    """The kinds of the registry in order, each with its findings, as text."""
    kinds = "".join(
        _kind_text(kind, _read(kind, store, exists, listing, renamed, modules)) for kind in Kind
    )
    return kinds if modules.names else kinds + NO_SRC_LINE


def shortfall_json(
    store: Store,
    exists: Exists,
    listing: Listing,
    renamed: Renamed | None = None,
    *,
    modules: Modules = NO_MODULES,
) -> str:
    """The kinds of the registry in order, each with its findings, as one JSON document."""
    document = {
        "src_read": bool(modules.names),
        "kinds": [
            {
                "kind": str(kind),
                "found": [
                    _as_json(each) for each in _read(kind, store, exists, listing, renamed, modules)
                ],
            }
            for kind in Kind
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def _refused(format_: str) -> ShortfallFormatError:
    """The refusal of a format that is neither text nor json, naming the word and the two."""
    return ShortfallFormatError(
        f"--format {format_!r} is not {OutputFormat.TEXT} or {OutputFormat.JSON}, "
        "the two formats of shortfall"
    )


def shortfall_output(
    format_: str,
    store: Store,
    exists: Exists,
    listing: Listing,
    renamed: Renamed | None = None,
    *,
    modules: Modules = NO_MODULES,
) -> str:
    """What fgraph shortfall prints in that format; the format is chosen before the record is read.

    The check of the disk is asked only by the kinds that read paths, the listing of the docs only
    by the kind that reads them, the modules by the two kinds of the modules; the renames, when
    given, are asked only when a path is gone.
    Raises ShortfallFormatError naming the word and the two formats when it is neither.
    """
    try:
        form = OutputFormat(format_)
    except ValueError:
        raise _refused(format_) from None
    match form:
        case OutputFormat.TEXT:
            return shortfall_text(store, exists, listing, renamed, modules=modules)
        case OutputFormat.JSON:
            return shortfall_json(store, exists, listing, renamed, modules=modules)
        case OutputFormat.MERMAID:
            raise _refused(format_)
        case _ as never:
            assert_never(never)
