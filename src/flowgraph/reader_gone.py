"""The end of fgraph when the reader of its stdout closes: only the printing stops."""

from collections.abc import Callable
from dataclasses import dataclass

# The status a shell reads when a reader closed the pipe: 128 and SIGPIPE (13), as git log ends.
READER_GONE = 141

Write = Callable[[str], object]
Wait = Callable[[float], object]


@dataclass
class Reader:
    """Whether the reader of stdout has closed its end: set by the first write it refuses."""

    gone: bool = False


def kept_writing(reader: Reader, write: Write) -> Write:
    """Wrap write so that a write the pipe refuses is dropped, as are the ones after it.

    The command is not stopped: what it was to record, commit, merge or push is done as it is
    without a reader, and only the printing stops.
    """

    def guarded(text: str) -> None:
        if reader.gone:
            return
        try:
            write(text)
        except BrokenPipeError:
            reader.gone = True

    return guarded


def ending_waits(reader: Reader, wait: Wait) -> Wait:
    """Wrap wait so that, the reader gone, it raises BrokenPipeError instead of waiting.

    The one command that waits between two writes is watch, which has nothing left to do then.
    """

    def guarded(seconds: float) -> None:
        if reader.gone:
            raise BrokenPipeError
        wait(seconds)

    return guarded


def status_after(status: int, reader: Reader) -> int:
    """The status of the run, or READER_GONE where it ended 0 and the reader had closed."""
    return READER_GONE if reader.gone and status == 0 else status
