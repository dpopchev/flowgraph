"""The files a term carries and the terms a file carries, inferred from the work items (S-0233).

Nothing is written: a completed work item about a term carries the files its commit and those of
its Tasks changed, so the term carries them and the file carries the term. It is coarse: every
file of an item about two terms is carried by both.
"""

from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

from flowgraph.about.links import CarriedFile, CarriedTerm, Touching
from flowgraph.development.commit import OpenGit
from flowgraph.status import COMPLETED
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

# The paths a commit changed, None for a commit git knows nothing of.
ChangedFiles = Callable[[str], list[str] | None]


def file_terms(touched_by: Iterable[Touching], about: Mapping[str, list[str]]) -> list[CarriedTerm]:
    """The terms the items that touched a file are about, each with those items.

    `about` gives the terms of each item by its id. A term is listed once, in name order, with
    the ids in the order of `touched_by`; no git is read, the items are those already found.
    """
    items: dict[str, list[str]] = {}
    for touching in touched_by:
        for name in about.get(touching.id, []):
            items.setdefault(name, []).append(touching.id)
    return [CarriedTerm(name, ids) for name, ids in sorted(items.items())]


def term_files_here(
    name: str, store: Store, directory: Path, open_git: OpenGit, record: Path
) -> list[CarriedFile]:
    """The files of `term_files` for the record of the store, read from the git of the directory.

    Empty outside a git work tree. The folder of the record is left out when it is inside the work
    tree; a record outside it has no file to leave out. Git is read once for the commits of every
    item about the term, never once per commit.
    """
    work_tree = open_git(directory)
    if work_tree is None:
        return []
    top = work_tree.path.resolve()
    folder = record.resolve()
    under = f"{folder.relative_to(top).as_posix()}/" if folder.is_relative_to(top) else None
    rows = list(held_rows_by_id(store).values())
    commits = [
        commit
        for row in rows
        if row.state == COMPLETED and name in row.about
        for commit in (row.commit, *(task.commit for task in row.tasks))
        if commit
    ]
    answered = work_tree.changed_files_of(commits)
    return term_files(name, rows, answered.get, under)


def term_files(
    name: str, rows: Iterable[WorkItemRow], changed: ChangedFiles, record: str | None
) -> list[CarriedFile]:
    """The files the completed work items about the term changed, each with those items.

    A file is listed once, in path order, with the ids of the items in the order of the rows. Git
    is asked once for each commit of an item about the term. `record` is the folder of the record
    from the top of the work tree with its trailing slash, or None; a file under it is left out.
    """
    items: dict[str, list[str]] = {}
    for row in rows:
        if row.state != COMPLETED or name not in row.about:
            continue
        commits = [row.commit, *(task.commit for task in row.tasks)]
        paths = {
            path
            for commit in commits
            if commit
            for path in changed(commit) or []
            if record is None or not path.startswith(record)
        }
        for path in paths:
            items.setdefault(path, []).append(row.id)
    return [CarriedFile(path, ids) for path, ids in sorted(items.items())]
