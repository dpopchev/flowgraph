"""The end of serve_lines once the reader of its output has closed (B-0234).

The reader is an injected write that refuses with BrokenPipeError. No call starts once a reply is
refused, and a call in flight finishes its change to the record before serve_lines returns; the
status is 0 in both cases. The process of the steps is tests/functional/test_mcp_closed_reader.py.
"""

import json
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

from flowgraph.mcp.closing import CLOSING_TOOLS
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.stdio import serve_lines
from flowgraph.mcp.tools import Command, Ran

pytestmark = pytest.mark.edge

TOOLS = (*READ_TOOLS, *CLOSING_TOOLS)
WAIT = 10


def land(id_: int) -> str:
    arguments = {"directory": ".", "id": "U-0001", "message": "chore: land"}
    params = {"name": "land", "arguments": arguments}
    return json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})


def refusing(text: str) -> None:
    raise BrokenPipeError


def test_no_call_is_started_once_a_reply_is_refused() -> None:
    ran: list[str] = []

    def run_command(command: Command) -> Ran:
        ran.append(command.argv[0])
        return Ran(0, "{}\n", "")

    def lines() -> Iterator[str]:
        yield land(1)
        yield land(2)

    status = serve_lines(lines(), refusing, TOOLS, run_command, "1", lambda: "1", read_waits=None)
    assert (status, ran) == (0, ["land"])


def test_a_call_in_flight_when_the_input_ends_finishes_its_change_to_the_record(
    tmp_path: Path,
) -> None:
    record = tmp_path / "record.txt"
    started = threading.Event()
    release = threading.Event()

    def run_command(command: Command) -> Ran:
        started.set()
        assert release.wait(WAIT)
        record.write_text("landed\n")
        return Ran(0, "{}\n", "")

    def lines() -> Iterator[str]:
        yield land(1)
        assert started.wait(WAIT)
        release.set()

    status = serve_lines(lines(), refusing, TOOLS, run_command, "1", lambda: "1", read_waits=2.0)
    assert (status, record.read_text()) == (0, "landed\n")
