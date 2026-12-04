"""The record made by `fgraph init`: the path --dir gives, else the key's folder, else `.fgraph/`.

init_record of flowgraph.parser.init makes the record and commits it.
"""

from collections.abc import Callable
from pathlib import Path

from flowgraph.record.config import Settings
from flowgraph.record.location import KEY, NAMES, IsDir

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
