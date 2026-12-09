"""The red proof of a Task at its complete (B-0047): its check must fail before its work.

The rule of the developer of 2026-11-27: before is the parent of the first commit, in the
first-parent history of the commit the complete is given, whose subject cites the Task as
fgraph commit writes it; when no commit cites the Task, the commit given is that first commit
(B-0134). A record commit, whose subject ends in the record, and a merge of main
cite none, so neither moves it. The check runs on that parent with the files under
`development.test_paths` taken from the commit given (B-0122), so a Task whose one commit edits a
test and its source is red there. A RedFirst check that exits 0 there is refused; a Guard and a
NoCheck ask no proof, and neither does a complete with no commit or the development off.
"""

from collections.abc import Iterable
from pathlib import Path
from typing import assert_never

from flowgraph.criterion import CommitError, make_commit
from flowgraph.development.commit import OpenGit
from flowgraph.development.commit_task import CITED
from flowgraph.development.gate import RunGate
from flowgraph.development.scope import worktree_of_item
from flowgraph.development.task_check import TaskCheckError
from flowgraph.item.moves import load_holder
from flowgraph.record import Config
from flowgraph.store.store import Store
from flowgraph.task import (
    Guard,
    NoCheck,
    RedFirst,
    StartedTask,
    TaskCheck,
    TaskIdError,
    TaskNotFoundError,
    parse_task_id,
    task_id_text,
)
from flowgraph.work_item import BlockedWorkItem, WorkItemId, work_item_id_text

# The refusal of a Task whose check held at the parent of its first work commit.
ALREADY = (
    '{task} cannot complete: its check "{check}" exits 0 before its first work commit {sha} -- '
    "nothing is written; if it is a guard, remove {task} and add it again with fgraph add task "
    "--guard"
)


def first_work_commit(history: Iterable[tuple[str, str]], cited: str) -> str | None:
    """The sha of the first commit whose subject ends with the cited ids; None when none does."""
    return next((sha for sha, subject in history if subject.endswith(cited)), None)


def red_first_command(check: TaskCheck) -> str | None:
    """The command of a check that must fail first; None for a guard and for no check."""
    match check:
        case RedFirst(command):
            return command
        case Guard() | NoCheck():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def _started(item: str, store: Store) -> tuple[WorkItemId, StartedTask] | None:
    """The id of the holder and the started Task of that id; None as check_task_run runs none."""
    try:
        task_id = parse_task_id(item)
        holder = load_holder(store)(task_id)
    except TaskIdError, TaskNotFoundError:
        return None
    if isinstance(holder, BlockedWorkItem):
        return None
    for task in holder.tasks:
        if task.id == task_id and isinstance(task, StartedTask):
            return holder.id, task
    return None


def check_task_red(
    item: str,
    sha: str | None,
    store: Store,
    record: Path,
    open_git: OpenGit,
    config: Config,
    cwd: Path,
    run_red: RunGate,
) -> None:
    """Run the RedFirst check of the started Task at the parent of its first work commit.

    The history is read first-parent from the commit given, in the worktree of the work item,
    else cwd; where no commit cites the Task the commit given is the first work commit. The
    parent is checked out apart, its files under `development.test_paths` taken from the
    commit given, and removed after. The run is silent, through run_red:
    neither a line of fgraph nor the output of the check is shown. Raises
    TaskCheckError naming the Task, its check, that commit and the way out when the check exits
    0 there; a check that fails there for any reason counts as red. A text that is no sha is
    left to the complete, which refuses it in its own words. Raises GitError when git refuses
    a step.
    """
    if sha is None or not config.development.enabled:
        return
    try:
        make_commit(sha)
    except CommitError:
        return
    found = _started(item, store)
    if found is None:
        return
    holder_id, task = found
    command = red_first_command(task.check)
    if command is None:
        return
    work_tree = open_git(worktree_of_item(record, open_git, holder_id) or cwd)
    if work_tree is None:
        return
    name = task_id_text(task.id)
    cited = CITED.format(item=work_item_id_text(holder_id), task=name)
    first = first_work_commit(work_tree.first_parent_subjects(sha), cited) or sha
    paths = config.development.test_paths
    with work_tree.checked_out_with_tests(f"{first}^", sha, paths) as before:
        status = run_red(command, before)
    if status == 0:
        raise TaskCheckError(ALREADY.format(task=name, check=command, sha=first))
