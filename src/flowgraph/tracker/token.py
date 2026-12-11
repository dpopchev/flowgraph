"""The token of the tracker: read from the file tracker.token-file names, never shown.

The named adapter of the file the token is kept in; its value is given to the port alone.
"""

from pathlib import Path

from flowgraph.record.config_key import TRACKER_TOKEN_FILE
from flowgraph.tracker.port import TrackerError


class TokenMissingError(TrackerError):
    """A token file that is missing or holds no token; the message names the key and the path."""

    def __init__(self, path: Path, why: str) -> None:
        super().__init__(f"{TRACKER_TOKEN_FILE} names {path}, which {why}: no token is read")


def read_token(path: Path) -> str:
    """Adapter: the token the file holds, its blanks stripped, ~ expanded in the path.

    Raises TokenMissingError naming the path when the file is missing, unreadable or empty.
    """
    held = path.expanduser()
    try:
        text = held.read_text(encoding="utf-8")
    except OSError as error:
        raise TokenMissingError(held, f"cannot be read ({error.strerror})") from error
    token = text.strip()
    if not token:
        raise TokenMissingError(held, "is empty")
    return token
