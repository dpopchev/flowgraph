"""The check of about.exclude: a path is told to name a file or a folder when the key is set,
never by the file (S-0402)."""

import json
from collections.abc import Iterable
from pathlib import PurePosixPath

from flowgraph.development.work_tree import WorkTree
from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import ABOUT_EXCLUDE
from flowgraph.shortfall.exclude import is_excluded

_NEITHER = ", and neither is the folder it would be in"


def exclude_check(text: str, files: Iterable[str]) -> tuple[str | None, tuple[str, ...]]:
    """The line refusing the value of about.exclude, and the paths that are not there yet.

    The value is paths separated by commas; the files given are those of the whole work tree, git
    tracks or could add. A path that is one of them or lies above one is let by. One that names
    nothing yet is let by too when its parent is the root or holds a file, and is then listed for
    a note; one whose parent names nothing either, one outside the root (above it, absolute) and
    the root itself, as a lone slash or a lone dot, are refused, the first refusal returned.
    """
    held = list(files)
    later: list[str] = []
    for written in (each.strip() for each in text.split(",")):
        name = written.rstrip("/") or written
        if not name:
            continue
        parts = PurePosixPath(name).parts
        if name in ("/", ".") or name.startswith("/") or ".." in parts:
            return _refused(text, name, ""), ()
        if any(is_excluded(path, [name]) for path in held):
            continue
        parent = PurePosixPath(name).parent.as_posix()
        if parent != "." and not any(is_excluded(path, [parent]) for path in held):
            return _refused(text, name, _NEITHER), ()
        later.append(name)
    return None, tuple(later)


def _refused(text: str, name: str, more: str) -> str:
    """The line refusing the value of the key for the path named."""
    said = f"{ABOUT_EXCLUDE} is {json.dumps(text)}: {name} is no file or folder of the repository"
    return said + more


def refuse_exclude(key: str, value: str, work_tree: WorkTree | None) -> tuple[str, ...]:
    """Refuse the value of about.exclude that names no file and no folder of the work tree.

    Raises ConfigError naming the key and the path, also for a record in no git work tree; any
    other key is let by. Returns the paths let by that are not there yet, none for another key.
    """
    if key != ABOUT_EXCLUDE:
        return ()
    files = work_tree.source_files([""]) if work_tree else []
    refusal, later = exclude_check(value, files)
    if refusal is not None:
        raise ConfigError(refusal)
    return later
