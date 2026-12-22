"""What fgraph tracker push last wrote of each counterpart, kept in .fgraph/tracker-last.toml.

A table per external name holds the title the counterpart was created with, the state of its
last step and whether it was blocked then, yes or no; the file is committed in the push commit,
so a drift is told from a move of the record not yet pushed.
"""

import tomllib
from pathlib import Path

import tomli_w

from flowgraph.criterion import Reply
from flowgraph.record.config import ConfigError

# The file of the record, relative to it.
LAST = "tracker-last.toml"

# The fields kept of a counterpart, by its external name: title, state, blocked, as text.
Last = dict[str, dict[str, str]]


def read_last(record: Path) -> Last:
    """Adapter: the fields kept of each counterpart; none when the file is not there.

    Raises ConfigError naming the file when it is no TOML or a table of it holds no text.
    """
    path = record / LAST
    if not path.is_file():
        return {}
    try:
        held = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ConfigError(f"{path} cannot be read: {error}") from error
    if not all(
        isinstance(table, dict) and all(isinstance(value, str) for value in table.values())
        for table in held.values()
    ):
        raise ConfigError(f"{path} holds a table that is no title and state as text")
    return {name: dict(table) for name, table in held.items()}


def flag(blocked: bool) -> str:
    """The text a blocked flag is kept and listed as: yes or no."""
    return (Reply.YES if blocked else Reply.NO).value


def merged(before: Last, written: Last) -> Last:
    """The fields kept, those written laid over those kept, name by name."""
    return {name: {**before.get(name, {}), **written.get(name, {})} for name in {*before, *written}}


def write_last(record: Path, last: Last) -> None:
    """Adapter: write the file, its names sorted; a file already holding the same is left as it
    is, so a second push changes none."""
    text = tomli_w.dumps({name: dict(sorted(last[name].items())) for name in sorted(last)})
    path = record / LAST
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def read_last_text(record: Path) -> str | None:
    """Adapter: the file as its text, as last written; None when it is not there."""
    path = record / LAST
    return path.read_text(encoding="utf-8") if path.is_file() else None


def restore_last(record: Path, text: str | None) -> None:
    """Adapter: put the file back to its text from read_last_text, or remove it when none."""
    path = record / LAST
    if text is None:
        path.unlink(missing_ok=True)
    else:
        path.write_text(text, encoding="utf-8")
