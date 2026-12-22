"""The JSON document of the knowledge lines of a record: a second formatter beside the text.

No fact is computed here: the lines come in the order given, a key that holds nothing is null and
a list that holds nothing is empty. The keys are sorted and the text ends with a newline, so two
runs on one record print the same bytes.
"""

import json
from collections.abc import Iterable
from datetime import UTC, tzinfo
from typing import Any

from flowgraph.across.knowledge_list import KnowledgeEntry, listed_knowledge, show_knowledge
from flowgraph.across.knowledge_sided import chosen_side
from flowgraph.across.knowledge_unreached import pending_items, unreached_entries, unreached_text
from flowgraph.knowledge.model import knowledge_fields
from flowgraph.output_format import OutputFormat
from flowgraph.store.store import Store

type Part = dict[str, Any]


class KnowledgeFormatError(ValueError):
    """A format of knowledge that is none there is."""


def chosen_knowledge_format(format_: str) -> str:
    """The format of knowledge asked for.

    Raises KnowledgeFormatError naming the word and the two formats when it is neither.
    """
    if format_ not in (OutputFormat.TEXT, OutputFormat.JSON):
        raise KnowledgeFormatError(
            f"--format {format_!r} is not {OutputFormat.TEXT} or {OutputFormat.JSON}, "
            "the two formats of knowledge"
        )
    return format_


def _line(entry: KnowledgeEntry) -> Part:
    """A knowledge line with its nine fields; a mark or a ref it has none of is null."""
    return {**knowledge_fields(entry), "item": entry.item, "ref": entry.ref or None}


def knowledge_json(entries: Iterable[KnowledgeEntry]) -> str:
    """The lines as one JSON document, {lines: [...]}, each line with its nine fields."""
    document = {"lines": [_line(entry) for entry in entries]}
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def knowledge_output(
    format_: str,
    kind: str | None,
    about: str | None,
    store: Store,
    search: str | None = None,
    live: bool = False,
    unreached: bool = False,
    mark: str | None = None,
    side: str | None = None,
    zone: tzinfo = UTC,
    unplaced: bool = False,
) -> str:
    """The output of fgraph knowledge in the format asked for: the same lines in either format.

    Raises KnowledgeFormatError before the record is read when the format is neither, and the
    refusals of listed_knowledge and of the side; nothing is written. With unreached the entries
    are the live standing lines of finished items that govern no file and are about no term. The
    days of the text are in the zone.
    """
    chosen = chosen_knowledge_format(format_)
    chosen_side(side, unplaced)
    if unreached:
        found = unreached_entries(
            listed_knowledge(kind, about, store, search, True, mark), pending_items(store)
        )
        return (
            knowledge_json(found)
            if chosen == OutputFormat.JSON
            else unreached_text(found, kind, search, zone)
        )
    if chosen == OutputFormat.JSON:
        return knowledge_json(
            listed_knowledge(kind, about, store, search, live, mark, side, unplaced)
        )
    return show_knowledge(kind, about, store, search, live, mark, side, zone, unplaced)
