"""The actions of a domain that change the state of a term: functions over its types (S-0389).

A type of the term is a class named after it. A kin type is a class of the domain that shares a
base with it, or is joined with it in an alias union, the union itself too. A move takes a type of
the term or a kin of it and returns one it does not take; an update returns what it takes. A
function that takes no such type, as a constructor, is neither. Pure: the files are given as texts.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from flowgraph.about.domains import Domain, Home, kept_paths
from flowgraph.about.model import ModelType, types_of
from flowgraph.about.signatures import Alias, Signature, signatures_of


@dataclass(frozen=True)
class Command:
    """A public function that runs a move: its name and the folder of the module that holds it."""

    name: str
    domain: str


@dataclass(frozen=True)
class Action:
    """A public function of a domain over the types of a term: its module, its name, the types
    it takes and the types it returns, and for a move the commands that run it (S-0393)."""

    path: str
    name: str
    takes: tuple[str, ...]
    gives: tuple[str, ...]
    run_by: tuple[Command, ...] = ()


@dataclass(frozen=True)
class Actions:
    """The moves of a domain, that return a type they do not take, and its updates, with the family
    of the term the domain holds: the names of its types (S-0393)."""

    moves: tuple[Action, ...]
    updates: tuple[Action, ...]
    family: frozenset[str] = frozenset()


def files_of(domain: Domain, texts: Mapping[str, str]) -> list[str]:
    """The files read for the functions of a domain, in path order.

    A folder home reads every file of its folder, a file home every file of its package, and a
    loose module only itself.
    """
    paths = ["/".join(parts) for parts in kept_paths(texts)]
    found: set[str] = set()
    for home in domain.homes:
        if home.path.endswith("/"):
            found.update(path for path in paths if path.startswith(home.path))
        elif home.path == domain.path:
            found.add(home.path)
        else:
            found.update(path for path in paths if path.rpartition("/")[0] == domain.path)
    return sorted(found)


def kin_of(named: set[str], types: list[ModelType], aliases: list[Alias]) -> set[str]:
    """The named classes, the classes that share a base of the domain with one of them or have one
    as a base, and the aliases that join one of them, with the classes they join."""
    held = {each.name for each in types} | {each.name for each in aliases}
    bases = {base for each in types if each.name in named for base in each.bases if base in held}
    kin = set(named)
    kin.update(each.name for each in types if (bases | named) & set(each.bases))
    for each in aliases:
        if named & set(each.members):
            kin.add(each.name)
            kin.update(name for name in each.members if name in held)
    return kin


def _action(path: str, made: Signature, kin: set[str]) -> tuple[Action, bool] | None:
    """The function as an action, with whether it is an update; None when it takes no type of
    the term or returns none."""
    takes = tuple(name for name in made.takes if name in kin)
    gives = tuple(name for name in made.gives if name in kin)
    if not takes or not gives:
        return None
    return Action(path, made.name, takes, gives), set(gives) <= set(takes)


def _own(home: Home) -> set[str]:
    """The names of the classes named after the term that the home defines."""
    return {made.name for each in home.files for made in each.types}


def actions_of(domain: Domain, texts: Mapping[str, str]) -> Actions | None:
    """The moves and the updates of the domain over the term, None when it holds no class named
    after the term. A file that is not valid Python holds nothing."""
    named = {name for home in domain.homes for name in _own(home)}
    if not named:
        return None
    types: list[ModelType] = []
    aliases: list[Alias] = []
    functions: list[tuple[str, Signature]] = []
    for path in files_of(domain, texts):
        try:
            types += types_of(texts[path])
            read = signatures_of(texts[path])
        except SyntaxError, ValueError:
            continue
        aliases += read.aliases
        functions += [(path, each) for each in read.functions]
    kin = kin_of(named, types, aliases)
    found = [made for path, each in functions if (made := _action(path, each, kin))]
    return Actions(
        tuple(each for each, update in found if not update),
        tuple(each for each, update in found if update),
        frozenset(kin),
    )
