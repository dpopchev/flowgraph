"""The notes waiting in local/inbox, read as file names: the adapter of the inbox that status,
a frame and context list above the Backlog (S-0204).
"""

from collections.abc import Callable
from pathlib import Path

# The file names of the notes waiting in the inbox, sorted; an empty list when there are none.
FindInbox = Callable[[], list[str]]


def read_inbox(record: Path) -> list[str]:
    """The sorted names of the regular files in local/inbox beside the record, not starting
    with a dot; an empty list when that folder is absent."""
    folder = record.parent / "local" / "inbox"
    if not folder.is_dir():
        return []
    return sorted(
        entry.name
        for entry in folder.iterdir()
        if entry.is_file() and not entry.name.startswith(".")
    )
