"""The entry point of the `fgraph` command: it wires the real effects into flowgraph.cli.run."""

import importlib.metadata
import io
import os
import sys
import time
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from flowgraph.cli import open_files, open_git, read_config, record_named, run, run_gate, run_quiet
from flowgraph.command.seed import Edges, init_repository, listed, seeded
from flowgraph.development.gate import run_gate_tail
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


def main() -> None:
    """Run the command in the working directory of the process, on its arguments and streams.

    A name that is no UTF-8 reaches both streams with each such byte escaped, never as an error of
    the encoding (B-0214). Each write to stdout is flushed, so a frame of watch reaches a pipe as
    it is written. A call of a tool of fgraph mcp is a run on these same effects, given its own two
    streams, and what it prints on stdout is taken too, as the text which its answer takes.
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    fgraph = partial(
        run,
        is_dir=Path.is_dir,
        open_store=open_files,
        open_git=open_git,
        now=lambda: datetime.now(UTC),
        wait=time.sleep,
        load_config=read_config,
        run_gate=run_gate,
        run_check=run_gate,
        run_red=run_quiet,
        make_dir=Path.mkdir,
        remove_dir=Path.rmdir,
        find_named=record_named,
        lock_record=partial(lock_files, wait=time.sleep),
        version=partial(importlib.metadata.version, "flowgraph"),
        open_tracker=open_azure,
    )
    reader = Reader()
    try:
        status = fgraph(
            sys.argv[1:],
            Path.cwd(),
            write=kept_writing(reader, partial(print, end="", flush=True)),
            wait=ending_waits(reader, time.sleep),
            write_error=sys.stderr.write,
            width=terminal_width,
            height=terminal_height,
            serve=partial(serve_stdio, partial(fgraph, run_gate=run_gate_tail)),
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
