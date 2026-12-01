"""The parse of a file of the record, and a memo of it kept in memory for the life of one run.

make_memo makes a Parse that keeps each parse by the sha256 of its text, so a file is parsed once
however often it is read, and a file a write changed is parsed anew with no invalidation. One memo
is made per run of a command and handed down to every reader of the stores that run opens; nothing
is written to disk, and the memo goes when the run lets it go.

A parse handed out is never mutated by its readers: pydantic validates without changing its input.
"""

import tomllib
from collections.abc import Callable
from hashlib import sha256
from typing import Any

# The parse of the text of a file of the record; raises tomllib.TOMLDecodeError when it is no TOML.
Parse = Callable[[str], dict[str, Any]]


def make_memo() -> Parse:
    """A parse that parses each text once and hands out the same parse for it after."""
    parses: dict[str, dict[str, Any]] = {}

    def parse(text: str) -> dict[str, Any]:
        key = sha256(text.encode("utf-8")).hexdigest()
        if key not in parses:
            parses[key] = tomllib.loads(text)
        return parses[key]

    return parse
