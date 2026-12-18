"""The check and the gate of a run whose reader may close: their output read and printed on.

A command that writes straight to the pipe of fgraph is ended by SIGPIPE once the reader of that
pipe has closed. Its streams that a reader can close, a pipe or a socket, are read here and
written on by the guarded writes of the run, which drop what a closed reader refuses, so the
command ends by its own status. A file, a device or a terminal is not read: the command keeps
it, with its color and its pace. The reading ends with the command, the shell of the check,
and not with the last process that holds its pipes: what a process it left behind prints
later is not read (B-0239).

Linux or POSIX alone: the count of bytes a pipe holds is asked with the FIONREAD ioctl.
"""

import codecs
import fcntl
import os
import selectors
import stat
import struct
import subprocess
import termios
import threading
from collections.abc import Callable, Mapping
from pathlib import Path

from flowgraph.reader_gone import Write

CHUNK = 65536
STDOUT, STDERR = 1, 2

Decoder = codecs.IncrementalDecoder

LeftToTheCommand = Callable[[int], bool]
SameFile = Callable[[int, int], bool]


def left_to_the_command(number: int) -> bool:
    """Adapter: whether the open file of that number is no pipe and no socket, as a file is."""
    kind = os.fstat(number).st_mode
    return not (stat.S_ISFIFO(kind) or stat.S_ISSOCK(kind))


def same_file(first: int, second: int) -> bool:
    """Adapter: whether the two open files of those numbers are one, as 2>&1 makes them."""
    one, two = os.fstat(first), os.fstat(second)
    return (one.st_dev, one.st_ino) == (two.st_dev, two.st_ino)


def run_relayed(
    command: str,
    directory: Path,
    write: Write,
    write_error: Write,
    is_left_to_the_command: LeftToTheCommand = left_to_the_command,
    joined: SameFile = same_file,
) -> int:
    """Adapter: run the command line through the shell in the directory; its exit status.

    Its stdout and stderr that a reader can close, a pipe or a socket, are read as they come, in
    chunks, and given to write and write_error as text, each chunk at once; both go to write
    when stderr is the same file as stdout. The reading goes on whatever a writer does, so the
    command is neither held by a full pipe nor ended by a reader that has closed. A stream that
    is a file, a device or a terminal is not read: the command takes it as it is.
    """
    out_piped = not is_left_to_the_command(STDOUT)
    err_piped = not is_left_to_the_command(STDERR)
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
        _relay(child, sinks)
    except BaseException:
        child.kill()
        raise
    finally:
        for stream in (child.stdout, child.stderr):
            if stream is not None:
                stream.close()
    return child.wait()


def _relay(child: subprocess.Popen[bytes], sinks: dict[int, Write]) -> None:
    """Adapter: read each file of sinks, every chunk to its writer as text, until the child ends.

    A file that ends first is done. Once the child has ended, what its pipes hold then is read
    and no more: a process the command left behind may keep them open, and is not waited for.
    The thread that waits for the child is joined and its pipe closed before this returns.
    """
    decoders = {
        number: codecs.getincrementaldecoder("utf-8")("backslashreplace") for number in sinks
    }
    woken, wake = os.pipe()
    waiter = threading.Thread(target=_wake_at_end, args=(child, wake), daemon=True)
    waiter.start()
    try:
        _read_until_end(woken, sinks, decoders)
    except BaseException:
        child.kill()
        raise
    finally:
        waiter.join()
        os.close(woken)
        os.close(wake)


def _read_until_end(woken: int, sinks: dict[int, Write], decoders: Mapping[int, Decoder]) -> None:
    """Read the sinks until they end or woken has a byte, then what the open ones hold."""
    with selectors.DefaultSelector() as selector:
        for number in (*sinks, woken):
            selector.register(number, selectors.EVENT_READ)
        while len(selector.get_map()) > 1 and woken in selector.get_map():
            for key, _ in selector.select():
                if key.fd == woken:
                    selector.unregister(woken)
                    continue
                data = os.read(key.fd, CHUNK)
                text = decoders[key.fd].decode(data, final=not data)
                if text:
                    sinks[key.fd](text)
                if not data:
                    selector.unregister(key.fd)
        for number in sinks:
            if number in selector.get_map():
                _read_held(number, decoders[number], sinks[number])


def _wake_at_end(child: subprocess.Popen[bytes], wake: int) -> None:
    """Adapter: wait for the child, then write a byte to wake: the reading takes it as the end."""
    child.wait()
    os.write(wake, b"x")


def _read_held(number: int, decoder: Decoder, write: Write) -> None:
    """Read the bytes the pipe holds now, which no process that has ended can add to."""
    held = struct.unpack("i", fcntl.ioctl(number, termios.FIONREAD, struct.pack("i", 0)))[0]
    while held > 0:
        data = os.read(number, min(held, CHUNK))
        if not data:
            break
        held -= len(data)
        text = decoder.decode(data)
        if text:
            write(text)
    tail = decoder.decode(b"", final=True)
    if tail:
        write(tail)
