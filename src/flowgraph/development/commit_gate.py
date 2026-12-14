"""The gate of the last commit: the commit of the last open Task of a work item runs the gate.

The gate of development.gate runs in the worktree of the work item, after the check of the Task,
and a commit is refused while it exits with another status than 0 (S-0303).
"""

import json
from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.development.gate import RunGate
from flowgraph.development.scope import worktree_of_item
from flowgraph.development.task_check import TaskCheckError
from flowgraph.item.moves import load_holder
from flowgraph.record import DEVELOPMENT_GATE, Config, Gated
from flowgraph.store.store import Store
from flowgraph.task import (
    CompletedTask,
    RemovedTask,
    StartedTask,
    TaskIdError,
    TaskNotFoundError,
    parse_task_id,
    task_id_text,
)
from flowgraph.work_item import BlockedWorkItem, work_item_id_text


def check_commit_gate(
    item: str,
    store: Store,
    record: Path,
    open_git: OpenGit,
    config: Config,
    cwd: Path,
    run_gate: RunGate,
) -> None:
    """Run the gate in the worktree of the work item when this is its last open Task.

    Nothing is run with the development off, with no gate set, for an id that is no Task's, for a
    Task no work item holds or that is not started, for a blocked work item, and while another
    Task of the work item is neither completed nor removed. The worktree is the one the branch of
    the work item is checked out in, else cwd. Raises TaskCheckError naming the Task, the work
    item, the key, the command and its status when the gate exits with another status than 0.
    """
    gate = config.development.gate
    if not config.development.enabled or not isinstance(gate, Gated):
        return
    try:
        task_id = parse_task_id(item)
        holder = load_holder(store)(task_id)
    except TaskIdError, TaskNotFoundError:
        return
    if isinstance(holder, BlockedWorkItem):
        return
    started = [task for task in holder.tasks if task.id == task_id]
    others = [task for task in holder.tasks if task.id != task_id]
    if not any(isinstance(task, StartedTask) for task in started):
        return
    if not all(isinstance(task, CompletedTask | RemovedTask) for task in others):
        return
    where = worktree_of_item(record, open_git, holder.id) or cwd
    status = run_gate(gate.command, where)
    if status != 0:
        said = f"{task_id_text(task_id)} cannot commit"
        last = f"it is the last open Task of {work_item_id_text(holder.id)}"
        written = f"{DEVELOPMENT_GATE} = {json.dumps(gate.command)}"
        raise TaskCheckError(
            f"{said}: {last} and its gate {written} exited with status {status}"
            " -- nothing is committed"
        )
