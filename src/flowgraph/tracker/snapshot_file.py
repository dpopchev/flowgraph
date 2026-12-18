"""The adapters of the snapshot: local/outside.toml beside the record, outside git (S-0363).

local/ is ignored by git, as the inbox beside it: the file is no part of the record, no commit
holds it, and a pull that asks writes it too.
"""

import tomllib
from pathlib import Path

import tomli_w

from flowgraph.record.config import ConfigError
from flowgraph.snapshot import Snapshot, SnapshotError, make_snapshot, snapshot_table

# The file, relative to the folder local/ beside the record.
OUTSIDE = "outside.toml"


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
    try:
        table = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error
    try:
        return make_snapshot(table)
    except SnapshotError as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error


def _put_back(path: Path, earlier: str | None) -> None:
    """Write the earlier content of the file back, or remove the file when there was none."""
    if earlier is None:
        path.unlink(missing_ok=True)
    else:
        path.write_text(earlier, encoding="utf-8")


def write_snapshot(record: Path, snapshot: Snapshot) -> None:
    """Adapter: write the file whole, read it again and put the earlier content back (none
    removed) when it does not hold the snapshot; then raises ConfigError naming the file."""
    path = snapshot_path(record)
    earlier = path.read_text(encoding="utf-8") if path.is_file() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(tomli_w.dumps(snapshot_table(snapshot)), encoding="utf-8")
    try:
        written = read_snapshot(record)
    except ConfigError:
        _put_back(path, earlier)
        raise
    if written != snapshot:
        _put_back(path, earlier)
        raise ConfigError(f"{path} does not hold the snapshot written")
