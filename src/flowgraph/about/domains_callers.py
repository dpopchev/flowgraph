"""The commands that run a move: public functions of the region that reach it (S-0393, S-0394).

A command of a move is a public top-level function of any file of the source region that calls the
move, directly or through other functions, and returns no state. The walk goes up from the move
through its callers: a private function and a public one that returns a state of any term (a type of
the family of a term, as the world of S-0390 has them) are passed through to what calls them; the
first public function that returns no state is the command, and the walk stops there. A function
met twice is passed once, which cuts a cycle. The call is of the name, resolved as S-0390
resolves a name: to the module that binds it, or to the files a from-import names; or of an
attribute of a module a from-import names, as `work_item.completed_work_item(...)`, resolved to
the files of that module or package. A call whose value is thrown away is no edge of the walk.
Pure: the files are given as their texts.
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


type Key = tuple[str, str]
type Node = tuple[Caller, str]


def _callers_by(read: list[Reading], world: World) -> tuple[dict[Key, Node], dict[Key, set[Key]]]:
    """Each function of the region by its file and name, and for each function the functions that
    call it."""
    nodes: dict[Key, Node] = {}
    callers: dict[Key, set[Key]] = {}
    for each in read:
        for made in each.callers:
            here = (each.path, made.signature.name)
            nodes[here] = (made, each.path)
            for called in _calls(made, each, world):
                callers.setdefault(called, set()).add(here)
    return nodes, callers


def with_commands(
    actions: Mapping[str, Actions | None],
    read: list[Reading],
    texts: Mapping[str, str],
    states: frozenset[str],
) -> dict[str, Actions | None]:
    """The actions, each move with the commands that run it, sorted by domain then name."""
    nodes, callers = _callers_by(read, region_of(texts))
    return {
        key: held
        and replace(held, moves=tuple(_run(move, nodes, callers, states) for move in held.moves))
        for key, held in actions.items()
    }


def _run(
    move: Action, nodes: dict[Key, Node], callers: dict[Key, set[Key]], states: frozenset[str]
) -> Action:
    """The move with the commands that reach it, found by walking up through its callers."""
    seen: set[Key] = {(move.path, move.name)}
    todo = list(seen)
    commands: set[Command] = set()
    while todo:
        for key in callers.get(todo.pop(), ()):
            if key in seen:
                continue
            seen.add(key)
            made, path = nodes[key]
            if not made.public or states & set(made.signature.gives):
                todo.append(key)
            else:
                commands.add(Command(made.signature.name, path.rpartition("/")[0]))
    return replace(move, run_by=tuple(sorted(commands, key=lambda each: (each.domain, each.name))))
