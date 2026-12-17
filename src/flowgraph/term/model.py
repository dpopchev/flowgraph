"""A term of the project: a node of the record with no flow, kept as one file, `terms/gate.toml`.

A term is the name of a thing the project talks about and what it means. Its name is its id:
lowercase words of letters and digits joined by `-`, never one that reads as the id of an item.
It is in no bucket and no queue, since nothing is done to it: it is added, and removed when
nothing names it.
A term is related to others by a closed set of kinds, `is-a` and `part-of`, or by a relation a user
declared (flowgraph.term.declared); a relation is kept in the file of the term that names it, the
first, and the other side is read from the record.
"""

import re
import tomllib
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from flowgraph.criterion import EmptyPartError, said
from flowgraph.held import HeldTime, NoOffsetError, write_checked
from flowgraph.held.file_refusal import file_refusal
from flowgraph.record.parse_memo import Parse
from flowgraph.term.category import Category
from flowgraph.term.process import TermOf

# The directory of every term inside a record, one file per term, named by its name.
TERMS = "terms"

# A name: words of lowercase letters and digits, joined by one dash.
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")

# What reads as the id of an item: letters, a dash and a number, as F-0001 or S-0001.
ITEM_ID = re.compile(r"[A-Za-z]+-\d+")


# The kinds of relation between two terms, held once: a term is a kind of another or part of it.
IS_A = "is-a"
PART_OF = "part-of"
KINDS = (IS_A, PART_OF)


class TermError(ValueError):
    """A name that is no term name, or that reads as the id of an item."""


class TermNotFoundError(Exception):
    """A record that holds no term of the name asked for."""

    def __init__(self, name: str) -> None:
        super().__init__(f"no term {name!r} in the record")


class TermFileError(Exception):
    """A file named as a term in a record that does not hold one; names its path."""


class TermMismatchError(Exception):
    """A term read back different from the one written; its file is as it was before."""


@dataclass(frozen=True)
class Term:
    """A term of the project: its name, what it means, the time it was added and its relations.

    `is_a` names the terms it is a kind of and `part_of` those it is part of, each once, in order.
    `side` is the side its file says; term_of gives the side it is read on. `category` is the sort
    of thing of the business it names, None when its file says none. `relations` pairs each
    relation a user declared with the term it relates this one to, none by default.
    """

    name: str
    meaning: str
    added: datetime
    is_a: tuple[str, ...] = ()
    part_of: tuple[str, ...] = ()
    side: TermOf = TermOf.PROJECT
    category: Category | None = None
    relations: tuple[tuple[str, str], ...] = ()


def make_term(name: str, meaning: str, added: datetime) -> Term:
    """The term of that name and meaning, added at that time.

    Raises TermError when the name is no lowercase words joined by `-` or reads as the id of an
    item, and EmptyPartError when the meaning is blank.
    """
    if ITEM_ID.fullmatch(name):
        raise TermError(f"{name!r} reads as the id of an item: a term name is no id")
    if not NAME.fullmatch(name):
        raise TermError(
            f"{name!r} is no term name: lowercase words of letters and digits joined by -"
        )
    return Term(name, said("meaning", meaning), added)


def named_by(term: Term, kind: str) -> tuple[str, ...]:
    """The names of the terms the term is related to by that kind, in order of their relating."""
    return term.is_a if kind == IS_A else term.part_of


def relate(term: Term, kind: str, other: str) -> Term:
    """The term related to the other by that kind, the rest as it was.

    Raises TermError when the kind is outside the set, when the term is the other and when it is
    related so already.
    """
    if kind not in KINDS:
        raise TermError(f"{kind!r} is no kind of relation: {' or '.join(KINDS)}")
    if term.name == other:
        raise TermError(f"{term.name} cannot be {kind} itself")
    held = named_by(term, kind)
    if other in held:
        raise TermError(f"{term.name} is {kind} {other} already")
    return replace(term, **{kind.replace("-", "_"): (*held, other)})


def unrelate(term: Term, kind: str, other: str) -> Term:
    """The term with its relation of that kind to the other taken back, the rest as it was.

    Raises TermError when the kind is outside the set and when the term is not related so.
    """
    if kind not in KINDS:
        raise TermError(f"{kind!r} is no kind of relation: {' or '.join(KINDS)}")
    held = named_by(term, kind)
    if other not in held:
        raise TermError(f"{term.name} is not {kind} {other}")
    return replace(term, **{kind.replace("-", "_"): tuple(each for each in held if each != other)})


def is_term_name(text: str) -> bool:
    """True when the text is written as a term name: a term is shown by it, an item by its id."""
    return NAME.fullmatch(text) is not None and ITEM_ID.fullmatch(text) is None


class _TermFile(BaseModel):
    """What the file of a term holds."""

    model_config = ConfigDict(extra="forbid")

    name: str
    meaning: str
    added: HeldTime
    is_a: list[str] = []
    part_of: list[str] = []
    side: TermOf = TermOf.PROJECT
    category: Category | None = None
    relations: dict[str, list[str]] = {}


def term_file(record: Path, name: str) -> Path:
    """The path of the file of the term of that name in the record."""
    return record / TERMS / f"{name}.toml"


def parse_term(text: str, source: object, parse: Parse = tomllib.loads) -> Term:
    """The term the text of a file holds, built through its constructor.

    Raises TermFileError naming the source (a path) when the text holds no term; a key the model
    does not take is refused in one line, the first such error; a time with no offset is refused so.
    """
    try:
        held = _TermFile.model_validate(parse(text))
        made = make_term(held.name, held.meaning, held.added)
        return replace(
            made,
            is_a=tuple(held.is_a),
            part_of=tuple(held.part_of),
            side=held.side,
            category=held.category,
            relations=tuple((each, to) for each, ends in held.relations.items() for to in ends),
        )
    except ValidationError as error:
        raise TermFileError(f"{source} holds no term: {file_refusal(error)}") from error
    except (
        tomllib.TOMLDecodeError,
        TermError,
        EmptyPartError,
        NoOffsetError,
    ) as error:
        raise TermFileError(f"{source} holds no term: {error}") from error


def _read_file(path: Path, parse: Parse) -> Term:
    """The term one file holds; TermFileError naming the path when it holds none."""
    return parse_term(path.read_text(encoding="utf-8"), path, parse)


def read_term(record: Path, name: str, parse: Parse = tomllib.loads) -> Term:
    """Adapter: the term of that name in the record, whole.

    Raises TermNotFoundError when the record holds no such term and TermFileError when its file
    does not hold a term of that name.
    """
    path = term_file(record, name)
    if not path.is_file():
        raise TermNotFoundError(name)
    held = _read_file(path, parse)
    if held.name != name:
        raise TermFileError(f"{path} holds no term: it is named {held.name!r}, not {name!r}")
    return held


def read_term_names(record: Path) -> list[str]:
    """Adapter: the names of the terms in the record, as their files are named, in no order."""
    return [path.stem for path in (record / TERMS).glob("*.toml")]


def write_term(record: Path, term: Term) -> None:
    """Adapter: write the term as its one file in the record.

    It is written beside its file and read back before it replaces it. Raises TermMismatchError
    naming the file when the term read back differs; the file is then as it was before.
    """
    path = term_file(record, term.name)
    primitives: dict[str, object] = {
        "name": term.name,
        "meaning": term.meaning,
        "added": term.added,
    }
    if term.is_a:
        primitives["is_a"] = list(term.is_a)
    if term.part_of:
        primitives["part_of"] = list(term.part_of)
    if term.side is TermOf.PROCESS:
        primitives["side"] = term.side.value
    if term.category is not None:
        primitives["category"] = term.category.value
    if term.relations:
        held = term.relations
        primitives["relations"] = {by: [to for of, to in held if of == by] for by, _ in held}
    write_checked(
        path,
        primitives,
        lambda beside: _read_file(beside, tomllib.loads) == term,
        TermMismatchError(f"{path}: the term written reads back different"),
    )


def delete_term(record: Path, name: str) -> None:
    """Adapter: remove the file of the term of that name from the record.

    Raises TermNotFoundError when the record holds no such term.
    """
    path = term_file(record, name)
    if not path.is_file():
        raise TermNotFoundError(name)
    path.unlink()
