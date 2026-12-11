"""The rules that hold for a file, worded as text and formatted as JSON (S-0178).

The live lines that govern a file and every term they reach through about, is a and part of, as
plain data. Pure: it reads what it is given and changes nothing.
"""

import json
from dataclasses import dataclass
from datetime import UTC, tzinfo

from flowgraph.about.document import entry_part
from flowgraph.across.knowledge_governed import governed_text
from flowgraph.across.knowledge_list import KnowledgeEntry


@dataclass(frozen=True)
class RuleTerm:
    """A term a live line reaches: its meaning, the relation that reaches it, what from.

    The relation and the source are those of TermReached of src/flowgraph/across/term_reach.py.
    """

    name: str
    meaning: str
    relation: str
    source: str


@dataclass(frozen=True)
class Rules:
    """The rules for a path as given: the live lines that govern it, newest first, and the terms.

    The terms are nearest first.
    """

    path: str
    governed_by: tuple[KnowledgeEntry, ...]
    terms: tuple[RuleTerm, ...]


def rules_text(rules: Rules, zone: tzinfo = UTC) -> str:
    """The rules as text: one line when no live line governs the path, else the lines and terms.

    The day of a line is in the zone.
    """
    if not rules.governed_by:
        return f"no live line of the record governs {rules.path}\n"
    terms = "".join(
        f"  {each.name}  {each.meaning}  ({each.source} {each.relation} {each.name})\n"
        for each in rules.terms
    )
    return governed_text(rules.governed_by, zone) + (f"Terms\n{terms}" if terms else "")


def rules_json(rules: Rules) -> str:
    """The rules as JSON, its keys sorted, ending in a newline."""
    document = {
        "governed_by": [entry_part(each) for each in rules.governed_by],
        "kind": "file",
        "path": rules.path,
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
