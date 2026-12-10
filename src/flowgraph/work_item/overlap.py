"""The files the Tasks of a work item name that a started work item names too, the overlap check.

Plain data read from the rows of a record: the check of a start (development.overlap) and the
status that lists the work items which can start (status.next) both read it here, so a line
status names is one a start would take (B-0132). A text is read as the brief of a Task is, up to
its Out of bounds: alone, by the words path_words gives. A word is a file when it holds a slash,
is no URL and does not end in a slash (B-0087), or is a name with an extension.
"""

from collections.abc import Iterable
from pathlib import PurePosixPath

from flowgraph.task import TaskRow
from flowgraph.work_item import IN_PROGRESS, WorkItemRow
from flowgraph.work_item.paths import OUT_OF_BOUNDS, path_words

_COMPLETED = "completed"


def _is_file(word: str, shared: tuple[str, ...]) -> bool:
    """Whether the word names a file outside the shared paths, as the module docstring reads it."""
    if word.endswith("/") or word.startswith(shared):
        return False
    return ("/" in word and "://" not in word) or bool(PurePosixPath(word).suffix)


def _files(tasks: Iterable[TaskRow], shared: tuple[str, ...]) -> frozenset[str]:
    """The files outside the shared paths that the brief of the Tasks not completed names."""
    texts = (
        text.partition(OUT_OF_BOUNDS)[0]
        for task in tasks
        if task.state != _COMPLETED
        for text in (task.title, task.expected_output, task.description)
    )
    words = frozenset().union(*(path_words(text) for text in texts))
    return frozenset(word for word in words if _is_file(word, shared))


def _meeting(mine: frozenset[str], theirs: Iterable[str]) -> list[str]:
    """The files both name, sorted."""
    return sorted(mine & frozenset(theirs))


def shared_files(
    rows: Iterable[WorkItemRow], item: WorkItemRow, shared: tuple[str, ...]
) -> list[tuple[str, str]]:
    """Each file the Tasks of the item name outside the shared paths, with the started row id.

    The rows are those of every kind; only a started or blocked one other than the item counts,
    by the Tasks it has not completed. The pairs are in the order of the rows, then of the files.
    """
    mine = _files(item.tasks, shared)
    return [
        (file, row.id)
        for row in rows
        if row.id != item.id and row.state in IN_PROGRESS
        for file in _meeting(mine, _files(row.tasks, shared))
    ]
