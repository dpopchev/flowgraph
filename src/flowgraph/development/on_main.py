"""The checks that a move is made on main: a start, a completion, a removal or a release."""

from pathlib import Path
from typing import assert_never

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import OpenGit
from flowgraph.development.scope import NotOnMainError
from flowgraph.item.commands import ItemIdError, parse_item_id
from flowgraph.parent import FeatureIdError, feature_id_text, parse_feature_id
from flowgraph.store.store import HELD_KINDS
from flowgraph.task import TaskId
from flowgraph.work_item import WorkItemId, work_item_id_text


def _started_on_main(item: str) -> str | None:
    """The id, as it is written, the text names when it starts on main alone; None otherwise.

    A work item and a Feature do; a Task does not, and neither does a text that is no id.
    """
    try:
        return feature_id_text(parse_feature_id(item))
    except FeatureIdError:
        pass
    try:
        item_id = parse_item_id(item, HELD_KINDS)
    except ItemIdError:
        return None
    match item_id:
        case TaskId():
            return None
        case WorkItemId():
            return work_item_id_text(item_id)
        case _ as unreachable:
            assert_never(unreachable)


def check_start_on_main(item: str, record: Path, open_git: OpenGit) -> None:
    """Check that the start of the item of that id is made where it may be.

    A work item starts on main alone, and so does a Feature, which starts its first work item:
    raises NotOnMainError naming the branch the work tree of the record is on and, when the
    repository has one, the work tree that is on main. A Task starts anywhere, a record outside
    a git work tree is not checked, and a text that is no id is left to the start, which refuses
    it. A record git ignores is checked as any other: its start makes a branch too.
    """
    _check_on_main(item, "starts", record, open_git)


def check_complete_on_main(item: str, record: Path, open_git: OpenGit) -> None:
    """Check that the completion of the item of that id is made where it may be.

    A work item completes on main alone, as it starts there: its landing completes it, and so
    the next work item of its Feature, which its completion starts, is started on main too. A
    Feature does, and a Task completes anywhere. Raises NotOnMainError as check_start_on_main
    does.
    """
    _check_on_main(item, "completes", record, open_git)


def _check_on_main(item: str, move: str, record: Path, open_git: OpenGit) -> None:
    """Check that the move of the item of that id is made on main when the item makes it there.

    Raises NotOnMainError naming the move, the branch the work tree is on and the work tree on
    main, when the repository has one.
    """
    named = _started_on_main(item)
    if named is not None:
        check_on_main(named, move, record, open_git)


def check_on_main(named: str, move: str, record: Path, open_git: OpenGit) -> None:
    """Check that what is named makes its move on main, as a start or a release does.

    Raises NotOnMainError naming it, the move, the branch the work tree of the record is on and
    the work tree on main, when the repository has one. A record outside a git work tree is not
    checked.
    """
    work_tree = open_git(record)
    on = MAIN if work_tree is None else work_tree.current_branch()
    if work_tree is None or on == MAIN:
        return
    home = work_tree.find_worktree(MAIN)
    where = MAIN if home is None else f"{MAIN}, in {home}"
    here = f"{work_tree.path} is on {on or 'no branch'}"
    raise NotOnMainError(f"{named} {move} on {where}: {here}")
