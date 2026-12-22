"""The shapes two domains hold under different names, with no term (S-0398).

A shape is the set of the field names of a class (S-0388); the classes of every domain of the
regions are grouped by it. A shape is shared when two or more domains hold it and the classes
that hold it do not all bear one name. A class of fewer than MIN_FIELDS fields has no shape. The
names are never merged. Pure: the files are given as their texts.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from flowgraph.about.domains import kept_paths, top_packages
from flowgraph.about.domains_world import world_of
from flowgraph.about.model import types_of

MIN_FIELDS = 2


@dataclass(frozen=True)
class Kept:
    """A public class with a shape: its name, its domain, its file and the shape."""

    name: str
    domain: str
    path: str
    shape: frozenset[str]


@dataclass(frozen=True)
class Shared:
    """A shape held under different names: its field names in order of name, the classes that
    hold it by domain then name, and the terms each class is a type of."""

    fields: tuple[str, ...]
    classes: tuple[Kept, ...]
    terms: tuple[tuple[str, ...], ...]

    @property
    def domains(self) -> int:
        """The count of the domains that hold the shape."""
        return len({each.domain for each in self.classes})


def classes_of(texts: Mapping[str, str], floor: int = MIN_FIELDS) -> list[Kept]:
    """Each public class of the regions with at least floor fields, by file path then order."""
    paths = kept_paths(texts)
    tops = top_packages(paths)
    found: list[Kept] = []
    for parts in paths:
        path = "/".join(parts)
        try:
            types = types_of(texts[path])
        except SyntaxError, ValueError:
            continue
        loose = parts[:-1] in tops or len(parts) == 2
        domain = path if loose else "/".join(parts[:-1])
        found += [
            Kept(kind.name, domain, path, frozenset(one.name for one in kind.fields))
            for kind in types
            if not kind.name.startswith("_") and len(kind.fields) >= floor
        ]
    return found


def shared_of(
    vocabulary: Sequence[str], texts: Mapping[str, str], floor: int = MIN_FIELDS
) -> list[Shared]:
    """The shapes held by two or more domains under two or more names, the most domains first,
    then by field names; a class a term names carries that term."""
    held: dict[frozenset[str], list[Kept]] = {}
    for each in classes_of(texts, floor):
        held.setdefault(each.shape, []).append(each)
    kept = {
        shape: sorted(group, key=lambda one: (one.domain, one.name, one.path))
        for shape, group in held.items()
        if len({one.domain for one in group}) > 1 and len({one.name for one in group}) > 1
    }
    world = world_of(vocabulary, texts) if kept else None
    shapes = [
        Shared(
            tuple(sorted(shape)),
            tuple(group),
            tuple(
                tuple(
                    sorted(
                        {
                            term
                            for term, domain in (world.by_file.get(one.path, []) if world else [])
                            if one.name in world.types[(term, domain)]
                        }
                    )
                )
                for one in group
            )
            if world
            else (),
        )
        for shape, group in kept.items()
    ]
    return sorted(shapes, key=lambda one: (-one.domains, one.fields))
