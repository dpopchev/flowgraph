"""The listing of fgraph about TERM --domains, as text and as JSON: pure (S-0387).

One block a domain, up to FIRST of them; the rest are folded to one line with their count.
"""

import json
from collections.abc import Mapping, Sequence

from flowgraph.about.domains import Domain, Home
from flowgraph.about.domains_moves import Actions
from flowgraph.about.domains_moves_text import actions_json, actions_text
from flowgraph.about.domains_relations import Relations
from flowgraph.about.domains_relations_text import relation_json, relation_text
from flowgraph.about.domains_role import Role
from flowgraph.about.domains_shape import Shapes
from flowgraph.about.domains_tex_links import TextRelations
from flowgraph.about.domains_tex_links_text import links_json
from flowgraph.about.domains_tex_text import FIRST, text_json, text_lines
from flowgraph.about.model import ModelMember, ModelType


def _member_text(member: ModelMember) -> str:
    """A member as `NAME = VALUE`, the name alone when its value is no literal."""
    return member.name if member.value is None else f"{member.name} = {member.value}"


def _type_lines(path: str, made: ModelType, home: Home) -> str:
    """A class named after the term: its name with its bases, the module when it is not the
    home, then its members and its fields in their order."""
    bases = f"({', '.join(made.bases)})" if made.bases else ""
    where = f"  {path}" if path != home.path else ""
    return (
        f"        {made.name}{bases}{where}\n"
        + "".join(f"          {_member_text(one)}\n" for one in made.members)
        + "".join(f"          {one.name}: {one.annotation}\n" for one in made.fields)
    )


def _home_text(term: str, home: Home) -> str:
    """The home, its headings and labels when it holds text files, then its classes named after
    the term, or the line that it holds none; a folder of text alone has no line about classes."""
    said = f"      home  {home.path}\n{text_lines(home)}"
    if not home.code:
        return said
    classes = "".join(
        _type_lines(each.path, made, home) for each in home.files for made in each.types
    )
    if classes:
        return said + classes
    return f"{said}        no class named {term}\n{_defined_text(home)}"


def _defined_text(home: Home) -> str:
    """The first ten classes a home defines, and the count of the rest; empty for none."""
    if not home.defined:
        return ""
    names = ", ".join(home.defined[:FIRST])
    folded = len(home.defined) - FIRST
    return f"        defines  {names}\n" + (
        f"        {folded} more classes\n" if folded > 0 else ""
    )


def _role_text(term: str, role: Role, listed: bool) -> str:
    """The line that says a name is read as a role of a package and left out of the listing."""
    if listed:
        return (
            f"    {role.left} more domains hold {term} as a file with no class named after it:"
            " read as a role of a package and left out\n"
        )
    return (
        f"  {term} is a file in {role.held} of the {role.packages} packages with no class named "
        "after it in any: read as a role of a package and left out\n"
    )


def _shapes_text(shapes: Shapes) -> str:
    """The line of a name with several shapes, then a line a shape held under another name."""
    said = ""
    if shapes.groups:
        each = " and ".join("in " + ", ".join(domains) for domains in shapes.groups)
        said = f"  {shapes.name} has {len(shapes.groups)} shapes: {each}\n"
    said += "".join(
        f"  the shape of {one.name} in {one.domain} is that of {one.other_name} in"
        f" {one.other_domain}\n"
        for one in shapes.matches[:FIRST]
    )
    folded = len(shapes.matches) - FIRST
    return said + (f"  {folded} more shapes held under another name\n" if folded > 0 else "")


def _actions_text(actions: Mapping[str, Actions | None] | None, path: str) -> str:
    """The lines of the actions of the domain, empty when none were read or it holds no class."""
    found = actions.get(path) if actions else None
    return actions_text(found, FIRST) if found else ""


def domains_text(
    term: str,
    meaning: str,
    domains: Sequence[Domain],
    role: Role | None = None,
    shapes: Shapes | None = None,
    actions: Mapping[str, Actions | None] | None = None,
    relations: Relations | None = None,
    links: TextRelations | None = None,
    regions: Sequence[str] = ("src",),
) -> str:
    """The term and its meaning, then `domains (N)` and a block of each of the first ten.

    A term with no home in any domain is one line that says so. A name read as a role of a
    package has one line that says it, after the blocks, or alone when no domain is listed.
    """
    if role and not domains:
        return f"{term}\n  means  {meaning}\n{_role_text(term, role, False)}"
    if not domains:
        where = ", ".join(f"{each}/" for each in regions)
        return f"no domain of {where} holds a home of the term {term}\n"
    blocks = "".join(
        f"    {each.path}\n"
        + "".join(_home_text(term, home) for home in each.homes)
        + _actions_text(actions, each.path)
        + relation_text((relations or {}).get(each.path), (links or {}).get(each.path))
        for each in domains[:FIRST]
    )
    folded = len(domains) - FIRST
    rest = f"    {folded} more domains\n" if folded > 0 else ""
    said = _role_text(term, role, True) if role else ""
    said += _shapes_text(shapes) if shapes else ""
    return f"{term}\n  means  {meaning}\n  domains ({len(domains)})\n{blocks}{rest}{said}"


def domains_json(
    term: str,
    meaning: str,
    domains: Sequence[Domain],
    role: Role | None = None,
    shapes: Shapes | None = None,
    actions: Mapping[str, Actions | None] | None = None,
    relations: Relations | None = None,
    links: TextRelations | None = None,
) -> str:
    """The same listing as a JSON document: the first ten domains and the count of the rest.

    The role is null, or the packages that hold the name as a file, the packages of the region
    and the domains left out.
    """
    document = {
        "name": term,
        "kind": "domains",
        "meaning": meaning,
        "count": len(domains),
        "folded": max(len(domains) - FIRST, 0),
        "role": role and {"held": role.held, "packages": role.packages, "left_out": role.left},
        "shapes": shapes
        and {
            "differ": [list(each) for each in shapes.groups],
            "shared": [
                {
                    "domain": one.domain,
                    "name": one.name,
                    "other_domain": one.other_domain,
                    "other_name": one.other_name,
                }
                for one in shapes.matches[:FIRST]
            ],
            "shared_folded": max(len(shapes.matches) - FIRST, 0),
        },
        "domains": [
            {
                "path": each.path,
                "actions": actions_json(actions.get(each.path) if actions else None, FIRST),
                "relations": relation_json((relations or {}).get(each.path)),
                "references": links_json((links or {}).get(each.path)),
                "homes": [
                    {
                        "path": home.path,
                        **text_json(home),
                        "defined": list(home.defined[:FIRST]),
                        "defined_folded": max(len(home.defined) - FIRST, 0),
                        "types": [
                            {
                                "path": file.path,
                                "name": made.name,
                                "bases": list(made.bases),
                                "fields": [
                                    {"name": one.name, "annotation": one.annotation}
                                    for one in made.fields
                                ],
                                "members": [
                                    {"name": one.name, "value": one.value} for one in made.members
                                ],
                            }
                            for file in home.files
                            for made in file.types
                        ],
                    }
                    for home in each.homes
                ],
            }
            for each in domains[:FIRST]
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
