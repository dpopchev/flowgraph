"""Whether the brief of the started Task names a path: the view fgraph scope answers with.

The tree of the path decides the work item, wherever fgraph runs: the work item owning the
branch `wi/<id>-*` of that tree, and its started Task. A path git ignores is in. It reads,
never writes (S-0189). A file of the record is answered as any other.
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, WorkTree
from flowgraph.development.named_files import files_not_named
from flowgraph.development.scope import scope_of
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import TaskRow
from flowgraph.work_item import STARTED, work_item_id_text

NO_WORK_TREE = "{path} cannot be answered: the record is not inside a git work tree"
OUT = "fgraph: {path} is out of the brief: {why}\n"
IN_NO_TREE = "it is in no work tree of the repository"
IN_NO_OWNED_TREE = "it is in the worktree of no started work item"
NO_STARTED_TASK = "{item} has no started Task"
NOT_NAMED_BY = "{task} of {item} does not name it"
NO_TASK_NAMES = "no started Task names it"


class PathScopeError(ValueError):
    """A record outside a git work tree: the path cannot be placed in a work tree."""


def _out(path: str, why: str) -> Said:
    """The answer of a path out of the brief: one line on the error output, the status 1."""
    return Said("", OUT.format(path=path, why=why), 1)


def _tree_of(path: Path, work_tree: WorkTree, open_git: OpenGit) -> WorkTree | None:
    """The work tree, of the repository of the record, the path is under; the deepest, or None.

    The work tree of the record counts too: a bare git dir lists no checkout of its own.
    """
    trees = [work_tree.path, *work_tree.find_worktrees()]
    held = [tree for tree in trees if path.is_relative_to(tree.resolve())]
    deepest = max(held, key=lambda tree: len(tree.resolve().parts), default=None)
    return None if deepest is None else open_git(deepest)


def _started(tasks: list[TaskRow]) -> list[TaskRow]:
    """The Tasks that are started."""
    return [task for task in tasks if task.state == STARTED]


def _named(relative: str, tasks: list[TaskRow]) -> bool:
    """Whether the title, the expected output or the description of a Task names the path."""
    texts = [text for t in tasks for text in (t.title, t.expected_output, t.description)]
    return not files_not_named([relative], texts)


def path_scope(
    path: str, cwd: Path, store: Store, record: Path, open_git: OpenGit, branches: bool
) -> Said:
    """Said with status 0 for a path in the brief, status 1 and one line for a path out of it.

    The path is read from cwd when relative and need not exist. In when git ignores it in its
    tree; else the tree decides: on a branch `wi/<id>-*` the work item is that of the branch and
    the Task its started Task; in a tree no work item owns the path is out when a started work
    item has a branch (branches), else the started Tasks of every work item are asked. Raises
    PathScopeError for a record outside a git work tree.
    """
    home = open_git(record)
    if home is None:
        raise PathScopeError(NO_WORK_TREE.format(path=path))
    resolved = (cwd / path).resolve()
    tree = _tree_of(resolved, home, open_git)
    if tree is None:
        return _out(path, IN_NO_TREE)
    if tree.ignores(resolved):
        return Said("")
    relative = resolved.relative_to(tree.path.resolve()).as_posix()
    owner = scope_of(tree.current_branch())
    rows = [row for kind in HELD_KINDS for row in store.find_work_item_rows(kind)]
    if owner is None:
        if branches:
            return _out(path, IN_NO_OWNED_TREE)
        tasks = [task for row in rows for task in _started(row.tasks)]
        return Said("") if _named(relative, tasks) else _out(path, NO_TASK_NAMES)
    item = work_item_id_text(owner.owner)
    started = [task for row in rows if row.id == item for task in _started(row.tasks)]
    if not started:
        return _out(path, NO_STARTED_TASK.format(item=item))
    if _named(relative, started):
        return Said("")
    return _out(path, NOT_NAMED_BY.format(task=started[0].id, item=item))
