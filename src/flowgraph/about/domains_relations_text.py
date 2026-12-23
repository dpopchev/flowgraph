"""The lines of the actions that relate a term to another, in the listing of a term (S-0390).

Pure. The first OTHERS terms of a domain are listed with their first FUNCTIONS functions each; the
rest are one line with their count.
"""

from flowgraph.about.domains_fields import Held
from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, Relation
from flowgraph.about.domains_tex_links import TextRelation
from flowgraph.about.domains_tex_links_text import links_text, related_text

OTHERS = 10
FUNCTIONS = 5
FIELDS = 5


def _function_line(action: Action, indent: str) -> str:
    """A function with the types it takes, and with the types it returns when it names any."""
    taken = ", ".join(action.takes)
    seen = f"{taken} -> {', '.join(action.gives)}" if action.gives else taken
    return f"{indent}{action.name}  {seen}\n"


def _functions_text(found: tuple[Action, ...], indent: str) -> str:
    """The first functions, then the count of the rest."""
    folded = len(found) - FUNCTIONS
    return "".join(_function_line(each, indent) for each in found[:FUNCTIONS]) + (
        f"{indent}{folded} more function{'s' if folded > 1 else ''}\n" if folded > 0 else ""
    )


def _field_lines(found: tuple[Held, ...]) -> list[str]:
    """One line a field, in the order of its first class: `Class.name: annotation` for a field one
    class holds, and `name: annotation  in N classes` for the classes that hold one name and one
    annotation, once (S-0400)."""
    groups: dict[tuple[str, str], list[Held]] = {}
    for each in found:
        groups.setdefault((each.name, each.annotation), []).append(each)
    return [
        f"{one[0].owner}.{one[0].name}: {one[0].annotation}"
        if len(one) == 1
        else f"{one[0].name}: {one[0].annotation}  in {len(one)} classes"
        for one in groups.values()
    ]


def _fields_text(found: tuple[Held, ...], indent: str) -> str:
    """The first field lines, then the count of the rest; a fold counts the lines printed."""
    lines = _field_lines(found)
    folded = len(lines) - FIELDS
    return "".join(f"{indent}{each}\n" for each in lines[:FIELDS]) + (
        f"{indent}{folded} more field{'s' if folded > 1 else ''}\n" if folded > 0 else ""
    )


def _link_text(link: Link) -> str:
    """The other term, the count of the names imported of it, then its functions and its fields."""
    names = "1 name" if link.imports == 1 else f"{link.imports} names"
    return (
        f"        {link.term}  {names} imported\n{_functions_text(link.functions, ' ' * 10)}"
        + _fields_text(link.fields, " " * 10)
    )


def _related_text(related: Relating) -> str:
    """A domain that relates to the term, with its functions and its fields."""
    return (
        f"      related by  {related.domain}\n{_functions_text(related.functions, ' ' * 8)}"
        + _fields_text(related.fields, " " * 8)
    )


def relation_text(relation: Relation | None, found: TextRelation | None = None) -> str:
    """The lines under the block of a domain: the terms it relates, the domains that relate to it,
    that it relates to no other term, and the count of the names left out. Empty for None.

    The references and inputs of a folder of text files (found) follow the lines of the Python,
    under the same `relates`, and the folders that refer to it after the domains that relate.
    """
    texted = found is not None and bool(found.links or found.related_by)
    if relation is None and not texted:
        return ""
    links = relation.links if relation else ()
    by = relation.related_by if relation else ()
    folded = len(links) - OTHERS
    out = "".join(_link_text(each) for each in links[:OTHERS])
    out += (f"        {folded} more term{'s' if folded > 1 else ''}\n" if folded > 0 else "") + (
        links_text(found)
    )
    if out:
        out = "      relates\n" + out
    text = out + "".join(_related_text(each) for each in by[:OTHERS])
    text += (
        f"      {len(by) - OTHERS} more domain{'s' if len(by) - OTHERS > 1 else ''} relate to it\n"
        if len(by) > OTHERS
        else ""
    ) + related_text(found)
    text = text or "      relates to no other term\n"
    left = relation.left_out if relation else 0
    return text + (
        f"      {left} name{'s' if left > 1 else ''} not resolved to a domain: left out\n"
        if left
        else ""
    )


def _functions_json(found: tuple[Action, ...]) -> dict[str, object]:
    """The first functions and the count of the rest."""
    return {
        "functions": [
            {
                "path": each.path,
                "name": each.name,
                "takes": list(each.takes),
                "gives": list(each.gives),
            }
            for each in found[:FUNCTIONS]
        ],
        "folded": max(len(found) - FUNCTIONS, 0),
    }


def _fields_json(found: tuple[Held, ...]) -> dict[str, object]:
    """The first fields and the count of the rest."""
    return {
        "fields": [
            {
                "path": each.path,
                "class": each.owner,
                "name": each.name,
                "annotation": each.annotation,
            }
            for each in found[:FIELDS]
        ],
        "fields_folded": max(len(found) - FIELDS, 0),
    }


def relation_json(relation: Relation | None) -> dict[str, object] | None:
    """The terms a domain relates and the domains that relate to it; null for a domain with no
    class named after the term."""
    if relation is None:
        return None
    return {
        "relates": [
            {
                "term": one.term,
                "imports": one.imports,
                **_functions_json(one.functions),
                **_fields_json(one.fields),
            }
            for one in relation.links[:OTHERS]
        ],
        "relates_folded": max(len(relation.links) - OTHERS, 0),
        "related_by": [
            {
                "domain": one.domain,
                **_functions_json(one.functions),
                **_fields_json(one.fields),
            }
            for one in relation.related_by[:OTHERS]
        ],
        "related_by_folded": max(len(relation.related_by) - OTHERS, 0),
        "left_out": relation.left_out,
    }
