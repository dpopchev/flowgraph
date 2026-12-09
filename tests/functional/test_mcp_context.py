"""The criterion of S-0239: an agent session calls the tool context of fgraph and is answered the
text fgraph context prints.

Run end to end in process, `fgraph mcp`, given on its stdin the messages of an agent session shaped
as those of tests/functional/test_mcp_reads.py, on a record holding a term, a started Story about it
and a standing decision that governs a file.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "gate", "--means", "a check before a landing"),
    (
        "add",
        "story",
        "the story title",
        "--given",
        "a state",
        "--when",
        "an action",
        "--then",
        "another",
        "--about",
        "gate",
    ),
    ("add", "task", "a task title", "--parent", "S-0001", "--output", "changed: src/gate.py"),
    ("start", "S-0001"),
    (
        "note",
        "S-0001",
        "--decision",
        "the gate runs before a landing",
        "--mark",
        "standing",
        "--governs",
        "src/gate.py",
        "--about",
        "gate",
    ),
)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    for argv in SCRIPT:
        assert fgraph([*argv], path).status == 0
    return path


def messages(record: Path) -> str:
    """The messages of the session, one JSON a line, in the order sent."""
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
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "context", "arguments": {"directory": str(record)}},
        },
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(record: Path) -> Outcome:
    return mcp_session(messages(record), record)


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def replies(session: Outcome) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    return {message.get("id"): message for message in map(parsed, session.out.splitlines())}


def result(session: Outcome, id_: Any) -> dict[str, Any]:
    """The result of the reply under that id, or an empty one."""
    return replies(session).get(id_, {}).get("result", {})


def context_tool(session: Outcome) -> dict[str, Any]:
    """The tool context as listed, or an empty one."""
    tools = result(session, 1).get("tools", [])
    return next((tool for tool in tools if tool.get("name") == "context"), {})


def test_the_tool_context_is_listed(session: Outcome) -> None:
    assert context_tool(session).get("name") == "context"


def test_the_tool_context_requires_directory(session: Outcome) -> None:
    assert context_tool(session).get("inputSchema", {}).get("required") == ["directory"]


def test_the_call_gives_what_context_prints(session: Outcome, record: Path) -> None:
    text = fgraph(["context"], record).out
    assert result(session, 2).get("content") == [{"type": "text", "text": text}]


def test_the_context_holds_the_project_term(session: Outcome) -> None:
    assert "gate" in result(session, 2).get("content", [{}])[0].get("text", "")


def test_the_context_holds_the_standing_line(session: Outcome) -> None:
    assert "the gate runs before a landing" in result(session, 2)["content"][0]["text"]


def test_the_call_is_one_text_and_no_error(session: Outcome) -> None:
    called = result(session, 2)
    assert (called.get("isError", False), len(called.get("content", []))) == (False, 1)


def test_the_server_ends_with_zero_when_its_input_closes(session: Outcome) -> None:
    assert session.status == 0
