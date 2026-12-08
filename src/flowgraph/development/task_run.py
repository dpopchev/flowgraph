"""The check of a Task, run in the worktree of its work item before the Task completes."""

from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.development.gate import RunGate
from flowgraph.development.scope import worktree_of_item
from flowgraph.development.task_check import check_task_passes
from flowgraph.item.moves import load_holder
from flowgraph.store.store import Store
from flowgraph.task import (
    StartedTask,
    TaskIdError,
    TaskNotFoundError,
    check_command,
    parse_task_id,
    task_id_text,
)
from flowgraph.work_item import BlockedWorkItem


def check_task_run(
    item: str,
    store: Store,
    record: Path,
    open_git: OpenGit,
    cwd: Path,
    run_check: RunGate,
    verb: str = "complete",
) -> None:
    """Run the check of the started Task of that id, in the worktree of its work item.

    The worktree is the one the branch of the work item is checked out in, else cwd. An id that
    is no Task's, a Task no item holds, a Task not started and a Task of a blocked work item run
    nothing: the complete refuses them.
    The verb, complete or commit, is the one the refusal names. Raises TaskCheckError when the
    check exits with another status than 0.
    """
    try:
        task_id = parse_task_id(item)
        holder = load_holder(store)(task_id)
    except TaskIdError, TaskNotFoundError:
        return
    if isinstance(holder, BlockedWorkItem):
        return
    for task in holder.tasks:
        if task.id == task_id and isinstance(task, StartedTask):
            where = worktree_of_item(record, open_git, holder.id) or cwd
            said = task_id_text(task_id)
            check_task_passes(said, check_command(task.check), where, run_check, verb)
