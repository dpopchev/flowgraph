"""The JSON document of fgraph about, a second formatter of the links beside its text (S-0156).

It formats the links of `about/links.py` as `about/text.py` words them. No fact is computed here
but the kind of a work item, read from the prefix of its id. Every relation is present and empty
as [], where the text leaves out a heading with nothing; an empty text is null. The keys are
sorted and the text ends with a newline, so two runs on one record print the same bytes.
"""

import json
from collections.abc import Sequence
from typing import Any, assert_never

from flowgraph.about.changed import Changed
from flowgraph.about.links import (
    About,
    FileLinks,
    ItemLinks,
    Linked,
    TermLinks,
    Touching,
)
from flowgraph.about.modelled import ModelFile
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.across.term_document import relations_json
from flowgraph.knowledge.model import KnowledgeRow, knowledge_fields, with_refs
from flowgraph.output_format import OutputFormat
from flowgraph.store.store import HELD_KINDS
from flowgraph.term.workflow import Activity
from flowgraph.work_kind import WorkKind

type Part = dict[str, Any]


class AboutFormatError(ValueError):
    """A format of about that is none there is."""


def chosen_about_format(format_: str) -> str:
    """The format of about asked for.

    Raises AboutFormatError naming the word and the two formats when it is neither.
    """
    if format_ not in (OutputFormat.TEXT, OutputFormat.JSON):
        raise AboutFormatError(
            f"--format {format_!r} is not {OutputFormat.TEXT} or {OutputFormat.JSON}, "
            "the two formats of about"
        )
    return format_


def _linked(each: Linked) -> Part:
    """A work item or a Feature linked, with its bucket and its title."""
    return {"bucket": each.bucket, "id": each.id, "title": each.title}


def _row(row: KnowledgeRow) -> Part:
    """A knowledge line of an item with the refs that supersede it; an empty mark is null."""
    return {**knowledge_fields(row), "superseded_by": list(row.superseded_by)}


def entry_part(entry: KnowledgeEntry) -> Part:
    """A knowledge line with the id of its item: its nine keys; an empty mark or ref is null."""
    return {**knowledge_fields(entry), "item": entry.item, "ref": entry.ref or None}


def _item(links: ItemLinks) -> Part:
    """A work item or a Feature: its id, kind and title, each relation by its key."""
    kinds = {kind.prefix: kind.noun.lower() for kind in HELD_KINDS}
    prefix = links.id.partition("-")[0]
    return {
        "id": links.id,
        "kind": WorkKind.FEATURE.value if prefix == "F" else kinds[prefix],
        "title": links.title,
        **{
            heading.replace(" ", "_"): [_linked(each) for each in held]
            for heading, held in links.links.items()
        },
        "terms": [{"meaning": term.meaning, "name": term.name} for term in links.terms],
        "knowledge": with_refs(links.id, [_row(row) for row in links.knowledge]),
        **({} if prefix == "F" else {"types": _types(links.types)}),
    }


def _types(types: Changed | None) -> list[Part] | None:
    """The types a work item changed, each with its term (null for none), path, how it changed
    and its detail; null for a work item with no commit."""
    if types is None:
        return None
    return [
        {
            "change": each.change.value,
            "detail": list(each.detail),
            "name": each.name,
            "path": each.path,
            "term": each.term,
        }
        for each in types.types
    ]


def _term(links: TermLinks) -> Part:
    """A term: its head, the items about it and its lines, each with the term it was reached by."""
    return {
        "name": links.name,
        "kind": "term",
        "meaning": links.meaning,
        "added": links.added.isoformat(),
        "is_a": list(links.is_a),
        "part_of": list(links.part_of),
        "kinds": links.kinds,
        "parts": links.parts,
        "items": [{"id": each.id, "via": each.via or None} for each in links.items],
        "knowledge": [
            {**entry_part(line.entry), "via": line.via or None} for line in links.knowledge
        ],
        "files": [{"path": each.path, "items": each.items} for each in links.files],
        "model": [_modelled(each) for each in links.model],
        **({} if links.category is None else {"category": links.category.value}),
        **({"relations": relations_json(links.relations)} if links.relations else {}),
        **({} if links.activities is None else {"activities": _activities(links.activities)}),
    }


def _activities(held: Sequence[Activity]) -> list[Part]:
    """The activities of a workflow in order: each its name, its actors, then and back_to."""
    return [
        {
            "name": each.name,
            "actors": list(each.actors),
            "then": list(each.then),
            "back_to": list(each.back_to),
        }
        for each in held
    ]


def _modelled(each: ModelFile) -> Part:
    """A module of the model of a term: its path and its types, each with its bases and members."""
    return {
        "path": each.path,
        "via": each.via,
        "types": [
            {
                "name": made.name,
                "bases": list(made.bases),
                "fields": [{"name": one.name, "annotation": one.annotation} for one in made.fields],
                "members": [{"name": one.name, "value": one.value} for one in made.members],
            }
            for made in each.types
        ],
    }


def _touching(each: Touching) -> Part:
    """An item that touched a file; its commit is null when only a Task of it did."""
    return {
        "commit": each.commit or None,
        "id": each.id,
        "tasks": [
            {"commit": task.commit, "id": task.id, "title": task.title} for task in each.tasks
        ],
        "title": each.title,
    }


def _file(links: FileLinks) -> Part:
    """A file: its path as given, the lines that govern it and the items that touched it."""
    return {
        "path": links.path,
        "kind": "file",
        "governed_by": [entry_part(entry) for entry in links.governed_by],
        "touched_by": [_touching(each) for each in links.touched_by],
        "terms": [{"items": each.items, "name": each.name} for each in links.terms],
    }


def about_json(links: About) -> str:
    """The links as a JSON document: an item, a term or a file, by the keys of its contract."""
    match links:
        case ItemLinks():
            document = _item(links)
        case TermLinks():
            document = _term(links)
        case FileLinks():
            document = _file(links)
        case _ as unreachable:
            assert_never(unreachable)
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
