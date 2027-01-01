"""The shell of fgraph mcp: it reads a message a line on stdin and writes each reply on stdout.

Each call is one run of fgraph in process, in the directory it names, given the effects main() of
src/flowgraph/cli.py gives run(), so one server writes main and the worktree of a work item alike
and a write takes the lock of its record as the command line does, the server holding none (F-0022).
"""

import importlib
import importlib.metadata
import io
import json
import os
import re
import sys
import threading
import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, wait
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from typing import Any, Protocol, TextIO

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.closing import CLOSING_TOOLS
from flowgraph.mcp.moves import MOVE_TOOLS
from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.protocol import InstalledVersion, RunCommand, replied
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.streams import taking
from flowgraph.mcp.terms import TERM_TOOLS
from flowgraph.mcp.tools import Command, Ran, Tool
from flowgraph.mcp.tracker import TRACKER_PULL, TRACKER_PUSH

# Write text to a stream; what it returns is ignored, so a stream's write and a list's append fit.
Write = Callable[[str], object]

# Serve the tools of fgraph until the input closes; the exit status.
Serve = Callable[[], int]

SERVED = (
    *READ_TOOLS,
    TRACKER_PUSH,
    TRACKER_PULL,
    *MOVE_TOOLS,
    *CLOSING_TOOLS,
    *ADD_TOOLS,
    *PLANNING_TOOLS,
    *RECORD_TOOLS,
    *TERM_TOOLS,
)
# Seconds a read waits for the writes sent before it, counted from when each was read (B-0224).
READ_WAITS = 2.0
NOT_A_DIRECTORY = (
    "fgraph: error: {directory} is not a directory: a call runs fgraph in the directory it names"
)


class Fgraph(Protocol):
    """run() of fgraph with every effect bound but its two streams."""

    def __call__(
        self, argv: Sequence[str], cwd: Path, *, write: Write, write_error: Write
    ) -> int: ...


def called(fgraph: Fgraph, command: Command) -> Ran:
    """Run the command through fgraph in its directory, taking what it wrote and what it refused.

    The parser of fgraph writes its refusal to sys.stderr and exits before run() is reached: that
    line is the refusal of the call, and the server goes on.
    """
    if not command.directory.is_dir():
        return Ran(2, "", NOT_A_DIRECTORY.format(directory=command.directory) + "\n")
    out: list[str] = []
    err = io.StringIO()
    shown = io.StringIO()
    with taking(shown, err):
        try:
            status = fgraph(
                command.argv, command.directory, write=out.append, write_error=err.write
            )
        except SystemExit as refused:
            status = refused.code if isinstance(refused.code, int) else 2
    return Ran(status, "".join(out), err.getvalue(), shown.getvalue())


def tool_called(line: str) -> str | None:
    """The name of the tool a line calls, or None for any other line."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(message, dict) or message.get("method") != "tools/call":
        return None
    params = message.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    return name if isinstance(name, str) else None


def tool_directory(line: str) -> str:
    """The real path of the directory a call names, or "" when it names none that a path is.

    Two spellings of one directory, relative, through a link or with a slash at the end, are one.
    """
    try:
        arguments = json.loads(line)["params"]["arguments"]
        return os.path.realpath(arguments["directory"])
    except KeyError, TypeError, ValueError:
        return ""


def serve_lines(
    lines: Iterable[str],
    write: Write,
    tools: Sequence[Tool[Any]],
    run_command: RunCommand,
    version: str,
    installed: InstalledVersion,
    *,
    read_waits: float | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    """Write the reply of each line read; 0 once the lines end and every call is answered.

    With no read_waits, one line after the other, each answered before the next is read. Given
    read_waits, a call of a tool that is no read runs on a thread for the real path of the directory
    it names, one at a time in the order read in each directory, so the line after it is read at
    once and the writes of two directories run side by side; the calls that name no usable directory
    share one thread of their own (S-0360). A call of a read waits for the writes sent before it,
    in every directory, until the write it waits for is read_waits seconds old, counted from when
    that write was read, and is then answered before it: a read behind a quick move sees the move,
    one behind a gate is answered within read_waits seconds (B-0224).
    """
    replying = threading.Lock()
    writes = {tool.name for tool in tools} - {tool.name for tool in READ_TOOLS}
    gone = threading.Event()

    def answer(line: str) -> None:
        reply = replied(line, tools, run_command, version, installed)
        if reply is not None:
            with replying:
                try:
                    write(reply + "\n")
                except BrokenPipeError:
                    gone.set()

    if read_waits is None:
        for line in lines:
            if gone.is_set():
                break
            if line.strip():
                answer(line)
        return 0
    sent: list[tuple[float, Future[None]]] = []
    with ExitStack() as stack:
        writing_in: dict[str, ThreadPoolExecutor] = {}

        def writing_for(directory: str) -> ThreadPoolExecutor:
            if directory not in writing_in:
                writing_in[directory] = stack.enter_context(ThreadPoolExecutor(max_workers=1))
            return writing_in[directory]

        for line in lines:
            if gone.is_set():
                break
            if not line.strip():
                continue
            name = tool_called(line)
            if name in writes:
                sent.append((clock(), writing_for(tool_directory(line)).submit(answer, line)))
                continue
            if name is not None:
                sent = [each for each in sent if not each[1].done() or each[1].exception()]
                for sent_at, pending in sent:
                    left = sent_at + read_waits - clock()
                    if not wait([pending], timeout=max(left, 0.0)).done:
                        break
            answer(line)
    for _, each in sent:
        each.result()
    return 0


def installed_version(running: str) -> str:
    """Adapter: the latest version of fgraph installed now, read again at each call.

    Each version lives in a folder of its own beside the one this server runs from, and the folder
    holds .installed once it is whole (scripts/utils/install_fgraph.py). A server run from another
    place, or from a folder gone, finds none and answers the running version, so a call never fails.
    """
    found = [
        each.name
        for each in Path(sys.prefix).parent.glob("*")
        if re.fullmatch(r"\d+\.\d+\.\d+", each.name) and (each / ".installed").is_file()
    ]
    return max(found, key=lambda name: tuple(map(int, name.split("."))), default=running)


def protocol_streams() -> tuple[TextIO, TextIO]:
    """Adapter: the protocol's own copies of stdin and stdout, the process left with none of them.

    fd 0 then reads /dev/null and fd 1 writes to stderr, so a check or a gate a call runs neither
    reads a message nor writes into the replies (S-0159).
    """
    protocol_in = os.fdopen(os.dup(0), "r", encoding="utf-8")
    protocol_out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    nothing = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)
    os.close(nothing)
    os.dup2(2, 1)
    return protocol_in, protocol_out


def silence(stream: TextIO) -> None:
    """Adapter: point a stream's descriptor at the null device, so its exit flush is quiet."""
    nothing = os.open(os.devnull, os.O_WRONLY)
    os.dup2(nothing, stream.fileno())
    os.close(nothing)


def serve_stdio(fgraph: Fgraph) -> int:
    """Serve SERVED on the streams of the protocol, each call a run of fgraph, until stdin closes.

    The streams are those protocol_streams() keeps: sys.stdin and sys.stdout are neither read nor
    written here, and sys.stdout, still fd 1, then writes to stderr.
    """
    protocol_in, protocol_out = protocol_streams()

    def write(text: str) -> None:
        try:
            protocol_out.write(text)
            protocol_out.flush()
        except BrokenPipeError:
            silence(protocol_out)
            raise

    running = importlib.metadata.version("flowgraph")
    return serve_lines(
        protocol_in,
        write,
        SERVED,
        partial(called, fgraph),
        running,
        partial(installed_version, running),
        read_waits=READ_WAITS,
    )
