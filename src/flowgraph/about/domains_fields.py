"""The relations a field holds: a field of a class of a term that names a type of another (S-0397).

A field relates two terms when it belongs to a class that is a type of the first, in a domain that
holds a home of it, and its annotation names a type of the second (domains_world). A name is read
wherever the annotation holds it, as an element of a tuple, a list or an optional, or a member of
a union; a name nothing resolves, a string id, or a builtin names no type of a term. Pure.
"""

import ast
from dataclasses import dataclass
from itertools import product

from flowgraph.about.domains_world import Place, World, resolved


@dataclass(frozen=True)
class Held:
    """A field that names a type of another term: the module and the class that hold it, its name
    and the text of its annotation."""

    path: str
    owner: str
    name: str
    annotation: str


def names_of(annotation: str) -> tuple[str, ...]:
    """The names an annotation holds, in order, once; none for a text that is no expression."""
    try:
        tree = ast.parse(annotation, mode="eval")
    except SyntaxError:
        return ()
    return tuple(dict.fromkeys(each.id for each in ast.walk(tree) if isinstance(each, ast.Name)))


def holdings_of(world: World) -> list[tuple[Place, Place, Held]]:
    """The fields that relate a term of a place to a type of another term: the place of the class,
    the place of the other term and the field, once each, in the order of the paths.

    The class of a field is a type of the place, and a field whose annotation names the type of
    its own term relates nothing.
    """
    found: dict[tuple[Place, Place, str, str, str], Held] = {}
    for path, module in sorted(world.modules.items()):
        for made in module.types:
            homes = [one for one in world.by_file.get(path, []) if made.name in world.types[one]]
            for each in made.fields:
                held = Held(path, made.name, each.name, each.annotation)
                for name in names_of(each.annotation):
                    for home, other in product(homes, resolved(name, path, world)[0]):
                        if other[0] != home[0]:
                            found[(home, other, path, made.name, each.name)] = held
    return [(home, other, held) for (home, other, *_), held in found.items()]
