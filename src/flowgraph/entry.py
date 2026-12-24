"""The entry point of the `fgraph` command: it wires the real effects into flowgraph.cli.run."""

import errno
import importlib.metadata
import io
import os
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from flowgraph.cli import open_files, open_git, read_config, record_named, run, run_quiet
from flowgraph.command.seed import Edges, init_repository, listed, seeded
from flowgraph.development.config_git import record_value
from flowgraph.development.gate import run_gate_tail
from flowgraph.development.relay import run_relayed
from flowgraph.mcp.stdio import serve_stdio
from flowgraph.reader_gone import (
    READER_GONE,
    Reader,
    ending_waits,
    kept_writing,
    status_after,
)
from flowgraph.record.lock import lock_files
from flowgraph.status.terminal import terminal_height, terminal_width
from flowgraph.tracker.azure_send import open_azure


def silence_stdout() -> None:
    """Adapter: point stdout at the null device, so the flush at exit prints nothing."""
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def open_null() -> int:
    """Adapter: open the null device for reading and writing, as the lowest number free."""
    return os.open(os.devnull, os.O_RDWR)


def null_stream(number: int, mode: str) -> io.TextIOWrapper:
    """Adapter: a text stream on the file of that number, which it does not close."""
    return io.TextIOWrapper(io.FileIO(number, mode, closefd=False), encoding="utf-8")


def sys_stream(name: str) -> object:
    """Adapter: the stream of sys of that name, None where Python left it unset."""
    return getattr(sys, name, None)


def set_sys_stream(name: str, stream: object) -> None:
    """Adapter: set the stream of sys of that name."""
    setattr(sys, name, stream)


def open_closed_streams(
    fstat: Callable[[int], object] = os.fstat,
    null: Callable[[], int] = open_null,
    make_stream: Callable[[int, str], object] = null_stream,
    get_stream: Callable[[str], object] = sys_stream,
    set_stream: Callable[[str, object], None] = set_sys_stream,
) -> None:
    """Open the null device on each of the files 0, 1 and 2 that is closed, as git does (B-0235).

    The files go in the order 0, 1, 2, so each open takes the number it fills, since every lower
    one is open by then, and no later file opened takes it. A stream of sys that is None, as
    Python leaves it for a closed file, becomes a text stream on the file. An error of fstat other
    than EBADF is raised.
    """
    for number, name, mode in ((0, "stdin", "r"), (1, "stdout", "w"), (2, "stderr", "w")):
        try:
            fstat(number)
        except OSError as refused:
            if refused.errno != errno.EBADF:
                raise
            null()
        if get_stream(name) is None:
            set_stream(name, make_stream(number, mode))


def flush_stderr(text: str) -> None:
    """Adapter: write the text to stderr and flush it, so a partial line of a check is seen.

    A refusal of the pipe points stderr at the null device, so the flush at exit prints nothing.
    """
    try:
        sys.stderr.write(text)
        sys.stderr.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stderr.fileno())
        raise


def main() -> None:
    """Run the command in the working directory of the process, on its arguments and streams.

    A name that is no UTF-8 reaches both streams with each such byte escaped, never as an error of
    the encoding (B-0214). Each write to stdout is flushed, so a frame of watch reaches a pipe as
    it is written. A call of a tool of fgraph mcp is a run on these same effects, given its own two
    streams, and what it prints on stdout is taken too, as the text which its answer takes. A
    standard file closed at the start is the null device, so what is written to it is dropped.
    """
    open_closed_streams()
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    reader = Reader()
    write = kept_writing(reader, partial(print, end="", flush=True))
    relay = partial(run_relayed, write=write, write_error=kept_writing(Reader(), flush_stderr))
    fgraph = partial(
        run,
        is_dir=Path.is_dir,
        open_store=open_files,
        open_git=open_git,
        now=lambda: datetime.now(UTC),
        wait=time.sleep,
        load_config=read_config,
        run_gate=relay,
        run_check=relay,
        run_red=run_quiet,
        make_dir=Path.mkdir,
        remove_dir=Path.rmdir,
        find_named=record_named,
        find_value=record_value,
        lock_record=partial(lock_files, wait=time.sleep),
        version=partial(importlib.metadata.version, "flowgraph"),
        open_tracker=open_azure,
    )
    serving = partial(fgraph, run_gate=run_gate_tail, run_check=run_gate_tail)
    try:
        status = fgraph(
            sys.argv[1:],
            Path.cwd(),
            write=write,
            wait=ending_waits(reader, time.sleep),
            write_error=sys.stderr.write,
            width=terminal_width,
            height=terminal_height,
            serve=partial(serve_stdio, serving),
            seed=partial(seeded, fgraph, Edges(listed, init_repository), os.environ),
        )
    except BrokenPipeError:
        silence_stdout()
        sys.exit(READER_GONE)
    if reader.gone:
        silence_stdout()
    sys.exit(status_after(status, reader))


if __name__ == "__main__":
    main()
