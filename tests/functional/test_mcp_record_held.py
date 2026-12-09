"""The criterion of B-0085: config_set of fgraph mcp refuses keys holding a word of the developer.

Run end to end in process, `fgraph mcp`, given on its stdin the messages of an agent session
on a record whose held keys the developer set. The refusal is read back as a tool error and the
values are read back through fgraph config show after the session.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

HELD = (
    "development.approver",
    "development.gate",
    "delivery.push",
    "delivery.bump",
    "delivery.install",
)
HELD_IDS: dict[str, int] = dict(zip(HELD, (2, 3, 4, 5, 6), strict=True))
REFUSAL = "refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"
SET_PARALLEL = "set development.parallel = 3\n"
HELD_LINES = (
    'development.approver = "developer"',
    'development.gate = "make check"',
    "delivery.push = true",
    'delivery.bump = "echo {version}"',
    'delivery.install = "echo installed"',
)
SCRIPT: Sequence[Sequence[str]] = (
    ("config", "set", "development.approver", "developer"),
    ("config", "set", "development.gate", "make check"),
    ("config", "set", "delivery.push", "true"),
    ("config", "set", "delivery.bump", "echo {version}"),
    ("config", "set", "delivery.install", "echo installed"),
)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    for argv in SCRIPT:
        assert fgraph([*argv], path).status == 0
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
        call(
            2,
            "config_set",
            {"directory": directory, "key": "development.approver", "value": "agent"},
        ),
        call(3, "config_set", {"directory": directory, "key": "development.gate", "value": "none"}),
        call(4, "config_set", {"directory": directory, "key": "delivery.push", "value": "false"}),
        call(5, "config_set", {"directory": directory, "key": "delivery.bump", "value": "none"}),
        call(6, "config_set", {"directory": directory, "key": "delivery.install", "value": "none"}),
        call(
            7, "config_set", {"directory": directory, "key": "development.parallel", "value": "3"}
        ),
        call(8, "config_show", {"directory": directory}),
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


@pytest.mark.parametrize("key", HELD)
def test_a_config_set_of_a_held_key_is_a_tool_error(session: Outcome, key: str) -> None:
    assert result(session, HELD_IDS[key]).get("isError") is True


@pytest.mark.parametrize("key", HELD)
def test_the_refusal_holds_its_one_line(session: Outcome, key: str) -> None:
    assert result(session, HELD_IDS[key]).get("content") == [
        {"type": "text", "text": REFUSAL.format(key=key)}
    ]


@pytest.mark.parametrize("line", HELD_LINES)
def test_a_held_key_keeps_its_value_after_the_session(
    session: Outcome, record: Path, line: str
) -> None:
    assert line in fgraph(["config", "show"], record, load_config=read_config).out.splitlines()


def test_a_config_set_of_another_key_answers_the_line_of_the_set(session: Outcome) -> None:
    assert result(session, 7).get("content") == [{"type": "text", "text": SET_PARALLEL}]


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
