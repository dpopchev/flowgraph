"""The record made by `fgraph init`: the path --dir gives, else the key's folder, else `.fgraph/`.

A record is a directory, and git commits no empty one, so init writes a `config.toml` at the
defaults of every key it names: the commits of the record on, the development off.
"""

from collections.abc import Callable
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.git import GitError
from flowgraph.item.commands import Written
from flowgraph.record.config import Settings, make_config
from flowgraph.record.location import KEY, NAMES, FindNamed, IsDir, no_name
from flowgraph.record.store import OpenStore

# What the config.toml of a new record holds: the defaults.
INITIAL: Settings = {"git": {"commit": True}, "development": {"enabled": False}}

# Make the directory of the record; what it returns is ignored.
MakeDir = Callable[[Path], object]

# Remove the directory of the record, which holds nothing by then; what it returns is ignored.
RemoveDir = Callable[[Path], object]


class RecordHeldError(ValueError):
    """The path to make the record at is a directory already, or holds a record; names it."""


class NoDirectoryError(ValueError):
    """The parent of the path to make the record at is no directory; names both."""


def place_record(
    directory: Path, given: Path | None, is_dir: IsDir, named: Path | None = None
) -> Path:
    """The path of the record to make: the path given, else the key's folder, else `.fgraph/`.

    A path given IS the record, as every other command reads --dir: it is returned as given, and
    neither the folder named nor `.fgraph/` is looked at. Raises RecordHeldError when the path
    given is a directory already, and NoDirectoryError when its parent is no directory.
    With no path given the folder named comes first, and a `.fgraph/` beside it is not looked
    at; `.fgraph/` is made in `directory`. Raises NoDirectoryError when the parent of the folder
    named is none, and RecordHeldError naming the record when the folder named, `.fgraph/` or
    `fgraph/` is held.
    """
    if given is not None:
        if is_dir(given):
            raise RecordHeldError(
                f"--dir {given} is a directory already: fgraph init makes the record at the path "
                "--dir names, so name one that is not there"
            )
        if not is_dir(given.parent):
            raise NoDirectoryError(f"--dir names {given}, but {given.parent} is no directory")
        return given
    if named is not None:
        if is_dir(named):
            raise RecordHeldError(f"{named} holds a record already")
        if not is_dir(named.parent):
            raise NoDirectoryError(
                f"git config {KEY} names {named}, but {named.parent} is no directory"
            )
        return named
    for name in NAMES:
        if is_dir(directory / name):
            raise RecordHeldError(f"{directory / name} holds a record already")
    return directory / NAMES[0]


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
