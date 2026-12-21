"""The files the Tasks of a work item name that a started work item names too.

A start is refused when a Task of the work item names a file that a Task not completed of another
started or blocked work item names (S-0168, B-0129), whatever its folder, unless the file is under
a shared path of `development.shared_paths` (README.md and docs/ by default). A text is read as the
brief of a Task is, up to its Out of bounds: alone, by the words path_words gives. A word is a
file when it holds a slash, is no URL and does not end in a slash (a folder names no file at start,
B-0087), or is a name with an extension.
"""

from flowgraph.item.commands import BACKLOG, ItemIdError, parse_item_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import TaskId
from flowgraph.work_item import WorkItemId, work_item_id_text
from flowgraph.work_item.overlap import shared_files

# The refusal of a start of a work item whose Tasks name a file a started work item names.
HELD = (
    "{item} cannot start: its Tasks name {file}, which the Tasks of {other}, started, name too:"
    " land {other} first, or name {file} after Read only: in a Task that does not change it"
)
# The refusal of a start of a Feature whose first work item names a file a started work item names.
FEATURE_HELD = (
    "{feature} cannot start: its work item {item} names {file}, which the Tasks of {other},"
    " started, name too: land {other} first, or name {file} after Read only: in a Task that"
    " does not change it"
)


class FilesHeldError(Exception):
    """A start of a work item whose Tasks name a file a started one names."""


def check_feature_files_free(
    feature: str, first: str, store: Store, shared: tuple[str, ...]
) -> None:
    """Raise FilesHeldError for the first file the first work item of the Feature shares."""
    rows = [row for kind in HELD_KINDS for row in store.find_work_item_rows(kind)]
    wanted = next((row for row in rows if row.id == first), None)
    if wanted is None:
        return
    for file, other in shared_files(rows, wanted, shared):
        raise FilesHeldError(
            FEATURE_HELD.format(feature=feature, item=first, file=file, other=other)
        )


def check_files_free(item: str, store: Store, shared: tuple[str, ...]) -> None:
    """Raise FilesHeldError with the one line of the criterion for the first file shared.

    A text that is no work item id, a Task, a Feature, whose start checks it, and a work item
    that is not in Backlog are left to the start.
    """
    try:
        item_id = parse_item_id(item, HELD_KINDS)
    except ItemIdError:
        return
    if isinstance(item_id, TaskId) or not isinstance(item_id, WorkItemId):
        return
    named = work_item_id_text(item_id)
    rows = [row for kind in HELD_KINDS for row in store.find_work_item_rows(kind)]
    wanted = next((row for row in rows if row.id == named and row.state == BACKLOG), None)
    if wanted is None:
        return
    for file, other in shared_files(rows, wanted, shared):
        raise FilesHeldError(HELD.format(item=named, file=file, other=other))
