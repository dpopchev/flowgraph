"""The actions that relate two terms: functions whose signature names a type of each (S-0390).

A function relates the term of a domain to another term when its signature names a type of the
term, in a domain that holds a home of it, and a type of the other term (domains_world). Pure: the
files are given as their texts and the vocabulary as the names of its terms.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from flowgraph.about.domains_fields import Held, holdings_of
from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_world import Place, World, resolved, target_of, world_of


@dataclass(frozen=True)
class Link:
    """A term related to the term of a domain: the functions that name a type of each, the fields
    of its classes that name a type of the other (S-0397) and the count of the names the domain
    imports from the homes of the other."""

    term: str
    imports: int
    functions: tuple[Action, ...]
    fields: tuple[Held, ...] = ()


@dataclass(frozen=True)
class Relating:
    """A domain other than the term's and the functions and the fields of it that name a type of
    the term and of a term the domain holds."""

    domain: str
    functions: tuple[Action, ...]
    fields: tuple[Held, ...] = ()


@dataclass(frozen=True)
class Relation:
    """What relates a term in one of its domains: the terms it relates, the domains that relate
    to it, and the count of the names of its functions that no domain could be found for."""

    links: tuple[Link, ...]
    related_by: tuple[Relating, ...]
    left_out: int


type Relations = Mapping[str, Relation]


def _imported(world: World, place: Place, other: str) -> int:
    """The distinct names the files of the domain import from the homes of the other term."""
    targets = {
        each
        for one in world.types
        if one[0] == other and one[1] != place[1]
        for each in world.files[one[1]]
    }
    names = {
        (each.module, each.name)
        for path in world.files[place[1]]
        if path in world.modules
        for each in world.modules[path].bound.imports
        if targets & set(target_of(each, path, world))
    }
    return len(names)


def _order(
    pair: tuple[tuple[Place, str], dict[str, Action], dict[Held, None]],
) -> tuple[int, int, str]:
    """The terms of a domain by the count of their functions, the most first, then of their
    fields, then by name."""
    return -len(pair[1]), -len(pair[2]), pair[0][1]


def relations_of(
    term: str, vocabulary: Sequence[str], texts: Mapping[str, str], world: World | None = None
) -> Relations:
    """The functions that relate the term to another term of the vocabulary, per domain of it.

    The map of the terms is built from the texts unless the caller hands the one it has built.

    A domain that holds no class named after the term has no entry. A term of the same domain is
    an other term, and a domain that relates to the term is never its own.
    """
    world = world_of(vocabulary, texts) if world is None else world
    mine = {place for place in world.types if place[0] == term}
    pairs: dict[tuple[Place, str], dict[str, Action]] = {}
    into: dict[Place, dict[str, dict[str, Action]]] = {}
    lost: dict[Place, set[str]] = {}
    held: dict[tuple[Place, str], dict[Held, None]] = {}
    into_held: dict[Place, dict[str, dict[Held, None]]] = {}
    for home, other, one in holdings_of(world):
        held.setdefault((home, other[0]), {})[one] = None
        if other in mine:
            into_held.setdefault(other, {}).setdefault(home[1], {})[one] = None
    for path, module in world.modules.items():
        for made in module.read.functions:
            named = {name: resolved(name, path, world) for name in (*made.takes, *made.gives)}
            tagged = {one for found, _ in named.values() for one in found}
            for home in (one for one in world.by_file.get(path, []) if one in tagged):
                if home in mine:
                    lost.setdefault(home, set()).update(why for _, why in named.values() if why)
                for other in {one for one in tagged if one[0] != home[0]}:
                    keep = {
                        name
                        for name, (found, _) in named.items()
                        if any(one[0] in (home[0], other[0]) for one in found)
                    }
                    action = Action(
                        path,
                        made.name,
                        tuple(name for name in made.takes if name in keep),
                        tuple(name for name in made.gives if name in keep),
                    )
                    pairs.setdefault((home, other[0]), {})[f"{path}:{made.name}"] = action
                    if other in mine:
                        by = into.setdefault(other, {}).setdefault(home[1], {})
                        by[f"{path}:{made.name}"] = action
    links = {key: (pairs.get(key, {}), held.get(key, {})) for key in sorted({*pairs, *held})}
    return {
        place[1]: Relation(
            tuple(
                Link(other, _imported(world, place, other), tuple(found.values()), tuple(fields))
                for ((home, other), found, fields) in sorted(
                    ((key, *each) for key, each in links.items()), key=_order
                )
                if home == place
            ),
            tuple(
                Relating(
                    domain,
                    tuple(into.get(place, {}).get(domain, {}).values()),
                    tuple(into_held.get(place, {}).get(domain, {})),
                )
                for domain in sorted({*into.get(place, {}), *into_held.get(place, {})})
                if domain != place[1]
            ),
            len(lost.get(place, ())),
        )
        for place in sorted(mine)
    }
