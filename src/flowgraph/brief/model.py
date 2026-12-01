"""The brief of a work item as plain data, and which lines govern a path its Tasks name."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from flowgraph.development.named_files import files_not_named
from flowgraph.knowledge.list import KnowledgeEntry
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
class Brief:
    """A work item whole with what a coordinator hands an agent beside it.

    The branch and the worktree git holds for it, none when it has none; its Feature, none for a
    work item that stands alone; the live lines of the record that govern a path its Tasks name,
    those no later line supersedes, newest first; and the terms it, its Feature or one of those
    lines is about, each once.
    """

    detail: WorkItemDetail
    branch: str | None
    worktree: Path | None
    feature: FeatureBrief | None
    governed_by: tuple[KnowledgeEntry, ...]
    terms: tuple[TermLine, ...]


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
