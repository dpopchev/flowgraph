"""The types a work item changed: the types of two texts of each source file compared (S-0329).

Pure: each path is given with its text before and its text after, none for a file absent on that
side, and nothing is read from the disk or from git.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath

from flowgraph.about.model import ModelMember, ModelType, types_of
from flowgraph.shortfall.modules import normal
from flowgraph.shortfall.parts import matches, wholes_of

Sides = tuple[str | None, str | None]
"""The text of a source file before and after, None where the file is absent on that side."""


class Change(StrEnum):
    """How a type differs between the two texts: it is new, gone, or its parts differ."""

    ADDED = "added"
    CHANGED = "changed"
    REMOVED = "removed"


@dataclass(frozen=True)
class TypeChange:
    """A type that differs: the term it is listed under (None for no term), its name, its path,
    how it changed and the detail of a change, each as `+ total: int`, `- total: int` or
    `+ base X`; the detail of an added or a removed type is empty."""

    term: str | None
    name: str
    path: str
    change: Change
    detail: tuple[str, ...] = ()


@dataclass(frozen=True)
class Changed:
    """The types that differ, the terms first by name then no term, and the paths left out
    because a text of them is not valid Python."""

    types: tuple[TypeChange, ...]
    unread: tuple[str, ...]


def _names_of(path: str) -> set[str]:
    """The normal names a module path answers to: its stem and each folder below src/.

    A file whose name starts with _ or . answers to none, as the read of a model skips it.
    """
    parts = PurePosixPath(path).parts
    below = parts[1:] if parts[0] == "src" else parts
    if below[-1].startswith(("_", ".")):
        return set()
    return {normal(PurePosixPath(below[-1]).stem), *(normal(each) for each in below[:-1])}


def _member_text(member: ModelMember) -> str:
    """A member as `NAME = VALUE`, the name alone when its value is no literal."""
    return member.name if member.value is None else f"{member.name} = {member.value}"


def _detail(before: ModelType, after: ModelType) -> tuple[str, ...]:
    """The lines that say how a type differs: bases, fields, then members, `-` before `+`."""
    held = {
        "base ": (before.bases, after.bases),
        "": (
            tuple(f"{each.name}: {each.annotation}" for each in before.fields),
            tuple(f"{each.name}: {each.annotation}" for each in after.fields),
        ),
        "member ": (
            tuple(_member_text(each) for each in before.members),
            tuple(_member_text(each) for each in after.members),
        ),
    }
    lines: list[str] = []
    for label, (was, now) in held.items():
        lines += [f"- {label}{each}" for each in was if each not in now]
        lines += [f"+ {label}{each}" for each in now if each not in was]
    return tuple(lines)


def _compared(
    before: Sequence[ModelType], after: Sequence[ModelType]
) -> list[tuple[ModelType, Change, tuple[str, ...]]]:
    """Each type that differs, in the order of the after types then the removed ones."""
    was = {each.name: each for each in before}
    found: list[tuple[ModelType, Change, tuple[str, ...]]] = []
    for each in after:
        if each.name not in was:
            found.append((each, Change.ADDED, ()))
        elif was[each.name] != each:
            found.append((each, Change.CHANGED, _detail(was[each.name], each)))
    now = {each.name for each in after}
    found += [(each, Change.REMOVED, ()) for each in before if each.name not in now]
    return found


def _terms_of(
    path: str, name: str, terms: Sequence[str], part_of: Mapping[str, Sequence[str]]
) -> list[str]:
    """The terms a type of a module is listed under: those the module is named after, and those
    named like the type whose whole the module is named after (S-0304)."""
    named = _names_of(path)
    return [
        term
        for term in terms
        if normal(term) in named
        or (
            matches(name, term)
            and any(normal(whole) in named for whole in wholes_of(term, part_of))
        )
    ]


def changed_types(
    sources: Mapping[str, Sides], terms: Sequence[str], part_of: Mapping[str, Sequence[str]]
) -> Changed:
    """The types that differ between the text before and after of each path, by term.

    A type is listed under every term its module (or the module of its whole) answers to, else
    under no term. A path with a text that is not valid Python is left out and named in unread.
    """
    found: list[TypeChange] = []
    unread: list[str] = []
    for path, (before, after) in sources.items():
        try:
            was = types_of(before) if before is not None else []
            now = types_of(after) if after is not None else []
        except SyntaxError, ValueError:  # a null byte is no Python either
            unread.append(path)
            continue
        for kind, change, detail in _compared(was, now):
            under = _terms_of(path, kind.name, terms, part_of) or [None]
            found += [TypeChange(term, kind.name, path, change, detail) for term in under]
    return Changed(tuple(sorted(found, key=_order)), tuple(unread))


def _order(each: TypeChange) -> tuple[bool, str]:
    """The place of a type in the list: the terms by name, then no term."""
    return each.term is None, each.term or ""
