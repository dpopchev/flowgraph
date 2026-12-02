"""The source and test files the Tasks of a work item name that a started work item names too.

A start is refused when a Task of the work item names a path under src/ or tests/ that a Task not
completed of another started or blocked work item names (S-0168); a shared README.md or
docs/domain-model.md, like any other path, refuses nothing. A text is read as the brief of a Task
is, up to its Out of bounds: alone, by the words path_words gives.
"""

from collections.abc import Iterable

from flowgraph.development.named_files import OUT_OF_BOUNDS, path_words
from flowgraph.item.commands import BACKLOG, ItemIdError, parse_item_id
from flowgraph.record.store import KINDS, Store
from flowgraph.task import TaskId, TaskRow
from flowgraph.work_item import IN_PROGRESS, WorkItemId, WorkItemRow, work_item_id_text

# The refusal of a start of a work item whose Tasks name a file a started work item names.
HELD = (
    "{item} cannot start: its Tasks name {file}, which the Tasks of {other}, started, name too:"
    " land {other} first"
)
# The refusal of a start of a Feature whose first work item names a file a started work item names.
FEATURE_HELD = (
    "{feature} cannot start: its work item {item} names {file}, which the Tasks of {other},"
    " started, name too: land {other} first"
)
_COMPLETED = "completed"
_SOURCE = ("src/", "tests/")


class FilesHeldError(Exception):
    """A start of a work item whose Tasks name a source or test file a started one names."""


def _files(tasks: Iterable[TaskRow]) -> frozenset[str]:
    """The paths under src or tests that the brief of the Tasks not completed names."""
    texts = (
        text.partition(OUT_OF_BOUNDS)[0]
        for task in tasks
        if task.state != _COMPLETED
        for text in (task.title, task.expected_output, task.description)
    )
    words = frozenset().union(*(path_words(text) for text in texts))
    return frozenset(word for word in words if word.startswith(_SOURCE))


def _meeting(mine: frozenset[str], theirs: Iterable[str]) -> list[str]:
    """The files both name, a file under a directory the other names counting as named by both."""
    held = tuple(theirs)
    found = {
        file
        for file in mine
        for other in held
        if file == other or (other.endswith("/") and file.startswith(other))
    }
    found |= {
        other for file in mine for other in held if file.endswith("/") and other.startswith(file)
    }
    return sorted(found)


def shared_files(rows: Iterable[WorkItemRow], item: WorkItemRow) -> list[tuple[str, str]]:
    """Each file of src or tests the Tasks of the item name, with the id of the started row.

    The rows are those of every kind; only a started or blocked one other than the item counts,
    by the Tasks it has not completed. The pairs are in the order of the rows, then of the files.
    """
    mine = _files(item.tasks)
    return [
        (file, row.id)
        for row in rows
        if row.id != item.id and row.state in IN_PROGRESS
        for file in _meeting(mine, _files(row.tasks))
    ]


def check_feature_files_free(feature: str, first: str, store: Store) -> None:
    """Raise FilesHeldError for the first file the first work item of the Feature shares."""
    rows = [row for kind in KINDS for row in store.find_work_item_rows(kind)]
    wanted = next((row for row in rows if row.id == first), None)
    if wanted is None:
        return
    for file, other in shared_files(rows, wanted):
        raise FilesHeldError(
            FEATURE_HELD.format(feature=feature, item=first, file=file, other=other)
        )


def check_files_free(item: str, store: Store) -> None:
    """Raise FilesHeldError with the one line of the criterion for the first file shared.

    A text that is no work item id, a Task, a Feature, whose start checks it, and a work item
    that is not in Backlog are left to the start.
    """
    try:
        item_id = parse_item_id(item)
    except ItemIdError:
        return
    if isinstance(item_id, TaskId) or not isinstance(item_id, WorkItemId):
        return
    named = work_item_id_text(item_id)
    rows = [row for kind in KINDS for row in store.find_work_item_rows(kind)]
    wanted = next((row for row in rows if row.id == named and row.state == BACKLOG), None)
    if wanted is None:
        return
    for file, other in shared_files(rows, wanted):
        raise FilesHeldError(HELD.format(item=named, file=file, other=other))
