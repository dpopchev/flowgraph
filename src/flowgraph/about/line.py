"""The knowledge line fgraph show takes by its ref, S-0001#1, and prints whole: as text or as JSON.

It reads the lines the readers of fgraph knowledge read, so the day, the kind, the ref, the text,
the mark, the terms, the files and the refs that supersede the line are those knowledge lists.
"""

import json
from datetime import UTC, tzinfo

from flowgraph.across.knowledge_list import KnowledgeEntry, collected, superseded_by
from flowgraph.across.knowledge_supersede import LineRefError
from flowgraph.item.id import id_spelled
from flowgraph.knowledge import (
    about_text,
    governs_text,
    knowledge_fields,
    mark_text,
    side_text,
    superseded_text,
    zoned_day,
)
from flowgraph.output_format import OutputFormat
from flowgraph.status.show_document import chosen_show_format
from flowgraph.store.store import Store


def _spelled_ref(text: str) -> str:
    """The ref as the record writes it: the id of its item spelled in full, then # and its place."""
    item, _, place = text.rpartition("#")
    return f"{id_spelled(item)}#{place}"


def _text(entry: KnowledgeEntry, superseding: list[str], zone: tzinfo) -> str:
    """The line as one text line: day, kind, ref, text, then its mark, terms, files, supersedes."""
    return (
        f"{zoned_day(entry.noted, zone)}  {entry.kind}  {entry.ref}  {entry.text}"
        f"{mark_text(entry.mark)}{side_text(entry.side)}{about_text(entry.about)}"
        f"{governs_text(entry.governs)}{superseded_text(superseding)}\n"
    )


def _json(entry: KnowledgeEntry, superseding: list[str]) -> str:
    """The line as one JSON document: the keys of a line of fgraph knowledge, and superseded_by."""
    document = {
        **knowledge_fields(entry),
        "item": entry.item,
        "ref": entry.ref,
        "superseded_by": superseding,
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def line_shown(
    text: str, store: Store, format_: str = OutputFormat.TEXT, zone: tzinfo = UTC
) -> str:
    """The knowledge line of that ref as fgraph show prints it, in the format asked for.

    Its day is in the zone. Raises ShowFormatError when the format is neither text nor json,
    and LineRefError naming fgraph knowledge when the record holds no line of that ref.
    Nothing is written.
    """
    chosen = chosen_show_format(format_)
    ref = _spelled_ref(text)
    lines = collected(store)
    found = [entry for entry in lines if entry.ref == ref]
    if not found:
        named = "fgraph knowledge lists each line with its ref"
        raise LineRefError(f"{text} is no knowledge line of the record: {named}")
    superseding = superseded_by(lines).get(ref, [])
    if chosen == OutputFormat.JSON:
        return _json(found[0], superseding)
    return _text(found[0], superseding, zone)
