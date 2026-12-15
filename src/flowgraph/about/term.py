"""What fgraph about TERM --through lists: the live lines about a term and the terms above it.

The lines are those about the term and about each term it is a kind of or part of, to any depth,
settled as B-0115#4 reads them. A pure core: it reads plain data and changes nothing.
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, tzinfo

from flowgraph.about.document import entry_part
from flowgraph.about.rules import RuleTerm
from flowgraph.about.touched import bucket_of
from flowgraph.across.knowledge_list import KnowledgeEntry, newest_first
from flowgraph.across.term_reach import IS_A_EDGE, PART_OF_EDGE
from flowgraph.brief.model import named_paths
from flowgraph.knowledge import mark_text, side_text, zoned_day
from flowgraph.status.buckets import BACKLOG_BUCKET, IN_PROGRESS_BUCKET
from flowgraph.term.model import Term
from flowgraph.work_item import WorkItemRow


@dataclass(frozen=True)
class TermItem:
    """A work item not completed that a term reaches, and why: about the term or naming a file."""

    id: str
    bucket: str
    title: str
    via: str


@dataclass(frozen=True)
class TermRules:
    """The rules for a term: its live lines newest first, the terms above it, the work items."""

    name: str
    governed_by: tuple[KnowledgeEntry, ...]
    terms: tuple[RuleTerm, ...]
    items: tuple[TermItem, ...] = ()


def terms_above(name: str, terms: Mapping[str, Term]) -> list[RuleTerm]:
    """Every term the named one is a kind of or part of, to any depth, nearest first, each once."""
    reached: list[RuleTerm] = []
    seen = {name}
    pending = [name]
    for current in pending:  # the list grows while it is read: the walk goes up, nearest first
        term = terms.get(current)
        if term is None:
            continue
        for relation, others in ((IS_A_EDGE, term.is_a), (PART_OF_EDGE, term.part_of)):
            for other in others:
                if other not in seen and other in terms:
                    seen.add(other)
                    pending.append(other)
                    reached.append(RuleTerm(other, terms[other].meaning, relation, current))
    return reached


def term_items(
    name: str, governs: Sequence[str], rows: Iterable[WorkItemRow]
) -> tuple[TermItem, ...]:
    """The work items not completed that are about the term or whose Tasks name a governed file.

    A row in the Backlog, started or blocked is listed once, as about the term when it is, else
    as naming the first file its Tasks name. A row about an upper term alone is not listed.
    """
    items: list[TermItem] = []
    for row in rows:
        bucket = bucket_of(row.state)
        if bucket not in (BACKLOG_BUCKET, IN_PROGRESS_BUCKET):
            continue
        if name in row.about:
            via = f"about {name}"
        elif names := named_paths(governs, row.tasks):
            via = f"names {names[0]}"
        else:
            continue
        items.append(TermItem(row.id, bucket, row.title, via))
    return tuple(items)


def term_rules(
    name: str,
    settled_lines: Sequence[KnowledgeEntry],
    terms: Mapping[str, Term],
    rows: Iterable[WorkItemRow] = (),
) -> TermRules:
    """The settled lines about the term or a term above it, newest first, the terms above, items.

    The work items are those of term_items, over the files the lines govern.
    """
    above = tuple(terms_above(name, terms))
    asked = {name, *(each.name for each in above)}
    lines = tuple(
        entry for entry in newest_first(settled_lines, None) if asked.intersection(entry.about)
    )
    governs = tuple(dict.fromkeys(path for entry in lines for path in entry.governs))
    return TermRules(name, lines, above, term_items(name, governs, rows))


def term_text(rules: TermRules, zone: tzinfo = UTC) -> str:
    """The rules as text: the lines, the terms above, the work items; one line for none.

    The day of a line is in the zone.
    """
    if not rules.governed_by and not rules.items:
        return f"no live line of the record is about {rules.name}\n"
    lines = "".join(_line_text(entry, zone) for entry in rules.governed_by)
    terms = "".join(
        f"  {each.name}  {each.meaning}  ({each.source} {each.relation} {each.name})\n"
        for each in rules.terms
    )
    items = "".join(
        f"  {each.id}  {each.bucket}  {each.title}  ({each.via})\n" for each in rules.items
    )
    return (
        (f"Governed by\n{lines}" if lines else "")
        + (f"Terms\n{terms}" if terms else "")
        + (f"Work items\n{items}" if items else "")
    )


def _line_text(entry: KnowledgeEntry, zone: tzinfo) -> str:
    """A line with its kind, day, ref, text, mark and the files it governs, in one row."""
    governs = f"  (governs {', '.join(entry.governs)})" if entry.governs else ""
    return (
        f"  {entry.kind}  {zoned_day(entry.noted, zone)}  {entry.ref or entry.item}  {entry.text}"
        f"{mark_text(entry.mark)}{side_text(entry.side)}{governs}\n"
    )


def term_json(rules: TermRules) -> str:
    """The rules as JSON, its keys sorted, ending in a newline."""
    document = {
        "governed_by": [entry_part(each) for each in rules.governed_by],
        "items": [
            {"bucket": each.bucket, "id": each.id, "title": each.title, "via": each.via}
            for each in rules.items
        ],
        "kind": "term",
        "name": rules.name,
        "terms": [
            {
                "from": each.source,
                "meaning": each.meaning,
                "name": each.name,
                "relation": each.relation,
            }
            for each in rules.terms
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
