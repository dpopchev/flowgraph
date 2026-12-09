"""The criterion of S-0187: an agent session lists the terms as a tool and relates one to another.

Run end to end in process, `fgraph mcp`, given on its stdin the messages of an agent session
on a record holding two terms and a Story about one of them. The relation is read back through the
tool about of both terms.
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
    ("add", "term", "lane", "--means", "one work item in its own worktree"),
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
)
RELATED = "related gate part-of lane\n"
REFUSED_ARGUMENTS = "the arguments of relate are refused: second: Field required"
REQUIRED = {"terms": ["directory"], "relate": ["directory", "first", "kind", "second"]}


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


def relation(directory: str, kind: str, second: str) -> dict[str, object]:
    """The arguments of a relate of gate to the second term, of the kind given."""
    return {"directory": directory, "first": "gate", "kind": kind, "second": second}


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
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        call(2, "terms", {"directory": directory}),
        call(3, "relate", relation(directory, "part-of", "lane")),
        call(4, "about", {"directory": directory, "id": "gate"}),
        call(5, "about", {"directory": directory, "id": "lane"}),
        call(6, "relate", relation(directory, "owns", "lane")),
        call(7, "relate", {"directory": directory, "first": "gate", "kind": "part-of"}),
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def listing(record: Path) -> str:
    """What fgraph terms --format json prints before the session relates a term."""
    return fgraph(["terms", "--format", "json"], record).out


@pytest.fixture(scope="module")
def session(record: Path, listing: str) -> Outcome:
    assert listing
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


def document(session: Outcome, id_: Any) -> dict[str, Any]:
    """The JSON object the text of the reply under that id holds, or an empty one."""
    content = result(session, id_).get("content", [])
    return parsed(content[0].get("text", "")) if content else {}


def listed(session: Outcome, name: str) -> dict[str, Any]:
    """The tool of that name as tools/list gives it, or an empty one."""
    tools = result(session, 1).get("tools", [])
    return next((tool for tool in tools if tool.get("name") == name), {})


def test_terms_and_relate_are_listed_as_tools(session: Outcome) -> None:
    names = [tool.get("name") for tool in result(session, 1).get("tools", [])]
    assert {"terms", "relate"} <= set(names)


@pytest.mark.parametrize("name", list(REQUIRED))
def test_the_tool_requires_its_arguments(session: Outcome, name: str) -> None:
    assert listed(session, name).get("inputSchema", {}).get("required") == REQUIRED[name]


def test_terms_gives_what_fgraph_terms_prints_in_json(session: Outcome, listing: str) -> None:
    assert result(session, 2).get("content") == [{"type": "text", "text": listing}]


def test_relate_answers_with_the_line_of_the_command(session: Outcome) -> None:
    assert result(session, 3).get("content") == [{"type": "text", "text": RELATED}]


def test_the_relation_is_read_back_through_about_of_the_part(session: Outcome) -> None:
    assert document(session, 4).get("part_of") == ["lane"]


def test_the_relation_is_read_back_through_about_of_the_whole(session: Outcome) -> None:
    assert document(session, 5).get("parts") == ["gate"]


def test_a_relation_fgraph_refuses_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 6).get("isError") is True


def test_a_refused_relation_gives_the_one_line_of_the_refusal(
    session: Outcome, record: Path
) -> None:
    refusal = fgraph(["relate", "gate", "owns", "lane"], record).err.splitlines()[-1]
    assert result(session, 6).get("content") == [{"type": "text", "text": refusal}]


def test_relate_without_its_second_term_is_refused_naming_it(session: Outcome) -> None:
    assert result(session, 7).get("content") == [{"type": "text", "text": REFUSED_ARGUMENTS}]


def test_terms_exits_with_zero(record: Path) -> None:
    assert fgraph(["terms"], record).status == 0


def test_terms_names_the_first_term(record: Path) -> None:
    assert "gate" in fgraph(["terms"], record).out


def test_terms_names_the_second_term(record: Path) -> None:
    assert "lane" in fgraph(["terms"], record).out


def test_a_refused_relation_exits_with_two(record: Path) -> None:
    assert fgraph(["relate", "gate", "owns", "lane"], record).status == 2


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
