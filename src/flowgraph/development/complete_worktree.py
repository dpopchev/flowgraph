"""The refusal of the complete on main of a started work item whose worktree completes its Tasks.

Raised only where the copy of main still holds a Task to complete, the place of the line "has
Tasks to complete first": an item whose branch was merged by hand holds them completed on main
and completes as it did (B-0247). The Tasks are read from the worktree, the copy of main being
stale while the worktree holds them.
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.development.worktrees import written_in
from flowgraph.item.commands import ItemIdError, parse_item_id
from flowgraph.risk import RISK
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import CompletedTask, RemovedTask, completed_tasks
from flowgraph.work_item import StartedWorkItem, WorkItemId, work_item_id_text


class LandFirstError(ValueError):
    """A work item whose Tasks are completed in its worktree; fgraph land completes it."""


def check_complete_in_worktree(item: str, store: Store, record: Path, open_git: OpenGit) -> None:
    """Raise LandFirstError when the worktree completes every Task the copy of main holds open.

    An item that is no Risk, started on main with a Task neither completed nor removed, and with
    a worktree. A Task not completed in the worktree raises the line of today for it, naming
    those Tasks; every other case passes.
    """
    try:
        parsed = parse_item_id(item, HELD_KINDS)
    except ItemIdError:
        return
    if not isinstance(parsed, WorkItemId) or parsed.kind == RISK or store.load_written is None:
        return
    held = store.load_work_item(parsed)
    if not isinstance(held, StartedWorkItem) or all(
        isinstance(task, CompletedTask | RemovedTask) for task in held.tasks
    ):
        return
    if written_in(record, open_git, parsed) is None:
        return
    written = store.load_written(parsed)
    if not isinstance(written, StartedWorkItem):
        return
    text = work_item_id_text(parsed)
    completed_tasks(written.tasks, text)
    raise LandFirstError(
        f"{text} has its Tasks completed in its worktree: fgraph land {text} completes it"
    )
