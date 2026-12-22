"""The listing of fgraph about TERM --domains, as text and as JSON: pure (S-0387).

One block a domain, up to FIRST of them; the rest are folded to one line with their count.
"""

import json
from collections.abc import Sequence

from flowgraph.about.domains import Domain, Home
from flowgraph.about.model import ModelMember, ModelType

FIRST = 10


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
    """The home, then its classes named after the term, or the line that it holds none."""
    classes = "".join(
        _type_lines(each.path, made, home) for each in home.files for made in each.types
    )
    return f"      home  {home.path}\n" + (classes or f"        no class named {term}\n")


def domains_text(term: str, meaning: str, domains: Sequence[Domain]) -> str:
    """The term and its meaning, then `domains (N)` and a block of each of the first ten.

    A term with no home in any domain is one line that says so.
    """
    if not domains:
        return f"no domain of src/ holds a home of the term {term}\n"
    blocks = "".join(
        f"    {each.path}\n" + "".join(_home_text(term, home) for home in each.homes)
        for each in domains[:FIRST]
    )
    folded = len(domains) - FIRST
    rest = f"    {folded} more domains\n" if folded > 0 else ""
    return f"{term}\n  means  {meaning}\n  domains ({len(domains)})\n{blocks}{rest}"


def domains_json(term: str, meaning: str, domains: Sequence[Domain]) -> str:
    """The same listing as a JSON document: the first ten domains and the count of the rest."""
    document = {
        "name": term,
        "kind": "domains",
        "meaning": meaning,
        "count": len(domains),
        "folded": max(len(domains) - FIRST, 0),
        "domains": [
            {
                "path": each.path,
                "homes": [
                    {
                        "path": home.path,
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
