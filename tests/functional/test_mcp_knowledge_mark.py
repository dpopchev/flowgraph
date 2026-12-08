"""The criterion of S-0224: the tool knowledge, asked for the live standing lines alone, gives them.

Run end to end as a real process, `fgraph mcp`, on a record that holds live standing lines, a live
open line, live lines of no mark and a superseded standing line; the answer is what the command
prints for the same options.
"""

import json
import os
import subprocess
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = [
    ["add", "story", "a title", *CRITERION],
    ["note", "S-0001", "--decision", "old rule", "--mark", "standing"],
    ["note", "S-0001", "--decision", "new rule", "--mark", "standing", "--supersedes", "S-0001#1"],
    ["note", "S-0001", "--decision", "another rule", "--mark", "standing"],
    ["note", "S-0001", "--finding", "is it one file", "--mark", "open"],
    ["note", "S-0001", "--finding", "the store is one file"],
]


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool knowledge, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "knowledge", "arguments": arguments},
    }


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A directory whose record holds the lines of RECORD."""
    path = tmp_path_factory.mktemp("mcp-knowledge-mark").resolve()
    for argv in RECORD:
        done = fgraph(argv, path)
        assert done.status == 0, f"{' '.join(argv)}: {done.err}"
    return path


@pytest.fixture(scope="module")
def session(record: Path) -> Iterator[dict[Any, dict[str, Any]]]:
    """The replies of a session that asks for the live standing lines, and for every line."""
    directory = str(record)
    sent: Sequence[dict[str, Any]] = (
        {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "a-client", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        call(1, {"directory": directory, "live": True, "mark": "standing"}),
        call(2, {"directory": directory}),
    )
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=record,
        env=os.environ,
        input="".join(json.dumps(message) + "\n" for message in sent),
        capture_output=True,
        text=True,
        timeout=60,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.stdout.splitlines():
        message = json.loads(line)
        replies[message.get("id")] = message
    yield replies


def texts(session: dict[Any, dict[str, Any]], id_: int) -> list[str]:
    """The texts of the lines the call under that id answered."""
    document = json.loads(session[id_]["result"]["content"][0]["text"])
    return [line["text"] for line in document["lines"]]


def test_the_tool_asked_for_the_live_standing_lines_gives_those_alone(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert texts(session, 1) == ["another rule", "new rule"]


def test_the_tool_asked_for_the_live_standing_lines_gives_the_json_of_the_command(
    record: Path, session: dict[Any, dict[str, Any]]
) -> None:
    printed = fgraph(["knowledge", "--format", "json", "--live", "--mark", "standing"], record).out
    assert session[1]["result"]["content"] == [{"type": "text", "text": printed}]


def test_the_tool_asked_for_nothing_still_gives_every_line(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert len(texts(session, 2)) == 5
