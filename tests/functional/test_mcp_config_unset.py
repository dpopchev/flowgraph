"""The criterion of S-0380: config_unset of fgraph mcp clears a key of the configuration.

Run end to end in process, `fgraph mcp`, given on its stdin the calls of an agent on a record whose
status.backlog is 7 and whose tracker.area is an area. Each answer is read back as the result of
its call, and the configuration after the session as fgraph config show prints it.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

REFUSAL = (
    "refused: tracker.area is the developer's to clear;"
    " run `fgraph config unset tracker.area` yourself"
)
UNSET_SET = "unset status.backlog = 5\n"
UNSET_NONE = "unset tracker.state-backlog = none\n"
UNKNOWN = "fgraph: error: no.such.key is no key of the configuration"
DASH = "refused: -x is no key of the configuration: a key does not begin with a dash"
AREA = 'tracker.area = "Platform"'
BACKLOG = "status.backlog = 5"


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    assert fgraph(["config", "set", "status.backlog", "7"], path).status == 0
    assert fgraph(["config", "set", "tracker.area", "Platform"], path).status == 0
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
        call(1, "config_unset", {"directory": directory, "key": "status.backlog"}),
        call(2, "config_unset", {"directory": directory, "key": "tracker.area"}),
        call(3, "config_unset", {"directory": directory, "key": "no.such.key"}),
        call(4, "config_unset", {"directory": directory, "key": "tracker.state-backlog"}),
        call(5, "config_unset", {"directory": directory, "key": "-x"}),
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


def test_an_unset_of_a_set_key_answers_what_the_command_prints(session: Outcome) -> None:
    assert result(session, 1).get("content") == [{"type": "text", "text": UNSET_SET}]


def test_an_unset_of_a_held_key_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 2).get("isError") is True


def test_the_refusal_of_a_held_key_holds_its_one_line(session: Outcome) -> None:
    assert result(session, 2).get("content") == [{"type": "text", "text": REFUSAL}]


def test_a_refused_held_key_keeps_its_value(session: Outcome, record: Path) -> None:
    shown = fgraph(["config", "show"], record, load_config=read_config).out.splitlines()
    assert AREA in shown


def test_an_unset_key_is_shown_back_at_its_default(session: Outcome, record: Path) -> None:
    shown = fgraph(["config", "show"], record, load_config=read_config).out.splitlines()
    assert BACKLOG in shown


def test_an_unset_of_a_word_that_is_no_key_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 3).get("isError") is True


def test_the_refusal_of_a_word_that_is_no_key_holds_its_one_line(session: Outcome) -> None:
    assert result(session, 3).get("content") == [{"type": "text", "text": UNKNOWN}]


def test_an_unset_of_a_key_that_holds_no_value_answers_what_the_command_prints(
    session: Outcome,
) -> None:
    assert result(session, 4).get("content") == [{"type": "text", "text": UNSET_NONE}]


def test_an_unset_of_a_key_that_begins_with_a_dash_is_refused(session: Outcome) -> None:
    assert result(session, 5).get("isError") is True
    assert result(session, 5).get("content") == [{"type": "text", "text": DASH}]


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
