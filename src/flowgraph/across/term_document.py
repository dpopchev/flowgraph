"""The JSON documents of fgraph show of a term and of fgraph terms.

A second formatter of TermShown beside term_text (S-0154); null for nothing, an empty list for an
empty list, the keys sorted, an indent of two and a newline.
"""

import json
from collections.abc import Iterable, Sequence
from enum import StrEnum
from typing import assert_never

from flowgraph.across.term_item import TermShown, terms_held, terms_text
from flowgraph.across.term_mermaid import terms_mermaid
from flowgraph.knowledge import knowledge_fields
from flowgraph.store.store import Store
from flowgraph.term.category import Category
from flowgraph.term.declared import Triple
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
        **({} if shown.category is None else {"category": shown.category.value}),
        **({"relations": relations_json(shown.relations)} if shown.relations else {}),
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def relations_json(triples: Iterable[Triple]) -> list[dict[str, str]]:
    """Declared relations as JSON: the term each starts from, its name and the term it ends on."""
    return [{"from": start, "relation": name, "to": end} for start, name, end in triples]


def terms_json(store: Store, names: Sequence[str] = (), category: Category | None = None) -> str:
    """The terms of the record as a JSON list by name: name, means, is_a, part_of and side of each.

    The names alone, when given; every term of the record for none. The side is that of the term.
    A term with a category has the key category, and one with none has no such key; with a
    category given, the terms of it alone. A term that starts a relation a user declared has the
    key relations, and one that starts none has no such key.
    """
    terms = terms_held(store, names, category)
    document = [
        {
            "is_a": list(term.is_a),
            "means": term.meaning,
            "name": term.name,
            "part_of": list(term.part_of),
            "side": term_of(term.name, term.side).value,
            **({} if term.category is None else {"category": term.category.value}),
            **(
                {"relations": relations_json((term.name, *pair) for pair in term.relations)}
                if term.relations
                else {}
            ),
        }
        for term in terms
    ]
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def terms_output(
    format_: str, store: Store, names: Sequence[str] = (), category: str | None = None
) -> str:
    """What fgraph terms prints in that format; the format is chosen before the record is read.

    The names alone, when given, and the terms of the category alone when it is given (one of the
    four words, which the parser has checked). Raises TermsFormatError naming the word and the
    three formats when it is none of them.
    """
    asked = None if category is None else Category(category)
    try:
        form = TermsFormat(format_)
    except ValueError:
        raise TermsFormatError(
            f"--format {format_!r} is not {TermsFormat.TEXT}, {TermsFormat.JSON} or "
            f"{TermsFormat.MERMAID}, the three formats of terms"
        ) from None
    match form:
        case TermsFormat.TEXT:
            return terms_text(store, names, asked)
        case TermsFormat.JSON:
            return terms_json(store, names, asked)
        case TermsFormat.MERMAID:
            return terms_mermaid(store, names, asked)
        case _ as never:
            assert_never(never)
