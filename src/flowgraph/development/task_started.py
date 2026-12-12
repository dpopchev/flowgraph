"""The warning of a start of a Task whose check already passes (S-0270), run once before any work.

complete refuses such a Task unless it is a guard, so the start says so on stderr. The probe is the
red run of the check in the worktree of the work item, else in the folder of the command.
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.development.gate import RunGate
from flowgraph.development.scope import worktree_of_item
from flowgraph.development.task_red import red_first_command
from flowgraph.item.moves import load_holder
from flowgraph.record import Config
from flowgraph.store.store import Store
from flowgraph.task import StartedTask, parse_task_id
from flowgraph.work_item import BlockedWorkItem

# The warning of a start whose check exits 0 before any work.
WARNING = (
    "fgraph: warning: {task} starts with its check already passing: {check} exits 0 before any "
    "work, so fgraph complete refuses it when its commit changes no file under "
    "development.test_paths; if the check is meant to pass on its first run, "
    "remove {task} and add it again with fgraph add task --guard\n"
)
STARTED = "started T-"


def passing_warning(
    started: str,
    store: Store,
    record: Path,
    open_git: OpenGit,
    cwd: Path,
    config: Config,
    run_red: RunGate,
) -> str:
    """The warning of the start said, when its Task's check exits 0 before any work; else "".

    The start said names its Task first; a Task of a blocked work item, a guard, a Task with no
    check and a check that fails are no warning. The check runs once, silently, through run_red.
    """
    if not config.development.enabled or not started.startswith(STARTED):
        return ""
    task_text = started.split()[1]
    task_id = parse_task_id(task_text)
    holder = load_holder(store)(task_id)
    if isinstance(holder, BlockedWorkItem):
        return ""
    task = next((t for t in holder.tasks if t.id == task_id and isinstance(t, StartedTask)), None)
    if task is None:
        return ""
    command = red_first_command(task.check)
    if command is None:
        return ""
    if run_red(command, worktree_of_item(record, open_git, holder.id) or cwd) != 0:
        return ""
    return WARNING.format(task=task_text, check=command)
