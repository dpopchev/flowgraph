"""The files a term carries, inferred from the completed work items (S-0233).

Nothing is written: a completed work item about a term carries the files its commit and those of
its Tasks changed, so the term carries them. It is coarse: every file of an item about two terms
is carried by both.
"""

from collections.abc import Callable, Iterable
from pathlib import Path

from flowgraph.about.links import CarriedFile
from flowgraph.development.commit import OpenGit
from flowgraph.status import COMPLETED, rows_by_id
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

# The paths a commit changed, None for a commit git knows nothing of.
ChangedFiles = Callable[[str], list[str] | None]


def term_files_here(
    name: str, store: Store, directory: Path, open_git: OpenGit
) -> list[CarriedFile]:
    """The files of `term_files` for the record of the store, read from the git of the directory.

    Empty outside a git work tree.
    """
    work_tree = open_git(directory)
    if work_tree is None:
        return []
    return term_files(name, rows_by_id(store).values(), work_tree.changed_files)


def term_files(name: str, rows: Iterable[WorkItemRow], changed: ChangedFiles) -> list[CarriedFile]:
    """The files the completed work items about the term changed, each with those items.

    A file is listed once, in path order, with the ids of the items in the order of the rows. Git
    is asked once for each commit of an item about the term.
    """
    items: dict[str, list[str]] = {}
    for row in rows:
        if row.state != COMPLETED or name not in row.about:
            continue
        commits = [row.commit, *(task.commit for task in row.tasks)]
        paths = {path for commit in commits if commit for path in changed(commit) or []}
        for path in paths:
            items.setdefault(path, []).append(row.id)
    return [CarriedFile(path, ids) for path, ids in sorted(items.items())]
