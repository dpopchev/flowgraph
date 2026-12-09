"""fgraph commit, the commit of the work of a started Task: the files changed that its brief names.

The files changed and not committed in the work tree of the record, each named by the brief of
the Task -- its title, its expected output and its description -- by files_not_named, the rule
fgraph complete holds that commit to (S-0142) and fgraph brief --not-named lists by (S-0153). It
writes no file of the record and does not complete the Task (S-0161). In a worktree of a work
item it also names the files changed and not committed in the checkout of main, by one warning
on the error output (B-0049); on main the checkout is the tree of the commit and nothing is said.
A changed file that the title or expected output of another open Task of the work item names, and
its own do not, is left uncommitted and named on the error output with its owner (B-0125); when
none is left the commit is refused as nothing (B-0098).
"""

from collections.abc import Iterable
from pathlib import Path

from flowgraph.criterion import said
from flowgraph.development.branch import MAIN
from flowgraph.development.checkout_dirty import dirty_checkout
from flowgraph.development.commit import OpenGit, Said
from flowgraph.development.named_files import files_not_named, outside_record
from flowgraph.item.moves import load_holder
from flowgraph.store.store import Store
from flowgraph.task import (
    CompletedTask,
    RemovedTask,
    StartedTask,
    TaskState,
    parse_task_id,
    task_id_text,
)
from flowgraph.work_item import BlockedWorkItem, work_item_id_text

# The refusal of a commit of a Task that is not started.
NOT_STARTED = "{task} is not started: fgraph commit commits the work of the Task started"
# The refusal of a commit of a record outside a git work tree.
NO_WORK_TREE = "{task} has no files to commit: the record is not inside a git work tree"
# The refusal of a commit when no file is changed in the work tree.
NOTHING = "{task} has nothing to commit: no file is changed in {top}"
# The refusal of a commit of a file the brief does not name; the files joined by a comma.
NOT_NAMED = (
    "{task} cannot commit: its brief does not name {files} -- nothing is committed; "
    "take each back or have the brief name it"
)
# The ids a commit of the work of a Task ends with, which the red proof finds it by (B-0047).
CITED = "({item}, {task})"
# The warning of a message whose trailing ids of the Task are stripped, so that CITED puts them once
# (B-0117); both spellings give the same line.
CITED_ONCE = "fgraph: warning: {task}: the ids at the end of the message are put once\n"
# The warning of a commit made off main while the checkout of main holds files not committed.
DIRTY = (
    "fgraph: warning: the checkout of main holds changes not committed: {files} "
    "-- the commit of {task} leaves them where they are\n"
)
# The warning of a file the Task names that its commit leaves out for another open Task (B-0125).
HELD = "fgraph: warning: {file} is named by {task} but left uncommitted: {owner} owns it\n"


def strip_citation(text: str, item: str, task: str) -> tuple[str, bool]:
    """The message without its trailing ids of the work item and the Task, in either spelling."""
    for ids in (f" ({item} {task})", f" ({item}, {task})"):
        if text.endswith(ids):
            return text[: -len(ids)], True
    return text, False


class CommitTaskError(ValueError):
    """A commit refused: a Task not started, no work tree, nothing changed or a file not named."""


def owned_elsewhere(
    task: TaskState, tasks: Iterable[TaskState], files: list[str]
) -> dict[str, str]:
    """Each file that another open Task names by title or output and this Task does not, with it.

    The value is the id of the first such Task (B-0098, B-0125).
    """
    others = [
        (task_id_text(other.id), (other.title, other.expected_output))
        for other in tasks
        if other.id != task.id and not isinstance(other, CompletedTask | RemovedTask)
    ]
    mine = (task.title, task.expected_output)
    owners = {
        file: next((name for name, texts in others if not files_not_named([file], texts)), "")
        for file in files
        if files_not_named([file], mine)
    }
    return {file: owner for file, owner in owners.items() if owner}


def commit_task(item: str, message: str, store: Store, record: Path, open_git: OpenGit) -> Said:
    """Commit the files changed that the brief of the started Task names; say the sha."""
    task_id = parse_task_id(item)
    text = said("message", message)
    holder = load_holder(store)(task_id)
    task = None
    if not isinstance(holder, BlockedWorkItem):
        task = next(
            (t for t in holder.tasks if t.id == task_id and isinstance(t, StartedTask)), None
        )
    name = task_id_text(task_id)
    if task is None:
        raise CommitTaskError(NOT_STARTED.format(task=name))
    work_tree = open_git(record)
    if work_tree is None:
        raise CommitTaskError(NO_WORK_TREE.format(task=name))
    files = outside_record(work_tree.uncommitted_files(), record, work_tree.path)
    if not files:
        raise CommitTaskError(NOTHING.format(task=name, top=work_tree.path))
    unnamed = files_not_named(files, (task.title, task.expected_output, task.description))
    if unnamed:
        raise CommitTaskError(NOT_NAMED.format(task=name, files=", ".join(unnamed)))
    held = owned_elsewhere(task, holder.tasks, files)
    files = [file for file in files if file not in held]
    if not files:
        raise CommitTaskError(NOTHING.format(task=name, top=work_tree.path))
    dirty = dirty_checkout(record, open_git) if work_tree.current_branch() != MAIN else []
    item = work_item_id_text(holder.id)
    body, stripped = strip_citation(text, item, name)
    subject = f"{body} {CITED.format(item=item, task=name)}"
    sha = work_tree.commit_files([Path(file) for file in files], subject)
    left = "".join(HELD.format(file=file, task=name, owner=owner) for file, owner in held.items())
    once = CITED_ONCE.format(task=name) if stripped else ""
    warning = once + left + (DIRTY.format(files=", ".join(dirty), task=name) if dirty else "")
    return Said(f"committed {name} of {work_item_id_text(holder.id)} at {sha}\n", warning)
