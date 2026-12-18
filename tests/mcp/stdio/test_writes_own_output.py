"""Two writes of two directories at one time each answer with the text of their own run (S-0360).

The run of each is inside the other, held by a barrier, when it writes on sys.stdout and sys.stderr
and in its streams of fgraph; no sleep and no process.
"""

import json
import sys
import threading
from collections.abc import Sequence
from functools import partial
from pathlib import Path

import pytest

from flowgraph.mcp.closing import CLOSING_TOOLS
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.stdio import Write, called, serve_lines

pytestmark = pytest.mark.edge

WAIT = 5


def land(id_: int, directory: Path) -> str:
    arguments = {"directory": str(directory), "id": "U-0001"}
    params = {"name": "land", "arguments": arguments}
    return json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})


def test_two_writes_at_one_time_are_each_answered_with_their_own_output(tmp_path: Path) -> None:
    inside = threading.Barrier(2, timeout=WAIT)
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()

    def fgraph(argv: Sequence[str], cwd: Path, *, write: Write, write_error: Write) -> int:
        inside.wait()
        print(f"gate of {cwd.name}")
        print(f"warning of {cwd.name}", file=sys.stderr)
        write(f"out of {cwd.name}\n")
        write_error(f"err of {cwd.name}\n")
        inside.wait()
        return 0

    replies: dict[int, str] = {}

    def write(text: str) -> None:
        reply = json.loads(text)
        replies[reply["id"]] = reply["result"]["content"][0]["text"]

    serve_lines(
        [land(1, first), land(2, second)],
        write,
        (*READ_TOOLS, *CLOSING_TOOLS),
        partial(called, fgraph),
        "1",
        lambda: "1",
        read_waits=2.0,
    )
    assert replies == {1: "gate of first\nout of first\n", 2: "gate of second\nout of second\n"}
