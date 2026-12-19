"""The adapters of the snapshot: local/outside.toml beside the record, outside git (S-0363).

local/ is ignored by git, as the inbox beside it: the file is no part of the record, no commit
holds it, and a pull that asks writes it too.
"""

import os
import tomllib
from pathlib import Path

import tomli_w

from flowgraph.record.config import ConfigError
from flowgraph.snapshot import Snapshot, SnapshotError, make_snapshot, snapshot_table

# The file, relative to the folder local/ beside the record.
OUTSIDE = "outside.toml"

# The file beside OUTSIDE the new content is written to, then put in place of it by one replace.
BESIDE = "outside.toml.tmp"


def snapshot_path(record: Path) -> Path:
    """The file of the snapshot: local/outside.toml beside the record."""
    return record.parent / "local" / OUTSIDE


def read_snapshot(record: Path) -> Snapshot | None:
    """Adapter: the snapshot the file holds; None when the file is not there.

    Raises ConfigError naming the file when it is no TOML or holds no snapshot.
    """
    path = snapshot_path(record)
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error
    return _parse(path, text)


def _parse(path: Path, text: str) -> Snapshot:
    """The snapshot the text read from path holds; raises ConfigError naming path when it is no
    TOML or holds no snapshot."""
    try:
        table = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error
    try:
        return make_snapshot(table)
    except SnapshotError as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error


def _replace_checked(path: Path, beside: Path, snapshot: Snapshot) -> None:
    """Write the snapshot to beside, read that file again, and replace path by it; a file beside
    that holds no snapshot is never put in place."""
    beside.write_text(tomli_w.dumps(snapshot_table(snapshot)), encoding="utf-8")
    written = _parse(path, beside.read_text(encoding="utf-8"))
    if written != snapshot:
        raise ConfigError(f"{path} does not hold the snapshot written")
    os.replace(beside, path)


def write_snapshot(record: Path, snapshot: Snapshot) -> None:
    """Adapter: put the snapshot in place of the file in one replace, after a re-read of the file
    beside it.

    A write, a re-read or a replace that fails removes the file beside and raises ConfigError
    naming the file; the earlier file is left as it was.
    """
    path = snapshot_path(record)
    beside = path.with_name(BESIDE)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _replace_checked(path, beside, snapshot)
    except OSError as error:
        beside.unlink(missing_ok=True)
        raise ConfigError(f"{path} cannot be written: {error}") from error
    except ConfigError:
        beside.unlink(missing_ok=True)
        raise
