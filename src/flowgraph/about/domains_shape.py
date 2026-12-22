"""The shapes of the classes of a term across the domains, against every class of src/ (S-0388).

A shape is the set of the field names of a class. The names are never merged: a name with two
shapes and a shape under two names are only told. Pure: the files are given as their texts.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from flowgraph.about.domains import Domain, kept_paths, top_packages
from flowgraph.about.model import types_of
from flowgraph.shortfall.parts import matches

MIN_FIELDS = 2


@dataclass(frozen=True)
class Match:
    """The class of the term in a domain, and a class of another name in another domain that has
    its shape."""

    domain: str
    name: str
    other_domain: str
    other_name: str


@dataclass(frozen=True)
class Shapes:
    """The domains of each shape of the class named after the term, empty when the domains agree
    on one; and the classes of other names that share the shape of the term's class."""

    name: str
    groups: tuple[tuple[str, ...], ...]
    matches: tuple[Match, ...]


def _classes(texts: Mapping[str, str]) -> list[tuple[str, str, frozenset[str]]]:
    """Each public class of the regions with at least MIN_FIELDS fields: its domain, name, shape."""
    paths = kept_paths(texts)
    tops = top_packages(paths)
    found = []
    for parts in paths:
        path = "/".join(parts)
        try:
            types = types_of(texts[path])
        except SyntaxError, ValueError:
            continue
        loose = parts[:-1] in tops or len(parts) == 2
        domain = path if loose else "/".join(parts[:-1])
        found += [
            (domain, kind.name, frozenset(one.name for one in kind.fields))
            for kind in types
            if not kind.name.startswith("_") and len(kind.fields) >= MIN_FIELDS
        ]
    return found


def shapes_of(term: str, domains: tuple[Domain, ...], texts: Mapping[str, str]) -> Shapes:
    """The shapes the term's classes have in the domains listed, and who else holds each."""
    own = [
        (each.path, kind.name, frozenset(one.name for one in kind.fields))
        for each in domains
        for home in each.homes
        for file in home.files
        for kind in file.types
        if kind.fields
    ]
    held: dict[frozenset[str], list[str]] = {}
    for domain, _, shape in own:
        held.setdefault(shape, [])
        if domain not in held[shape]:
            held[shape].append(domain)
    groups = tuple(tuple(each) for each in held.values()) if len(held) > 1 else ()
    others = [one for one in _classes(texts) if not matches(one[1], term)]
    found = tuple(
        Match(domain, name, other_domain, other)
        for domain, name, shape in own
        if len(shape) >= MIN_FIELDS
        for other_domain, other, same in sorted(others)
        if same == shape and other_domain != domain
    )
    return Shapes(own[0][1] if own else term, groups, tuple(dict.fromkeys(found)))
