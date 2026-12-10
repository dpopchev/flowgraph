"""What fgraph about TERM --through lists: the live lines about a term and the terms above it.

The lines are those about the term and about each term it is a kind of or part of, to any depth,
settled as B-0115#4 reads them. A pure core: it reads plain data and changes nothing.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from flowgraph.about.document import entry_part
from flowgraph.about.rules import RuleTerm
from flowgraph.across.knowledge_list import KnowledgeEntry, newest_first
from flowgraph.across.term_reach import IS_A_EDGE, PART_OF_EDGE
from flowgraph.knowledge import mark_text, utc_day
from flowgraph.term.model import Term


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


def term_rules(
    name: str, settled_lines: Sequence[KnowledgeEntry], terms: Mapping[str, Term]
) -> TermRules:
    """The settled lines about the term or a term above it, newest first, and the terms above."""
    above = tuple(terms_above(name, terms))
    asked = {name, *(each.name for each in above)}
    lines = tuple(
        entry for entry in newest_first(settled_lines, None) if asked.intersection(entry.about)
    )
    return TermRules(name, lines, above)


def term_text(rules: TermRules) -> str:
    """The rules as text: the lines, the terms above, the work items; one line for none."""
    if not rules.governed_by and not rules.items:
        return f"no live line of the record is about {rules.name}\n"
    lines = "".join(_line_text(entry) for entry in rules.governed_by)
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


def _line_text(entry: KnowledgeEntry) -> str:
    """A line with its kind, day, ref, text, mark and the files it governs, in one row."""
    governs = f"  (governs {', '.join(entry.governs)})" if entry.governs else ""
    return (
        f"  {entry.kind}  {utc_day(entry.noted)}  {entry.ref or entry.item}  {entry.text}"
        f"{mark_text(entry.mark)}{governs}\n"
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
