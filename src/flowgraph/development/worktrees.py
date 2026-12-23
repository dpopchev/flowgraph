"""The worktrees of one repository: what their records hold together.

A Task id is unique across the record, and a started work item is written in a worktree of its
own. So the next Task id is one above the highest in the record of every worktree: main and a
worktree hand out no id twice. And the row of a started work item, as its detail, is the one its
worktree holds, since its Tasks move there. It covers the worktrees of one repository, not two
clones. A started work item removed on main is loaded whole from its worktree too (S-0148).

A term is written on main alone, so the worktree of a started work item reads the terms of the
record of main: its own copy of them is the one its branch was made with.

Run in the worktree of a work item, fgraph status and fgraph watch list the record of main, which
record_of_main names (S-0141). read_record says which record a command reads.
"""

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import replace
from pathlib import Path

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import OpenGit, kept_in
from flowgraph.development.scope import scope_of, worktree_of_item
from flowgraph.feature import FeatureState
from flowgraph.parent import FeatureId
from flowgraph.record.lock import LockRecord
from flowgraph.store.inbox import read_inbox
from flowgraph.store.store import HELD_KINDS, OpenStore, Store
from flowgraph.term import Term
from flowgraph.work_item import (
    STARTED,
    Kind,
    WorkItemDetail,
    WorkItemId,
    WorkItemNotFoundError,
    WorkItemRow,
    WorkItemState,
    parse_work_item_id,
)


def held_elsewhere(record: Path, open_git: OpenGit, open_store: OpenStore) -> frozenset[str]:
    """The ids of the work items the records of the other worktrees of the repository hold.

    The record of another worktree is found as across_worktrees finds it. Outside a git work
    tree, and for a record git ignores, there is none: the set is empty.
    """
    work_tree = kept_in(record, open_git)
    if work_tree is None:
        return frozenset()
    top = work_tree.path.resolve()
    inside = record.resolve().relative_to(top)
    others = [path / inside for path in work_tree.find_worktrees() if path.resolve() != top]
    return frozenset(
        row.id
        for other in others
        for kind in HELD_KINDS
        for row in open_store(other).find_work_item_rows(kind)
    )


def record_of_main(record: Path, open_git: OpenGit) -> Path | None:
    """The directory of the record of main at the place the record has in its own work tree.

    None on main, on a branch no work item owns, on no branch, outside a git work tree, for a
    record git ignores, and when no work tree is on main.
    """
    work_tree = kept_in(record, open_git)
    if work_tree is None or scope_of(work_tree.current_branch()) is None:
        return None
    home = work_tree.find_worktree(MAIN)
    if home is None:
        return None
    return home / record.resolve().relative_to(work_tree.path.resolve())


@contextmanager
def lock_across(lock_record: LockRecord, located: Path, open_git: OpenGit) -> Iterator[None]:
    """Hold the lock of the record of main, then that of the located record, through the block.

    So two adds of a Task at one time in two worktrees read the ids one after the other (S-0166).
    Main, and a record with no record of main, take the lock of the located record alone.
    """
    home = record_of_main(located, open_git)
    with ExitStack() as held:
        if home is not None:
            held.enter_context(lock_record(home))
        held.enter_context(lock_record(located))
        yield


# The commands that list the record of main when run in the worktree of a work item (S-0141).
LISTS_MAIN = ("status", "watch")


def read_record(command: str | None, located: Path, open_git: OpenGit) -> Path:
    """The record a command reads: that of main for a LISTS_MAIN command in a work item's worktree.

    The rule is keyed on the work tree that keeps the record, as scope_in is, not on the directory
    fgraph runs in. Every other command, and a record with no record of main, reads the located one.
    """
    if command not in LISTS_MAIN:
        return located
    return record_of_main(located, open_git) or located


def _inside(record: Path, open_git: OpenGit) -> Path | None:
    """The path of the record inside its work tree; None where the record reads itself."""
    work_tree = kept_in(record, open_git)
    if work_tree is None or scope_of(work_tree.current_branch()) is not None:
        return None
    return record.resolve().relative_to(work_tree.path.resolve())


def written_in(record: Path, open_git: OpenGit, item_id: WorkItemId) -> Path | None:
    """The record of the worktree the Tasks of a started work item are written in.

    It is the directory at the place the record has in its own work tree, inside the worktree of
    the branch `wi/<id>-*` of the work item. None for a work item without such a worktree,
    outside a git work tree, for a record git ignores, and in a work tree on the branch of a
    work item, which reads its own record.
    """
    inside = _inside(record, open_git)
    worktree = None if inside is None else worktree_of_item(record, open_git, item_id)
    return None if inside is None or worktree is None else worktree / inside


def across_worktrees(store: Store, record: Path, open_git: OpenGit, open_store: OpenStore) -> Store:
    """The store whose Task ids are those of the record of every worktree of the repository.

    The record of another worktree is the directory at the same path inside it as the record has
    inside its own work tree, opened by open_store. Outside a git work tree, and for a record git
    ignores, the ids are those of the record alone. The worktrees are asked for only when the ids
    are.

    Its row of a started work item is the one the worktree of its branch `wi/<id>-*` holds, as
    its file is there, committed or not, and so is its detail. Both are those of the record
    itself for a work item without such a worktree, outside a git work tree, for a record git
    ignores, for a worktree that holds no file of it, and in a work tree on the branch of a work
    item, which reads its own record. Git is asked only when a row or the detail read is started.

    Its load_written loads a work item whole as that worktree holds it, under the same rule; it
    is not conditioned on the state, since its caller asks it only for a work item started or
    blocked. Its load_work_item itself stays the copy of the record, which the landing and the
    save of scope.py read. Its load_main_feature loads a Feature from the record of main, and
    from the record itself where there is none: on main, or with no work tree on main.
    """

    def find_task_ids() -> list[str]:
        work_tree = kept_in(record, open_git)
        if work_tree is None:
            return store.find_task_ids()
        top = work_tree.path.resolve()
        inside = record.resolve().relative_to(top)
        others = [path / inside for path in work_tree.find_worktrees() if path.resolve() != top]
        elsewhere = [task for other in others for task in open_store(other).find_task_ids()]
        return [*store.find_task_ids(), *elsewhere]

    def inside_work_tree() -> Path | None:
        return _inside(record, open_git)

    def where_written(row: WorkItemRow, kind: Kind, inside: Path) -> WorkItemRow:
        worktree = worktree_of_item(record, open_git, parse_work_item_id(kind, row.id))
        if worktree is None:
            return row
        held = open_store(worktree / inside).find_work_item_rows(kind)
        return next((other for other in held if other.id == row.id), row)

    def find_work_item_rows(kind: Kind) -> list[WorkItemRow]:
        rows = store.find_work_item_rows(kind)
        if not any(row.state == STARTED for row in rows):
            return rows
        inside = inside_work_tree()
        if inside is None:
            return rows
        return [where_written(row, kind, inside) if row.state == STARTED else row for row in rows]

    def find_work_item_detail(item_id: WorkItemId) -> WorkItemDetail:
        detail = store.find_work_item_detail(item_id)
        inside = inside_work_tree() if detail.state == STARTED else None
        worktree = None if inside is None else worktree_of_item(record, open_git, item_id)
        if inside is None or worktree is None:
            return detail
        try:
            return open_store(worktree / inside).find_work_item_detail(item_id)
        except WorkItemNotFoundError:
            return detail

    def load_written(item_id: WorkItemId) -> WorkItemState:
        held = written_in(record, open_git, item_id)
        if held is None:
            return store.load_work_item(item_id)
        try:
            return open_store(held).load_work_item(item_id)
        except WorkItemNotFoundError:
            return store.load_work_item(item_id)

    def main_store() -> Store | None:
        """The store of the record of main, for a work tree on the branch of a work item."""
        home = record_of_main(record, open_git)
        return None if home is None else open_store(home)

    def load_main_feature(feature_id: FeatureId) -> FeatureState:
        main = main_store()
        return (store if main is None else main).features.load_feature(feature_id)

    def load_term(name: str) -> Term:
        main = main_store()
        return (store if main is None else main).terms.load_term(name)

    def find_term_names() -> list[str]:
        main = main_store()
        return (store if main is None else main).terms.find_term_names()

    def find_inbox() -> list[str]:
        """The notes of local/inbox in the checkout of main, for a work tree of a work item."""
        home = record_of_main(record, open_git)
        return store.find_inbox() if home is None else read_inbox(home)

    terms = replace(store.terms, load_term=load_term, find_term_names=find_term_names)
    return replace(
        store,
        terms=terms,
        find_task_ids=find_task_ids,
        find_work_item_rows=find_work_item_rows,
        find_work_item_detail=find_work_item_detail,
        load_written=load_written,
        load_main_feature=load_main_feature,
        find_inbox=find_inbox,
    )
