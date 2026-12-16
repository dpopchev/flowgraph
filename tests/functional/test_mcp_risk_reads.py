"""The tools brief, about, shortfall, knowledge and show of `fgraph mcp` answer a Risk as their
commands do (S-0325).

Run end to end in process, `fgraph mcp`, on the files of a record in a temporary directory.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional import command

pytestmark = pytest.mark.functional

RECORD = (
    ("add", "term", "lane", "--means", "a path of work"),
    ("add", "risk", "The cache goes stale", "--trigger", "a stale read", "--impact", "wrong"),
    ("amend", "R-0001", "--about", "lane", "--response", "purge it"),
    ("note", "R-0001", "--finding", "a fact", "--about", "lane"),
)
CALLS = (
    ("brief", {"id": "R-0001"}, "a stale read"),
    ("about", {"id": "R-0001"}, "terms (1)"),
    ("about", {"id": "lane", "through": True}, "R-0001"),
    ("shortfall", {}, "item-about-no-term"),
    ("knowledge", {}, "R-0001#1"),
    ("show", {"id": "R-0001#1"}, "R-0001#1"),
)


def served(directory: Path) -> dict[Any, dict[str, Any]]:
    """The replies of one session that calls each tool of CALLS once, by the id of its call."""
    sent: list[dict[str, Any]] = [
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
    ]
    for id_, (name, arguments, _) in enumerate(CALLS, 1):
        params = {"name": name, "arguments": {"directory": str(directory), **arguments}}
        sent.append({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})
    done = command.mcp_session("".join(json.dumps(each) + "\n" for each in sent), directory)
    return {json.loads(line).get("id"): json.loads(line) for line in done.out.splitlines()}


def test_each_tool_answers_a_risk_as_its_command_does(tmp_path: Path) -> None:
    command.runs(tmp_path, *RECORD)
    replies = served(tmp_path)
    answered = {
        name: (
            replies[id_]["result"].get("isError", False),
            expected in replies[id_]["result"]["content"][0]["text"],
            "not implemented yet" in replies[id_]["result"]["content"][0]["text"],
        )
        for id_, (name, _, expected) in enumerate(CALLS, 1)
    }
    assert set(answered.values()) == {(False, True, False)}
