"""The lint of a completion (B-0127): `development.lint` run on the files a Task's commit changed.

After the check of a Task passes, the complete runs the command of the key, with the files the
commit changed outside the record, and that still exist, put in place of {files} where the value
holds it and appended where it does not, in the top of the work tree (S-0373).
A non-zero status refuses the completion with the last lines of what the command said; a key
left out, the development off and a commit with no such file run nothing.
"""

import json
import shlex
import subprocess
from collections.abc import Callable
from pathlib import Path

from flowgraph.criterion import CommitError, make_commit
from flowgraph.development.commit import OpenGit
from flowgraph.development.named_files import outside_record
from flowgraph.development.task_check import TaskCheckError
from flowgraph.item.moves import load_holder
from flowgraph.record import DEVELOPMENT_LINT, Config
from flowgraph.store.store import Store
from flowgraph.task import StartedTask, TaskIdError, TaskNotFoundError, parse_task_id, task_id_text
from flowgraph.work_item import BlockedWorkItem

# Run a command line through the shell in a directory; the status and the output it ends with.
RunLint = Callable[[str, Path], tuple[int, str]]

# Where the value of the key holds it, the files go in its place; else they are appended.
PLACEHOLDER = "{files}"

# How many of the last lines of the output of the lint a refusal says.
LAST_LINES = 10

# The refusal of a completion whose files fail the lint; the last lines of its output follow.
REFUSED = "{task} cannot complete: {key} = {command} exited with status {status}"


def run_lint(command: str, directory: Path) -> tuple[int, str]:
    """Adapter: run the command line through the shell in the directory; its status and output.

    The error output is joined to the output and no input is given, so a command that waits for
    one cannot hang.
    """
    done = subprocess.run(
        command,
        shell=True,
        cwd=directory,
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return done.returncode, done.stdout


def check_task_lint(
    item: str,
    sha: str | None,
    store: Store,
    record: Path,
    open_git: OpenGit,
    config: Config,
    cwd: Path,
    lint: RunLint = run_lint,
) -> None:
    """Run development.lint on the files of the started Task's commit; refuse a failing status.

    Nothing runs unless the development is on, the key is set, a sha that is a commit is given,
    the id is a started Task of a work item that is not blocked, and the commit changed a file
    outside the record that still exists in the top of the work tree, else cwd. Raises
    TaskCheckError naming the Task, the key, the command as the file writes it and its status,
    then the last LAST_LINES lines of what the command said.
    """
    command = config.development.lint
    if not config.development.enabled or command is None or sha is None:
        return
    try:
        task_id = parse_task_id(item)
        make_commit(sha)
        holder = load_holder(store)(task_id)
    except TaskIdError, CommitError, TaskNotFoundError:
        return
    if isinstance(holder, BlockedWorkItem) or not any(
        task.id == task_id and isinstance(task, StartedTask) for task in holder.tasks
    ):
        return
    work_tree = open_git(record)
    changed = None if work_tree is None else work_tree.changed_files(sha)
    if work_tree is None or changed is None:
        return
    top = work_tree.path if work_tree.path.is_dir() else cwd
    files = [
        file for file in outside_record(changed, record, work_tree.path) if (top / file).exists()
    ]
    if not files:
        return
    given = shlex.join(files)
    run = command.replace(PLACEHOLDER, given) if PLACEHOLDER in command else f"{command} {given}"
    status, output = lint(run, top)
    if status != 0:
        said = REFUSED.format(
            task=task_id_text(task_id),
            key=DEVELOPMENT_LINT,
            command=json.dumps(command),
            status=status,
        )
        tail = output.splitlines()[-LAST_LINES:]
        raise TaskCheckError("\n".join([said, *tail]))
