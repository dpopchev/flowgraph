"""The two standard streams of the calls of fgraph mcp, taken by the thread that writes to them.

A call takes what fgraph writes on sys.stdout and sys.stderr, as its answer. Two calls at once, a
write and the reads answered while it runs, each get their own text: while any call runs the
streams are routers that give a write to the text of the thread that made it, and to the stream
they replaced from any other thread (B-0224).
"""

import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TextIO

_OUT: ContextVar[TextIO | None] = ContextVar("taken_out", default=None)
_ERR: ContextVar[TextIO | None] = ContextVar("taken_err", default=None)


class _Router:
    """A stream that writes to the text its thread takes, else to the stream it replaced."""

    def __init__(self, replaced: TextIO, taken: ContextVar[TextIO | None]) -> None:
        self._replaced = replaced
        self._taken = taken

    def _target(self) -> TextIO:
        taken = self._taken.get()
        return self._replaced if taken is None else taken

    def write(self, text: str) -> int:
        return self._target().write(text)

    def flush(self) -> None:
        self._target().flush()

    def __getattr__(self, name: str) -> object:
        return getattr(self._replaced, name)


class _Running:
    """The calls running now and the streams they replaced, under one lock."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.count = 0
        self.replaced: tuple[TextIO, TextIO] | None = None


_RUNNING = _Running()


@contextmanager
def taking(out: TextIO, err: TextIO) -> Iterator[None]:
    """Adapter: what this thread writes on sys.stdout and sys.stderr goes to out and err.

    The streams are routers from the first call that enters to the last that leaves, whatever the
    order they leave in; the ones before are put back then.
    """
    with _RUNNING.lock:
        if _RUNNING.count == 0:
            _RUNNING.replaced = (sys.stdout, sys.stderr)
            sys.stdout = _Router(sys.stdout, _OUT)  # type: ignore[assignment]
            sys.stderr = _Router(sys.stderr, _ERR)  # type: ignore[assignment]
        _RUNNING.count += 1
    out_token, err_token = _OUT.set(out), _ERR.set(err)
    try:
        yield
    finally:
        _OUT.reset(out_token)
        _ERR.reset(err_token)
        with _RUNNING.lock:
            _RUNNING.count -= 1
            if _RUNNING.count == 0 and _RUNNING.replaced is not None:
                sys.stdout, sys.stderr = _RUNNING.replaced
