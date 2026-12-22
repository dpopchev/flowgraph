"""The region of src/ as the read of the relations needs it: modules and places (S-0390).

A place is a term with one of its domains. The types of a place are the classes of the family of the
term in that domain (S-0389) and the classes of its homes whose name holds the word of the term, as
WorkItemId does. A name in a signature is resolved to the file that defines it, the module itself
for a name it binds, the module an import names for another; the places that file belongs to, whose
types hold the name, are what the name is a type of. Pure: the files are given as their texts.
"""

import builtins
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from flowgraph.about.domains import Domain, kept_paths, name_of
from flowgraph.about.domains_moves import files_of, kin_of
from flowgraph.about.domains_role import listing_of
from flowgraph.about.imports import Bound, Import, bound_of
from flowgraph.about.model import ModelType, types_of
from flowgraph.about.signatures import Read, signatures_of
from flowgraph.shortfall.parts import squashed

BUILTINS = frozenset(dir(builtins))

type Place = tuple[str, str]


@dataclass(frozen=True)
class Module:
    """A module read once: its types, its aliases and public functions, its imports and names."""

    types: list[ModelType]
    read: Read
    bound: Bound


@dataclass
class World:
    """The modules of the places, the types of each place, and the places each file belongs to."""

    modules: dict[str, Module]
    paths: frozenset[str]
    packages: dict[str, list[str]] = field(default_factory=dict)
    types: dict[Place, set[str]] = field(default_factory=dict)
    kin: dict[Place, set[str]] = field(default_factory=dict)
    by_file: dict[str, list[Place]] = field(default_factory=dict)
    files: dict[str, list[str]] = field(default_factory=dict)


def _parsed(text: str) -> Module | None:
    """A module read once: None when it is not valid Python."""
    try:
        return Module(types_of(text), signatures_of(text), bound_of(text))
    except SyntaxError, ValueError:
        return None


def target_of(imported: Import, here: str, world: World) -> list[str]:
    """The files a from-import names: the module, or the files of the package it names."""
    folder = here.split("/")[:-1]
    named = list(filter(None, imported.module.split(".")))
    if imported.level:
        stems = ["/".join([*folder[: len(folder) - (imported.level - 1)], *named])]
    else:
        stems = [
            "/".join([region, *named])
            for region in sorted({each.split("/")[0] for each in world.paths})
        ]
    for stem in stems:
        if f"{stem}.py" in world.paths:
            return [f"{stem}.py"]
        if world.packages.get(stem):
            return world.packages[stem]
    return []


def _outside(imported: Import, paths: frozenset[str]) -> bool:
    """Whether the import names a module that is not of the region at all."""
    first = imported.module.split(".")[0]
    return not imported.level and not any(
        each.partition("/")[2].startswith(first) for each in paths
    )


def _named_after(vocabulary: Sequence[str], paths: list[tuple[str, ...]]) -> list[str]:
    """The terms some file or folder of the region is named after: the others have no home."""
    held = {name_of(PurePosixPath(*parts).stem) for parts in paths}
    held |= {name_of(part) for parts in paths for part in parts[1:-1]}
    return [term for term in vocabulary if name_of(term) in held]


def _homed(domain: Domain, modules: Mapping[str, Module]) -> list[Module]:
    """The modules of the homes of the domain: the file of a file home, the files of a folder."""
    return [
        module
        for path, module in modules.items()
        for home in domain.homes
        if path == home.path or (home.path.endswith("/") and path.startswith(home.path))
    ]


def _worded(term: str, domain: Domain, modules: Mapping[str, Module]) -> set[str]:
    """The classes and aliases of the homes whose name holds the word of the term."""
    homed = _homed(domain, modules)
    names = [one.name for module in homed for one in (*module.types, *module.read.aliases)]
    return {name for name in names if squashed(term) in squashed(name)}


def _place(term: str, domain: Domain, texts: Mapping[str, str], world: World) -> None:
    """Add the place of the term in the domain: its modules, types and files."""
    named = {made.name for home in domain.homes for each in home.files for made in each.types}
    held = files_of(domain, texts)
    for each in held:
        if each not in world.modules and (made := _parsed(texts[each])):
            world.modules[each] = made
    read = [world.modules[each] for each in held if each in world.modules]
    kinds = kin_of(
        named, [one for m in read for one in m.types], [one for m in read for one in m.read.aliases]
    )
    world.kin[(term, domain.path)] = kinds
    world.types[(term, domain.path)] = kinds | _worded(term, domain, world.modules)
    world.files[domain.path] = held
    for each in held:
        world.by_file.setdefault(each, []).append((term, domain.path))


def region_of(texts: Mapping[str, str]) -> World:
    """The files of the region and the files of each package, with no place and no module read."""
    world = World({}, frozenset("/".join(parts) for parts in kept_paths(texts)))
    for each in sorted(world.paths):
        world.packages.setdefault(each.rpartition("/")[0], []).append(each)
    return world


def world_of(vocabulary: Sequence[str], texts: Mapping[str, str]) -> World:
    """The places of the terms of the vocabulary that have a class named after them somewhere."""
    paths = kept_paths(texts)
    world = region_of(texts)
    for term in _named_after(vocabulary, paths):
        for domain in listing_of(term, texts).domains:
            if any(home.files for home in domain.homes):
                _place(term, domain, texts, world)
    return world


def resolved(name: str, path: str, world: World) -> tuple[set[Place], str | None]:
    """The places a name of a signature of the module is a type of, and the name when nothing
    accounts for it: no definition, no import and no builtin; None when it is accounted for."""
    module = world.modules[path].bound
    if name in module.defined:
        return {one for one in world.by_file.get(path, []) if name in world.types[one]}, None
    found = next((each for each in module.imports if each.local == name), None)
    if found is None:
        return set(), None if name in BUILTINS else f"{path}:{name}"
    sources = target_of(found, path, world)
    if not sources:
        return set(), None if _outside(found, world.paths) else f"{found.module}:{name}"
    return {
        one
        for each in sources
        for one in world.by_file.get(each, [])
        if found.name in world.types[one]
    }, None


def states_of(world: World) -> frozenset[str]:
    """The names of the family of every place, a class that only holds the word of a term left
    out: a function that returns one returns a state."""
    return frozenset(name for names in world.kin.values() for name in names)
