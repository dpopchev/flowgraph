"""The parse of a file of the record, kept in memory for the life of one command run.

parse_toml parses the text of a file; inside a run made by per_run it keeps each parse by the
sha256 of its text, so a file is parsed once however often it is read, and a file a write changed
is parsed anew with no invalidation. Nothing is written to disk and the memo is dropped when the
run ends; outside a run it parses every time, as tomllib does.

A parse handed out is never mutated by its readers: pydantic validates without changing its input.
"""

import tomllib
from collections.abc import Callable
from contextvars import ContextVar
from functools import wraps
from hashlib import sha256
from typing import Any

# The parses of the run in progress by the sha256 of their text; None outside a run.
_MEMO: ContextVar[dict[str, dict[str, Any]] | None] = ContextVar("parse_memo", default=None)


def parse_toml(text: str) -> dict[str, Any]:
    """The parse of the text, the one kept for this run when the text was parsed in it before."""
    memo = _MEMO.get()
    if memo is None:
        return tomllib.loads(text)
    key = sha256(text.encode("utf-8")).hexdigest()
    if key not in memo:
        memo[key] = tomllib.loads(text)
    return memo[key]


def per_run[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    """The function, each call of which keeps its own memo of parses until it returns."""

    @wraps(function)
    def run(*args: P.args, **kwargs: P.kwargs) -> R:
        token = _MEMO.set({})
        try:
            return function(*args, **kwargs)
        finally:
            _MEMO.reset(token)

    return run
