"""The completed items whose commits touched a file, listed: a view read from git, never stored.

A file is a derived node of the record. The record names the commit each completed work item
and each completed Task was completed at; git names the files a commit changed.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from flowgraph.about.carried import file_terms
from flowgraph.about.links import FileLinks, TouchedTask, Touching
from flowgraph.across.knowledge_governed import governing, placed
from flowgraph.development.commit import OpenGit
from flowgraph.item.id import ItemIdError
from flowgraph.status import COMPLETED
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

# Whether a commit changed the file asked about.
Touched = Callable[[str], bool]

# The time of a completed work item the record gives none for: before every other.
_BEFORE_ALL = datetime.min.replace(tzinfo=UTC)


def is_file_here(text: str, directory: Path) -> bool:
    """True when the text names a file, from the directory fgraph runs in."""
    return (directory / text).is_file()


def is_governed(text: str, directory: Path, store: Store, open_git: OpenGit) -> bool:
    """True when a line of the record governs the file the text names, on the disk or not."""
    return bool(governing(text, directory, store, open_git))


def is_touched(text: str, directory: Path, open_git: OpenGit) -> bool:
    """True when a commit of the history of HEAD changed the file the text names (S-0080).

    The path is taken from the directory fgraph runs in, a file a later commit deleted too. False
    outside a git work tree and for a path that leads out of it, git not asked then.
    """
    work_tree = open_git(directory)
    file = placed(text, directory, work_tree)
    return work_tree is not None and file is not None and work_tree.touched_path(file)


def file_links(text: str, directory: Path, store: Store, open_git: OpenGit) -> FileLinks:
    """The lines that govern the file, then the completed items whose commit changed it.

    The path is taken from the directory fgraph runs in. The lines come first, newest first. A
    work item has its commit when its own commit changed the file, none when only a Task of it
    did, and a Task is held under its work item. Outside a git work tree, or for a path outside
    the one of the directory, the lines that govern it alone are held. Raises ItemIdError there
    when no line governs it.
    """
    work_tree = open_git(directory)
    governed = governing(text, directory, store, open_git, settled_only=True)
    file = placed(text, directory, work_tree)
    if work_tree is None or file is None:
        if governed:
            return FileLinks(text, governed, [])
        if work_tree is None:
            raise ItemIdError(
                f"{text!r} is a file: the answer for a file is read from git, and {directory}"
                " is inside no git work tree"
            )
        raise ItemIdError(
            f"{text!r} is outside the git work tree {work_tree.path.resolve()}: the answer for a"
            " file is read from git"
        )

    done = [row for row in held_rows_by_id(store).values() if row.state == COMPLETED]
    changed = work_tree.changed_files_of(
        [commit for row in done for commit in (row.commit, *(task.commit for task in row.tasks))]
    )

    def touched(commit: str) -> bool:
        return file in (changed.get(commit) or [])

    found = (_touching(row, touched) for row in sorted(done, key=_completed, reverse=True))
    touching = [each for each in found if each]
    return FileLinks(
        text, governed, touching, file_terms(touching, {row.id: row.about for row in done})
    )


def _completed(row: WorkItemRow) -> datetime:
    """The time the work item was completed."""
    return row.completed or _BEFORE_ALL


def _touching(row: WorkItemRow, touched: Touched) -> Touching | None:
    """The work item as the file touched it: its own commit, then each Task of it that did."""
    own = touched(row.commit)
    tasks = [
        TouchedTask(task.id, task.commit, task.title) for task in row.tasks if touched(task.commit)
    ]
    if not own and not tasks:
        return None
    return Touching(row.id, row.commit if own else "", row.title, tasks)
