"""The seen on of a Bug: a version or the sha of a commit, the two forms fgraph takes."""

import re
from typing import NewType

# A version: 0.58.0, v0.58.0 or fgraph 0.58.0, each number with no leading zero.
VERSION = re.compile(r"(?:v|fgraph )?(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
# A commit sha: 7 to 40 lowercase hex digits.
SHA = re.compile(r"[0-9a-f]{7,40}")

SeenOn = NewType("SeenOn", str)


class SeenOnError(ValueError):
    """A seen on that is neither a version nor a commit sha."""


def make_seen_on(text: str) -> SeenOn:
    """The seen on of the text, which is a version or a commit sha, whole.

    Raises SeenOnError naming the two forms and the text when it is any other text, a blank
    included.
    """
    if VERSION.fullmatch(text) or SHA.fullmatch(text):
        return SeenOn(text)
    raise SeenOnError(
        "--seen-on takes a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a commit sha of 7 to 40 "
        f"hex digits, not '{text}'"
    )
