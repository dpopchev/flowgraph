"""The brief of a work item as plain data, and which lines govern a path its Tasks name."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.development.named_files import files_not_named
from flowgraph.knowledge.model import KnowledgeRow
from flowgraph.task.model import TaskRow
from flowgraph.work_item.views import WorkItemDetail


@dataclass(frozen=True)
class TermLine:
    """A term the work item, its Feature or a line that governs it is about, with its meaning."""

    name: str
    meaning: str


@dataclass(frozen=True)
class FeatureBrief:
    """The Feature of a work item: its id, the bucket it is listed in, its title and its lines."""

    id: str
    bucket: str
    title: str
    description: str
    knowledge: tuple[KnowledgeRow, ...]


@dataclass(frozen=True)
class Superseded:
    """A line that governs a path a Task of the work item names, superseded since its start.

    Its ref (as S-0001#1), the ref of the later line that supersedes it and the time of that line.
    """

    old: str
    new: str
    noted: datetime


@dataclass(frozen=True)
class Brief:
    """A work item whole with what a coordinator hands an agent beside it.

    The branch and the worktree git holds for it, none when it has none; its Feature, none for a
    work item that stands alone; the live lines of the record that govern a path its Tasks name,
    those no later line supersedes, newest first; and the terms it, its Feature or one of those
    lines is about, each once.

    The lines superseded since the start, in the order of the lines that supersede them; none for
    a work item not started.
    """

    detail: WorkItemDetail
    branch: str | None
    worktree: Path | None
    feature: FeatureBrief | None
    governed_by: tuple[KnowledgeEntry, ...]
    terms: tuple[TermLine, ...]
    superseded: tuple[Superseded, ...] = ()


def governing(entries: Iterable[KnowledgeEntry], tasks: Sequence[TaskRow]) -> list[KnowledgeEntry]:
    """The entries that govern a path a Task names, in the order given.

    A path is named by the rule fgraph complete holds a commit to (files_not_named): a word of
    the title, the expected output or the description of a Task, read as the gate reads it.
    """
    texts = [
        part for task in tasks for part in (task.title, task.expected_output, task.description)
    ]
    return [
        entry
        for entry in entries
        if any(not files_not_named([path], texts) for path in entry.governs)
    ]


def named_paths(paths: Sequence[str], tasks: Sequence[TaskRow]) -> list[str]:
    """The paths a Task names, in the order given, by the rule of governing.

    A path stands as a whole path in the title, the expected output or the description of a
    Task, read as governing reads them: the paths files_not_named does not return (B-0055).
    """
    texts = [
        part for task in tasks for part in (task.title, task.expected_output, task.description)
    ]
    unnamed = set(files_not_named(paths, texts))
    return [path for path in paths if path not in unnamed]


def superseded_since(
    entries: Sequence[KnowledgeEntry], tasks: Sequence[TaskRow], started: datetime | None
) -> list[Superseded]:
    """The lines governing a path a Task names that a line noted after the start supersedes.

    None when started is None. Times compare to the second, as both are kept; the old line is
    read from every entry, the superseded ones too.
    """
    if started is None:
        return []
    by_ref = {entry.ref: entry for entry in entries if entry.ref}
    return [
        Superseded(ref, entry.ref, entry.noted)
        for entry in entries
        if entry.noted > started
        for ref in entry.supersedes
        if ref in by_ref and governing([by_ref[ref]], tasks)
    ]
