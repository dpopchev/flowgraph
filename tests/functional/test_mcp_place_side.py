"""The criterion of S-0381: the tool place sets the side of a knowledge line, and the tool knowledge
with unplaced lists the lines placed on no side.

Run end to end in process, `fgraph mcp`, given on its stdin the calls of an agent on a record of one
Story with two lines: S-0001#1 noted with no side and S-0001#2 holding the side project. Each answer
is read back as the result of its call; an answer is a list of text items, each one read.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
NO_SIDE = ["note", "S-0001", "--decision", "the rule with no side", "--mark", "standing"]
PROJECT = [
    "note",
    "S-0001",
    "--decision",
    "the rule with side",
    "--mark",
    "standing",
    "--side",
    "project",
]
PLACED = "placed S-0001#1 on project\n"
HOLDS = "fgraph: error: S-0001#2 holds the side project already: a side is set once"
NEITHER = "the arguments of place are refused: side:"
DASH = "refused: -x is no ref of a line: a ref does not begin with a dash"


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("place")
    for argv in (ADD_STORY, NO_SIDE, PROJECT):
        assert fgraph(argv, path).status == 0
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
        call(1, "knowledge", {"directory": directory, "unplaced": True}),
        call(2, "place", {"directory": directory, "ref": "S-0001#1", "side": "project"}),
        call(3, "knowledge", {"directory": directory, "unplaced": True}),
        call(4, "place", {"directory": directory, "ref": "S-0001#2", "side": "process"}),
        call(5, "place", {"directory": directory, "ref": "S-0001#1", "side": "middle"}),
        call(6, "place", {"directory": directory, "ref": "-x", "side": "project"}),
        call(7, "knowledge", {"directory": directory, "side": "process"}),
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


def texts(session: Outcome, id_: int) -> list[str]:
    """The text items of the answer under that id, each one."""
    return [item["text"] for item in result(session, id_).get("content", [])]


def lines(session: Outcome, id_: int) -> list[dict[str, Any]]:
    """The lines a knowledge answer lists, in the order it lists them."""
    (answer,) = texts(session, id_)
    return json.loads(answer)["lines"]


def test_unplaced_lists_the_line_with_no_side_alone(session: Outcome) -> None:
    listed = lines(session, 1)
    assert [line["ref"] for line in listed] == ["S-0001#1"]
    assert [line["side"] for line in listed] == [None]


def test_place_sets_the_side_and_answers_what_place_prints(session: Outcome) -> None:
    assert texts(session, 2) == [PLACED]


def test_a_second_unplaced_lists_nothing(session: Outcome) -> None:
    assert lines(session, 3) == []


def test_place_of_a_line_holding_its_side_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 4).get("isError") is True
    assert texts(session, 4) == [HOLDS]


def test_place_with_a_side_that_is_neither_is_refused_by_the_arguments(session: Outcome) -> None:
    assert result(session, 5).get("isError") is True
    assert texts(session, 5)[0].startswith(NEITHER)


def test_place_with_a_ref_that_begins_with_a_dash_is_refused(session: Outcome) -> None:
    assert result(session, 6).get("isError") is True
    assert texts(session, 6) == [DASH]


def test_the_refused_calls_wrote_nothing(session: Outcome) -> None:
    assert lines(session, 7) == []


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
