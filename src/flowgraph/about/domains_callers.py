"""The commands that run a move: public functions of the region that call it (S-0393).

A command of a move is a public top-level function of any file of the source region that calls the
move and returns no type of the family of the term. The call is of the name, resolved as S-0390
resolves a name: to the module that binds it, or to the files a from-import names; or of an
attribute of a module a from-import names, as `work_item.completed_work_item(...)`, resolved to
the files of that module or package. A function that returns a type of the family, as a loader or a
move built of moves, is none. Pure: the files are given as their texts.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace

from flowgraph.about.calls import Caller, callers_of
from flowgraph.about.domains_moves import Action, Actions, Command
from flowgraph.about.domains_world import World, region_of, target_of
from flowgraph.about.imports import Bound, Import, bound_of


@dataclass(frozen=True)
class Reading:
    """A file of the region read once: what its public functions call, and what it binds."""

    path: str
    callers: tuple[Caller, ...]
    bound: Bound


def reading_of(texts: Mapping[str, str]) -> list[Reading]:
    """Each file of the region read once, a file that is not valid Python left out."""
    found: list[Reading] = []
    for path in sorted(region_of(texts).paths):
        try:
            found.append(Reading(path, callers_of(texts[path]), bound_of(texts[path])))
        except SyntaxError, ValueError:
            continue
    return found


def _reached(name: str, reading: Reading, world: World) -> set[tuple[str, str]]:
    """The files and names a name called in the file may be: the file itself when it binds the
    name, the files a from-import of it names."""
    found = {(reading.path, name)} if name in reading.bound.defined else set()
    for each in reading.bound.imports:
        if each.local == name:
            found |= {(path, each.name) for path in target_of(each, reading.path, world)}
    return found


def _reached_by_attribute(
    base: str, name: str, reading: Reading, world: World
) -> set[tuple[str, str]]:
    """The files and names an attribute of a module a from-import names may be."""
    found: set[tuple[str, str]] = set()
    for each in reading.bound.imports:
        if each.local == base:
            module = ".".join(part for part in (each.module, each.name) if part)
            named = Import(module, each.level, name, base)
            found |= {(path, name) for path in target_of(named, reading.path, world)}
    return found


def _calls(made: Caller, reading: Reading, world: World) -> set[tuple[str, str]]:
    """The files and names a public function may call."""
    found: set[tuple[str, str]] = set()
    for name in made.names:
        found |= _reached(name, reading, world)
    for base, name in made.attributes:
        found |= _reached_by_attribute(base, name, reading, world)
    return found


type Reached = tuple[Caller, set[tuple[str, str]], str]


def with_commands(
    actions: Mapping[str, Actions | None], read: list[Reading], texts: Mapping[str, str]
) -> dict[str, Actions | None]:
    """The actions, each move with the commands that run it, sorted by domain then name."""
    world = region_of(texts)
    reached: list[Reached] = [
        (made, _calls(made, each, world), each.path)
        for each in read
        for made in each.callers
        if made.public
    ]
    return {
        key: held
        and replace(held, moves=tuple(_run(move, held.family, reached) for move in held.moves))
        for key, held in actions.items()
    }


def _run(move: Action, family: frozenset[str], reached: list[Reached]) -> Action:
    """The move with the commands that call it."""
    commands = {
        Command(made.signature.name, path.rpartition("/")[0])
        for made, calls, path in reached
        if (move.path, move.name) in calls and not family & set(made.signature.gives)
    }
    return replace(move, run_by=tuple(sorted(commands, key=lambda each: (each.domain, each.name))))
