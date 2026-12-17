"""The links fgraph about lists, as plain data a view reads from the record and git (S-0156).

Data alone: `about/view.py` and `about/file.py` read them, `about/text.py` words them.
"""

from dataclasses import dataclass, field
from datetime import datetime

from flowgraph.about.changed import Changed
from flowgraph.about.modelled import ModelFile
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import TermLine
from flowgraph.knowledge import KnowledgeRow
from flowgraph.term.category import Category
from flowgraph.term.declared import Triple
from flowgraph.term.workflow import Activity


@dataclass(frozen=True)
class Linked:
    """A work item or a Feature linked: its id, its bucket and its title, one line of the text."""

    id: str
    bucket: str
    title: str


@dataclass
class ItemLinks:
    """The links of a work item or a Feature, under the heading the text lists them by.

    The headings come in the order of the text, every one present, empty or not: feature,
    depends on, depended on by, filed during, filed here, supersedes, superseded by, amends and
    amended by for a work item; work items for a Feature. The types its commits changed are
    None for a work item with no commit and for a Feature (S-0329).
    """

    id: str
    title: str
    links: dict[str, list[Linked]]
    terms: list[TermLine]
    knowledge: list[KnowledgeRow]
    types: Changed | None = None


@dataclass(frozen=True)
class Reached:
    """A work item or a Feature about a term, with the term above it it was reached through.

    `via` is empty for the term itself.
    """

    id: str
    via: str


@dataclass(frozen=True)
class ReachedLine:
    """A knowledge line about a term, with the term above it it was reached through.

    `via` is empty for the term itself.
    """

    entry: KnowledgeEntry
    via: str


@dataclass(frozen=True)
class CarriedFile:
    """A file a term carries, with the ids of the completed work items about it that changed it."""

    path: str
    items: list[str]


@dataclass(frozen=True)
class CarriedTerm:
    """A term a file carries, with the ids of the completed work items about it that touched it."""

    name: str
    items: list[str]


@dataclass
class TermLinks:
    """A term with its head and what is about it and about every term above it.

    `relations` are the relations a user declared that name it, never walked to the term above.
    `activities` are those of a workflow in order, and None for a term of no workflow.
    """

    name: str
    meaning: str
    added: datetime
    is_a: tuple[str, ...]
    part_of: tuple[str, ...]
    kinds: list[str]
    parts: list[str]
    items: list[Reached] = field(default_factory=list[Reached])
    knowledge: list[ReachedLine] = field(default_factory=list[ReachedLine])
    files: list[CarriedFile] = field(default_factory=list[CarriedFile])
    model: list[ModelFile] = field(default_factory=list[ModelFile])
    unread: list[str] = field(default_factory=list[str])
    category: Category | None = None
    relations: list[Triple] = field(default_factory=list[Triple])
    activities: list[Activity] | None = None


@dataclass(frozen=True)
class TouchedTask:
    """A completed Task whose commit changed a file."""

    id: str
    commit: str
    title: str


@dataclass
class Touching:
    """A completed work item that touched a file, with the Tasks of it that did.

    `commit` is empty when a Task of it alone touched the file, which the text writes as `-`.
    """

    id: str
    commit: str
    title: str
    tasks: list[TouchedTask]


@dataclass
class FileLinks:
    """A file: the lines that govern it and the completed items whose commits touched it.

    `path` is the text as given.
    """

    path: str
    governed_by: list[KnowledgeEntry]
    touched_by: list[Touching]
    terms: list[CarriedTerm] = field(default_factory=list[CarriedTerm])


# What fgraph about reads: the links of an item, of a term or of a file.
type About = ItemLinks | TermLinks | FileLinks
