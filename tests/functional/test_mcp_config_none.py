"""The criterion of S-0379: config_set of fgraph mcp refuses none for a key of free text.

Run end to end in process, `fgraph mcp`, given on its stdin an agent's call of config_set with
the value none for a key of free text the tool may set. The refusal is read back as a tool error
and the configuration file is left unwritten.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import Outcome, mcp_session

pytestmark = pytest.mark.functional

KEY = "development.test_paths"
REFUSAL = (
    'development.test_paths is "none": none is how a key that is not set is shown;'
    " fgraph config unset development.test_paths clears it"
)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    (path / ".fgraph").mkdir()
    return path


def call(id_: int, name: str, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the id, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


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
        call(1, "config_set", {"directory": str(record), "key": KEY, "value": "none"}),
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


def result(session: Outcome, id_: int) -> dict[str, Any]:
    """The result of the reply under that id, or an empty one."""
    replies = {message.get("id"): message for message in map(parsed, session.out.splitlines())}
    return replies.get(id_, {}).get("result", {})


def test_a_config_set_of_none_for_a_key_of_free_text_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 1).get("isError") is True


def test_the_refusal_holds_its_one_line(session: Outcome) -> None:
    texts = [item.get("text") for item in result(session, 1).get("content", [])]
    assert texts == [f"fgraph: error: {REFUSAL}"]


def test_the_refused_none_writes_no_configuration(session: Outcome, record: Path) -> None:
    assert not (record / CONFIG).exists()


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
