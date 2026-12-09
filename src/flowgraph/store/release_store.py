"""The releases of a store: the install a release ran, kept once per tag as `releases/TAG.toml`."""

import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Never

from flowgraph.held import write_checked
from flowgraph.record.parse_memo import Parse

# The directory of every release inside a record, one file per tag, named by its tag.
RELEASES = "releases"

# The key of the file of a release that holds the install command it ran.
INSTALL = "install"


class NoReleaseStoreError(Exception):
    """An install saved into a store that was built without the releases of its record."""


class ReleaseFileError(Exception):
    """The file of a release that holds no install, or an install written that reads back wrong."""


@dataclass(frozen=True)
class ReleaseStore:
    """The reads and writes of the installs of the releases of one record, by tag."""

    find_install: Callable[[str], str | None]
    save_install: Callable[[str, str], None]


def release_file(record: Path, tag: str) -> Path:
    """The path of the file of the release of that tag in the record."""
    return record / RELEASES / f"{tag}.toml"


def read_install(record: Path, tag: str, parse: Parse = tomllib.loads) -> str | None:
    """Adapter: the install the release of that tag ran; None when its file is not there.

    Raises ReleaseFileError naming the path when the file holds no install.
    """
    path = release_file(record, tag)
    if not path.is_file():
        return None
    try:
        held = parse(path.read_text(encoding="utf-8")).get(INSTALL)
    except tomllib.TOMLDecodeError as error:
        raise ReleaseFileError(f"{path} holds no install: {error}") from error
    if not isinstance(held, str):
        raise ReleaseFileError(f"{path} holds no install: no text under {INSTALL!r}")
    return held


def write_install(record: Path, tag: str, command: str) -> None:
    """Adapter: write the install of the release of that tag as its one file in the record.

    It is written beside its file and read back before it replaces it; ReleaseFileError when it
    reads back different, the file then being as it was.
    """
    path = release_file(record, tag)
    write_checked(
        path,
        {INSTALL: command},
        lambda beside: read_install_at(beside) == command,
        ReleaseFileError(f"{path}: the install written reads back different"),
    )


def read_install_at(path: Path) -> str | None:
    """Adapter: the install one file holds; None when it holds none."""
    held = tomllib.loads(path.read_text(encoding="utf-8")).get(INSTALL)
    return held if isinstance(held, str) else None


def _find_none(tag: str) -> None:
    """The find of a store that holds no release."""
    return None


def _take_none(tag: str, command: str) -> Never:
    """The save of a store that takes no release."""
    raise NoReleaseStoreError(f"this store keeps no release: the install of {tag!r} is not saved")


# The releases of a store built without them: it holds none and takes none.
NO_RELEASES = ReleaseStore(_find_none, _take_none)
