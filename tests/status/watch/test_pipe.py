"""The frames of fgraph watch written to a pipe: each one reaches it as it is written.

Run as a process of its own, its stdout a pipe, since the buffer of a stream is what is under
test; the second frame is an hour away, so a frame held in the buffer is not read in time.
"""

import selectors
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge

# The seconds to the second frame, and those the first is waited for. The wait ends when the
# frame arrives, so its limit only guards against a hang; under the interval, a frame held in the
# buffer is still not read.
INTERVAL = 3600
PATIENCE = 600


@pytest.fixture
def watching(tmp_path: Path) -> Iterator[subprocess.Popen[str]]:
    """fgraph watch of an empty record, two frames an hour apart, its stdout a pipe."""
    (tmp_path / ".fgraph").mkdir()
    argv = [sys.executable, "-m", "flowgraph.cli", "watch", "-n", str(INTERVAL), "--count", "2"]
    process = subprocess.Popen(argv, cwd=tmp_path, stdout=subprocess.PIPE, text=True)
    yield process
    process.kill()
    process.wait()


def line_after_head(process: subprocess.Popen[str]) -> str:
    """The line under the head and the record line of the first frame; empty without.

    Read within PATIENCE seconds. The frame is written whole, so once its head is ready the
    lines under it are too.
    """
    assert process.stdout is not None
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        ready = selector.select(PATIENCE)
    if not ready:
        return ""
    process.stdout.readline()
    process.stdout.readline()
    return process.stdout.readline()


def test_the_first_frame_of_watch_reaches_a_pipe_before_the_second_is_due(
    watching: subprocess.Popen[str],
) -> None:
    assert line_after_head(watching) == "Backlog (0)\n"
