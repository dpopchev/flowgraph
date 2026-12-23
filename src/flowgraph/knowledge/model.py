"""A knowledge line: what a work item learned, kept on it in the order it was noted.

A line is never amended or removed, but for its side, set once by fgraph place: a later line
supersedes one by naming its ref. Its kind is a sum type: the finding, the decision and the
deviation. It may carry one mark, given when it is noted and never changed.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, assert_never

from flowgraph.criterion import said
from flowgraph.knowledge.ends import SIDES
from flowgraph.knowledge.words import LineKind, LineMark


@dataclass(frozen=True)
class Finding:
    """The kind of a line that states what the work learned."""


@dataclass(frozen=True)
class Decision:
    """The kind of a line that states what was decided."""


@dataclass(frozen=True)
class Deviation:
    """The kind of a line that states a change to what a started item was agreed to do."""


# The kind of knowledge a line holds.
KnowledgeKind = Finding | Decision | Deviation

# The three kinds there are.
FINDING = Finding()
DECISION = Decision()
DEVIATION = Deviation()


@dataclass(frozen=True)
class StandingMark:
    """The mark of a line that holds until a later line supersedes it."""


@dataclass(frozen=True)
class OpenMark:
    """The mark of a line not settled yet."""


@dataclass(frozen=True)
class NoMark:
    """The mark of a line noted with no mark."""


# The mark a line may carry.
Mark = StandingMark | OpenMark | NoMark

# The three marks there are.
STANDING = StandingMark()
OPEN = OpenMark()
UNMARKED = NoMark()


class MarkError(ValueError):
    """The word is no mark."""


class SideError(ValueError):
    """The word is no side of a line."""


@dataclass(frozen=True)
class KnowledgeLine:
    """One line of knowledge: its kind, its text, when it was noted and the terms it is about.

    It may govern files, each a path kept as written and never checked against the disk.
    """

    kind: KnowledgeKind
    text: str
    noted: datetime
    about: tuple[str, ...] = ()
    governs: tuple[str, ...] = ()
    mark: Mark = UNMARKED
    supersedes: tuple[str, ...] = ()
    side: str = ""


@dataclass
class KnowledgeRow:
    """One line of knowledge as plain data, as a view reads it: the name of its kind first.

    superseded_by holds the refs of the lines that supersede this one, set by the view that reads
    the record; it is empty as the item holds the line.
    """

    kind: str
    noted: datetime
    text: str
    about: list[str] = field(default_factory=list[str])
    governs: list[str] = field(default_factory=list[str])
    mark: str = ""
    supersedes: list[str] = field(default_factory=list[str])
    superseded_by: list[str] = field(default_factory=list[str])
    side: str = ""


def kind_name(kind: KnowledgeKind) -> str:
    """The kind as the record writes it."""
    match kind:
        case Finding():
            return LineKind.FINDING.value
        case Decision():
            return LineKind.DECISION.value
        case Deviation():
            return LineKind.DEVIATION.value
        case _ as unreachable:
            assert_never(unreachable)


def make_mark(word: str | None) -> Mark:
    """The mark a word names: standing or open, or no mark for None.

    Raises MarkError for any other word.
    """
    match word:
        case None:
            return UNMARKED
        case LineMark.STANDING:
            return STANDING
        case LineMark.OPEN:
            return OPEN
        case _:
            raise MarkError(f"{word!r} is no mark: standing or open")


def mark_name(mark: Mark) -> str:
    """The mark as the record writes it: standing, open or the empty text."""
    match mark:
        case StandingMark():
            return LineMark.STANDING.value
        case OpenMark():
            return LineMark.OPEN.value
        case NoMark():
            return ""
        case _ as unreachable:
            assert_never(unreachable)


def make_knowledge_line(
    kind: KnowledgeKind,
    text: str,
    noted: datetime,
    about: tuple[str, ...] = (),
    governs: tuple[str, ...] = (),
    mark: Mark = UNMARKED,
    supersedes: tuple[str, ...] = (),
    side: str = "",
) -> KnowledgeLine:
    """The line of that kind and text, noted at that time, kept to the second, about those terms.

    It governs the files given, carries the mark given, supersedes the lines of the refs given and
    is placed on the side given: project or process, or the empty text for none, never guessed.

    Raises EmptyPartError naming the text when it is blank and SideError for another side.
    """
    if side and side not in SIDES:
        raise SideError(f"{side!r} is no side: {' or '.join(SIDES)}")
    noted = noted.replace(microsecond=0)
    return KnowledgeLine(kind, said("text", text), noted, about, governs, mark, supersedes, side)


def knowledge_row(line: KnowledgeLine) -> KnowledgeRow:
    """The line as the row a view reads."""
    return KnowledgeRow(
        kind_name(line.kind),
        line.noted,
        line.text,
        list(line.about),
        list(line.governs),
        mark_name(line.mark),
        list(line.supersedes),
        side=line.side,
    )


def line_ref(item: str, place: int) -> str:
    """The ref of the line at that place among the lines of the item of that id, as S-0001#2.

    The place is counted from 1 in the order noted. The ref is stable because a line is never
    amended or removed and is added after the lines the item keeps.
    """
    return f"{item}#{place}"


def with_refs(item: str, parts: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """The parts of the lines of the item, each with the key ref of its place counted from 1."""
    return [{**part, "ref": line_ref(item, n)} for n, part in enumerate(parts, 1)]


class KnowledgeFields(Protocol):
    """The parts every JSON knowledge line holds: a row of a view or an entry of a list."""

    @property
    def about(self) -> Sequence[str]: ...

    @property
    def governs(self) -> Sequence[str]: ...

    @property
    def kind(self) -> str: ...

    @property
    def mark(self) -> str: ...

    @property
    def noted(self) -> datetime: ...

    @property
    def side(self) -> str: ...

    @property
    def supersedes(self) -> Sequence[str]: ...

    @property
    def text(self) -> str: ...


def knowledge_fields(line: KnowledgeFields) -> dict[str, Any]:
    """The eight keys every JSON knowledge line holds; an empty mark or side is null."""
    return {
        "about": list(line.about),
        "governs": list(line.governs),
        "kind": line.kind,
        "mark": line.mark or None,
        "noted": line.noted.isoformat(),
        "side": line.side or None,
        "supersedes": list(line.supersedes),
        "text": line.text,
    }
