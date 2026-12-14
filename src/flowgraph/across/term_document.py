"""The JSON documents of fgraph show of a term and of fgraph terms.

A second formatter of TermShown beside term_text (S-0154); null for nothing, an empty list for an
empty list, the keys sorted, an indent of two and a newline.
"""

import json
from collections.abc import Sequence
from enum import StrEnum

from flowgraph.across.term_item import TermShown, terms_held, terms_text
from flowgraph.across.term_mermaid import terms_mermaid
from flowgraph.knowledge import knowledge_fields
from flowgraph.store.store import Store
from flowgraph.term.process import term_of


class TermsFormat(StrEnum):
    """The three formats of fgraph terms."""

    TEXT = "text"
    JSON = "json"
    MERMAID = "mermaid"


class TermsFormatError(ValueError):
    """A format of terms that is none there is."""


def term_json(shown: TermShown) -> str:
    """The term as a JSON document: its meaning, its relations, its items and its knowledge."""
    document = {
        "added": shown.added.isoformat(),
        "is_a": list(shown.is_a),
        "items": list(shown.items),
        "kind": "term",
        "kinds": list(shown.kinds),
        "knowledge": [
            {**knowledge_fields(line), "item": line.item, "ref": line.ref or None}
            for line in shown.knowledge
        ],
        "meaning": shown.meaning,
        "name": shown.name,
        "part_of": list(shown.part_of),
        "parts": list(shown.parts),
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def terms_json(store: Store, names: Sequence[str] = ()) -> str:
    """The terms of the record as a JSON list by name: name, means, is_a, part_of and side of each.

    The names alone, when given; every term of the record for none. The side is that of the term.
    """
    terms = terms_held(store, names)
    document = [
        {
            "is_a": list(term.is_a),
            "means": term.meaning,
            "name": term.name,
            "part_of": list(term.part_of),
            "side": term_of(term.name, term.side).value,
        }
        for term in terms
    ]
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def terms_output(format_: str, store: Store, names: Sequence[str] = ()) -> str:
    """What fgraph terms prints in that format; the format is chosen before the record is read.

    The names alone, when given. Raises TermsFormatError naming the word and the three formats when
    it is none of them.
    """
    match format_:
        case TermsFormat.TEXT:
            return terms_text(store, names)
        case TermsFormat.JSON:
            return terms_json(store, names)
        case TermsFormat.MERMAID:
            return terms_mermaid(store, names)
    raise TermsFormatError(
        f"--format {format_!r} is not {TermsFormat.TEXT}, {TermsFormat.JSON} or "
        f"{TermsFormat.MERMAID}, the three formats of terms"
    )
