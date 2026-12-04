"""The record made by `fgraph init`, committed inside a git work tree.

Where it goes is said by flowgraph.record.init (U-0019).
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.git import GitError
from flowgraph.item.commands import Written
from flowgraph.record.config import make_config
from flowgraph.record.init import INITIAL, MakeDir, RemoveDir, place_record
from flowgraph.record.location import FindNamed, IsDir, no_name
from flowgraph.record.store import OpenStore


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

    Raises the refusals of place_record, and GitError when git refuses the commit: the file
    written is taken back and the directory made is removed, so nothing of the record is left.
    """
    named = None if given is not None else find_named(directory)
    record = place_record(directory, given, is_dir, named)
    make_dir(record)
    store = open_store(record)
    store.save_settings(INITIAL)
    written = Written(f"record: {record}\n", "chore: make the record")
    try:
        return commit_written(written, store, record, open_git, make_config(""))
    except GitError:
        store.restore_files()
        remove_dir(record)
        raise
