"""The record made by `fgraph init`, committed inside a git work tree.

Where it goes is said by flowgraph.record.init (U-0019). In a git work tree that keeps the record
the .gitignore of the top gets the line of the folder local/ beside it.
"""

from dataclasses import replace
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written, kept_in
from flowgraph.development.git import GitError
from flowgraph.development.gitignore_git import IgnoreChange
from flowgraph.item.commands import Written
from flowgraph.record.config import make_config
from flowgraph.record.init import MakeDir, RemoveDir, place_record
from flowgraph.record.location import FindNamed, IsDir, no_name
from flowgraph.store.store import OpenStore, Store

# The folder beside the record that holds the inbox and the snapshot of the tracker.
LOCAL = "local"

# The last line init says: the read of what each command of the record it made runs.
DELIVERY = "fgraph delivery prints what each command of the record runs\n"


def holding(store: Store, change: IgnoreChange | None) -> Store:
    """The store whose changed files hold the .gitignore too, when it was clean before.

    A .gitignore with changes not committed, or not tracked yet, is the work of the person:
    written, never committed. Restoring the store puts the file back as it was.
    """
    if change is None or not change.written:
        return store

    def restore_files() -> None:
        store.restore_files()
        change.put_back()

    def find_changed_files() -> list[Path]:
        return [*store.find_changed_files(), *([change.path] if change.clean else [])]

    return replace(store, find_changed_files=find_changed_files, restore_files=restore_files)


def said_of(change: IgnoreChange | None, said: Said) -> Said:
    """What init says of the line: the line it added, and a warning for a file not written or
    not committed; nothing where no line was needed."""
    if change is None:
        return said
    if not change.written:
        why = change.why_not
        warning = f"fgraph: warning: {change.line} is not added to {change.path}: {why}\n"
        return Said(said.out, said.warning + warning, said.status)
    out = f"gitignore: added {change.line} to {change.path}\n"
    warning = (
        ""
        if change.clean
        else f"fgraph: warning: {change.path} is not committed: "
        "it holds changes not committed or git does not track it yet\n"
    )
    return Said(said.out + out, said.warning + warning, said.status)


def init_record(
    directory: Path,
    given: Path | None,
    is_dir: IsDir,
    make_dir: MakeDir,
    remove_dir: RemoveDir,
    open_store: OpenStore,
    open_git: OpenGit,
    find_named: FindNamed = no_name,
) -> Said:
    """Make the record of the directory and say its path; commit it inside a git work tree.

    The folder find_named names for the directory is made, else `.fgraph/`; a path given skips
    the key and is the record.

    Raises the refusals of place_record, and GitError when git refuses the commit: the files
    written, the .gitignore among them, are taken back and the directory made is removed, so
    nothing of the record is left. A repository that holds a record already is refused first and
    nothing is written, the .gitignore neither.
    """
    named = None if given is not None else find_named(directory)
    record = place_record(directory, given, is_dir, named)
    make_dir(record)
    store = open_store(record)
    store.save_settings({})
    written = Written(f"record: {record}\n", "chore: make the record")
    change = None
    try:
        work_tree = kept_in(record, open_git)
        if work_tree is not None:
            change = work_tree.ignore_folder(record.parent / LOCAL)
            store = holding(store, change)
        said = said_of(change, commit_written(written, store, record, open_git, make_config("")))
    except GitError:
        store.restore_files()
        remove_dir(record)
        raise
    return replace(said, out=said.out + DELIVERY)
