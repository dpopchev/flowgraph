"""The files changed in a worktree, before the commit of a Task, that its brief does not name.

Read by the rule fgraph complete holds the commit of the Task to, files_not_named of
flowgraph.development.named_files (S-0142), over the same three texts: the title, the expected
output and the description of the started Task of the work item. A file listed is one the
complete refuses once it is committed. It reads, never writes (S-0153). For a brief with a
worktree, the files changed in the checkout of main are read too, named or not (B-0051).
"""

import json
from collections.abc import Sequence
from pathlib import Path

from flowgraph.brief.model import Brief
from flowgraph.development.checkout_dirty import dirty_checkout
from flowgraph.development.commit import OpenGit
from flowgraph.development.named_files import files_not_named
from flowgraph.output_format import OutputFormat
from flowgraph.work_item import STARTED

NO_STARTED_TASK = "{id} has no started Task: --not-named reads the brief of the Task started"
NO_WORK_TREE = "{id} has no files changed to read: the record is not inside a git work tree"


class NotNamedError(ValueError):
    """A work item with no started Task and no worktree, or a record outside a git work tree."""


def not_named_of(brief: Brief, record: Path, open_git: OpenGit) -> list[str]:
    """The files changed that the brief of the started Task, or of every Task, does not name.

    With a started Task: the files changed and not committed, over the three texts of that Task.
    With none, and a worktree held: the files changed on the branch since it left main, committed
    or not, over the texts of every Task of the work item (B-0059). Read from the worktree of the
    brief, else from the work tree of the record; the files under the directory of the record are
    never listed. Raises NotNamedError when the work item has no started Task and no worktree,
    before git is asked, and when the record is not inside a git work tree.
    """
    task = next((task for task in brief.detail.tasks if task.state == STARTED), None)
    if task is None and brief.worktree is None:
        raise NotNamedError(NO_STARTED_TASK.format(id=brief.detail.id))
    home = open_git(record)
    if home is None:
        raise NotNamedError(NO_WORK_TREE.format(id=brief.detail.id))
    inside = f"{record.resolve().relative_to(home.path.resolve()).as_posix()}/"
    work_tree = (open_git(brief.worktree) if brief.worktree else None) or home
    files = work_tree.uncommitted_files()
    tasks = [task] if task else brief.detail.tasks
    if task is None:
        files = sorted({*files, *work_tree.branch_files()})
    texts = [
        text for each in tasks for text in (each.title, each.expected_output, each.description)
    ]
    return files_not_named([file for file in files if not file.startswith(inside)], texts)


def not_named_document(files: Sequence[str], format_: str) -> str:
    """The files each on its line, empty for none, or as a JSON list when the format is json."""
    if format_ == OutputFormat.JSON:
        return json.dumps(list(files)) + "\n"
    return "".join(f"{file}\n" for file in files)


def dirty_checkout_of(brief: Brief, record: Path, open_git: OpenGit) -> list[str]:
    """The files changed and not committed in the checkout of main, for a brief with a worktree.

    Named or not, since in the checkout they are in the wrong tree (B-0051). [] for a brief with
    no worktree, with git not asked.
    """
    if brief.worktree is None:
        return []
    return dirty_checkout(record, open_git)


def dirty_checkout_document(files: Sequence[str]) -> str:
    """Each file of the checkout of main on its line as checkout of main: <path>, empty for none."""
    return "".join(f"checkout of main: {file}\n" for file in files)
