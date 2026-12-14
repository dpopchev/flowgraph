"""The sha of a completion must change a file its brief names: a record-only commit is no work.

A brief that names a file (its title, expected output or description, read as the named files
read it) is judged at the sha given: when no file the commit changes outside the record is one
it names, the completion is refused (B-0135). A brief naming no file is not judged.
"""

from collections.abc import Iterable
from pathlib import Path

from flowgraph.criterion import CommitError, make_commit
from flowgraph.development.commit import OpenGit
from flowgraph.development.named_files import (
    OUT_OF_BOUNDS,
    files_not_named,
    outside_record,
    path_words,
)
from flowgraph.item.moves import load_holder
from flowgraph.record import Config
from flowgraph.store.store import Store
from flowgraph.task import StartedTask, TaskIdError, TaskNotFoundError, parse_task_id, task_id_text
from flowgraph.work_item import BlockedWorkItem
from flowgraph.work_item.paths import names_path

# The refusal of a completion at a commit that changes none of the files its brief names.
NO_NAMED = (
    "{id} cannot complete: the commit {sha} changes none of the files its brief names;"
    " its brief reads as paths: {words}"
)


class NoNamedFileError(ValueError):
    """A completion at a commit that changes none of the files its brief names."""


def words_read_as_paths(texts: Iterable[str]) -> list[str]:
    """The words of the texts, each cut at Out of bounds:, that name a path, sorted."""
    words = frozenset().union(*(path_words(text.partition(OUT_OF_BOUNDS)[0]) for text in texts))
    return sorted(word for word in words if names_path(word))


def check_sha_names_task(
    item: str, sha: str | None, store: Store, record: Path, open_git: OpenGit, config: Config
) -> None:
    """Raise NoNamedFileError when the brief names a file and the commit changes none of them.

    Nothing is read unless the development is on, a commit is given and the id is a Task's, the
    same as the check of the named files: a work item, a Feature and a text that is no id are not
    asked, nor a sha that is no commit. The Task must be a started Task of a work item that is not
    blocked; a work tree git does not give is not asked. The files under the directory of the
    record are not named changes, so a commit of the record alone is refused for a brief that
    names a file.
    """
    if not config.development.enabled or sha is None:
        return
    try:
        task_id = parse_task_id(item)
        make_commit(sha)
    except TaskIdError, CommitError:
        return
    try:
        holder = load_holder(store)(task_id)
    except TaskNotFoundError:
        return
    if isinstance(holder, BlockedWorkItem):
        return
    task = next((t for t in holder.tasks if t.id == task_id and isinstance(t, StartedTask)), None)
    work_tree = open_git(record) if task is not None else None
    if task is None or work_tree is None:
        return
    texts = (task.title, task.expected_output, task.description)
    read = words_read_as_paths(texts)
    if not read:
        return
    changed = work_tree.changed_files(sha)
    if changed is None:
        return
    outside = outside_record(changed, record, work_tree.path)
    named = set(outside) - set(files_not_named(outside, texts))
    if not named:
        raise NoNamedFileError(
            NO_NAMED.format(id=task_id_text(task_id), sha=sha, words=", ".join(read))
        )
