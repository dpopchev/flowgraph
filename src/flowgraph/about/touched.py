"""What a knowledge line touched: the files it governs, the lines that supersede it, and the
started work items whose Tasks name one of those files (S-0177).

It reads plain data and changes nothing.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from flowgraph.brief.model import named_paths
from flowgraph.knowledge.list import KnowledgeEntry
from flowgraph.status import BUCKETS
from flowgraph.work_item import IN_PROGRESS, WorkItemRow


@dataclass(frozen=True)
class StartedOn:
    """A started or blocked work item and the files of the line its Tasks name."""

    id: str
    bucket: str
    title: str
    names: tuple[str, ...]


@dataclass(frozen=True)
class LineTouched:
    """A line, the lines that supersede it and the started work items on its files."""

    line: KnowledgeEntry
    superseded_by: tuple[KnowledgeEntry, ...]
    started: tuple[StartedOn, ...]


def line_touched(
    ref: str, entries: Sequence[KnowledgeEntry], rows: Iterable[WorkItemRow]
) -> LineTouched | None:
    """What the line of that ref touched; None when no entry holds the ref.

    The lines that supersede it come in the order given. A row started or blocked is listed with
    the files of the line its Tasks name, every Task read, completed ones too, when it names any.
    """
    line = next((entry for entry in entries if entry.ref == ref), None)
    if line is None:
        return None
    superseded_by = tuple(entry for entry in entries if ref in entry.supersedes)
    started = tuple(
        StartedOn(row.id, _bucket_of(row.state), row.title, tuple(names))
        for row in rows
        if row.state in IN_PROGRESS
        if (names := named_paths(line.governs, row.tasks))
    )
    return LineTouched(line, superseded_by, started)


def _bucket_of(state: str) -> str:
    """The bucket a work item in that state is listed in."""
    return next(name for name, states in BUCKETS if state in states)
