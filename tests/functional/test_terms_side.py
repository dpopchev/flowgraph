"""The criterion of S-0307: a developer reads the side of each term from fgraph terms --format json.

Run end to end in process on a record holding the term churn, of the project, and the term gate,
of the process: the command, and the tool terms of fgraph mcp, which answers the same list.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "churn", "--means", "the rate at which work items are reopened"),
    ("add", "term", "gate", "--means", "a check before a landing"),
)
LISTED = [
    {
        "name": "churn",
        "means": "the rate at which work items are reopened",
        "is_a": [],
        "part_of": [],
        "side": "project",
    },
    {
        "name": "gate",
        "means": "a check before a landing",
        "is_a": [],
        "part_of": [],
        "side": "process",
    },
]


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    for argv in SCRIPT:
        assert fgraph([*argv], path).status == 0
    return path


def messages(record: Path) -> str:
    """The messages of a session that lists the terms as the tool terms, one JSON a line."""
    sent: tuple[dict[str, Any], ...] = (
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
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "terms", "arguments": {"directory": str(record)}},
        },
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


def parsed(line: str) -> Any:
    """The JSON of the line, or None when it is none."""
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return None


@pytest.mark.xfail(strict=True, reason="S-0307: the side is not in the JSON list yet (T-1763)")
def test_the_command_gives_the_side_of_each_term(record: Path) -> None:
    assert parsed(fgraph(["terms", "--format", "json"], record).out) == LISTED


@pytest.mark.xfail(strict=True, reason="S-0307: the side is not in the tool answer yet (T-1763)")
def test_the_tool_terms_gives_the_side_of_each_term(record: Path) -> None:
    session: Outcome = mcp_session(messages(record), record)
    reply = next(
        (message for message in map(parsed, session.out.splitlines()) if message.get("id") == 1),
        {},
    )
    content = reply.get("result", {}).get("content", [{}])
    assert parsed(content[0].get("text", "")) == LISTED
