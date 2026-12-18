"""The check and the gate of a run whose reader may close: their output read and printed on.

A command that writes straight to the pipe of fgraph is ended by SIGPIPE once the reader of that
pipe has closed. Its streams that are no terminal are read here and written on by the guarded
writes of the run, which drop what a closed reader refuses, so the command ends by its own
status. A terminal is not read: the command keeps it, with its color and its pace.
"""

import codecs
import os
import selectors
import subprocess
from collections.abc import Callable
from pathlib import Path

from flowgraph.reader_gone import Write

CHUNK = 65536
STDOUT, STDERR = 1, 2

IsTerminal = Callable[[int], bool]
SameFile = Callable[[int, int], bool]


def same_file(first: int, second: int) -> bool:
    """Adapter: whether the two open files of those numbers are one, as 2>&1 makes them."""
    one, two = os.fstat(first), os.fstat(second)
    return (one.st_dev, one.st_ino) == (two.st_dev, two.st_ino)


def run_relayed(
    command: str,
    directory: Path,
    write: Write,
    write_error: Write,
    is_terminal: IsTerminal = os.isatty,
    joined: SameFile = same_file,
) -> int:
    """Adapter: run the command line through the shell in the directory; its exit status.

    Its stdout and stderr that are no terminal are read as they come, in chunks, and given to
    write and write_error as text, each chunk at once; both go to write when stderr is the same
    file as stdout. The reading goes on whatever a writer does, so the command is neither held
    by a full pipe nor ended by a reader that has closed. A stream that is a terminal is not
    read: the command takes it as it is.
    """
    out_piped = not is_terminal(STDOUT)
    err_piped = not is_terminal(STDERR)
    if not (out_piped or err_piped):
        return subprocess.run(command, shell=True, cwd=directory, check=False).returncode
    merged = out_piped and err_piped and joined(STDOUT, STDERR)
    child = subprocess.Popen(
        command,
        shell=True,
        cwd=directory,
        stdout=subprocess.PIPE if out_piped else None,
        stderr=subprocess.STDOUT if merged else (subprocess.PIPE if err_piped else None),
    )
    sinks: dict[int, Write] = {}
    if child.stdout is not None:
        sinks[child.stdout.fileno()] = write
    if child.stderr is not None:
        sinks[child.stderr.fileno()] = write_error
    try:
        _relay(sinks)
    except BaseException:
        child.kill()
        raise
    finally:
        for stream in (child.stdout, child.stderr):
            if stream is not None:
                stream.close()
    return child.wait()


def _relay(sinks: dict[int, Write]) -> None:
    """Read each file of sinks until it ends, giving every chunk to its writer as text."""
    decoders = {
        number: codecs.getincrementaldecoder("utf-8")("backslashreplace") for number in sinks
    }
    with selectors.DefaultSelector() as selector:
        for number in sinks:
            selector.register(number, selectors.EVENT_READ)
        while selector.get_map():
            for key, _ in selector.select():
                data = os.read(key.fd, CHUNK)
                text = decoders[key.fd].decode(data, final=not data)
                if text:
                    sinks[key.fd](text)
                if not data:
                    selector.unregister(key.fd)
