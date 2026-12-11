"""A call with an argument its tool does not take is refused by the server, and runs nothing."""

import json
from typing import Any

import pytest

from flowgraph.mcp.protocol import replied
from flowgraph.mcp.reads import STATUS
from flowgraph.mcp.tools import Command, Ran

pytestmark = pytest.mark.view

VERSION = "0.19.0"
LINE = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "status",
            "arguments": {"directory": "/src/project", "bogus": "x"},
        },
    }
)


def answer(run: list[Command]) -> dict[str, Any]:
    """The reply to the call of status with the argument bogus, the commands run appended to run."""

    def run_command(command: Command) -> Ran:
        run.append(command)
        return Ran(0, "{}\n", "")

    reply = replied(LINE, (STATUS,), run_command, VERSION, lambda: VERSION)
    return json.loads(reply or "null")


def test_an_unknown_argument_is_refused_with_its_tool_error() -> None:
    assert answer([])["result"]["content"] == [
        {
            "type": "text",
            "text": "the arguments of status are refused: bogus: Extra inputs are not permitted",
        }
    ]


def test_the_refusal_of_an_unknown_argument_is_a_tool_error() -> None:
    assert answer([])["result"]["isError"] is True


def test_an_unknown_argument_runs_nothing() -> None:
    run: list[Command] = []
    answer(run)
    assert run == []
