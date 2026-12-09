"""The criterion of S-0225 on the tool: an agent asks terms for two named terms and gets their JSON.

Run end to end in process, `fgraph mcp`, given on its stdin the messages of an agent session
on a record holding three terms. Each answer is set against what `fgraph terms --format json`
prints on the same record.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "lane", "--means", "one work item in its own worktree"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("add", "term", "churn", "--means", "a customer who left"),
)
NAMED = ["lane", "gate"]


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    for argv in SCRIPT:
        assert fgraph([*argv], path).status == 0
    return path


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool terms, with the id and the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "terms", "arguments": arguments},
    }


def messages(directory: str) -> str:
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
        call(2, {"directory": directory, "names": NAMED}),
        call(3, {"directory": directory, "names": ["gate", "nope"]}),
        call(4, {"directory": directory}),
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(record: Path) -> Outcome:
    return mcp_session(messages(str(record)), record)


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def reply(session: Outcome, id_: int) -> dict[str, Any]:
    """The reply the server sent under that id, or an empty one."""
    replies = {message.get("id"): message for message in map(parsed, session.out.splitlines())}
    return replies.get(id_, {})


def text(session: Outcome, id_: int) -> str:
    """The text the tool call under that id answered with, or an empty one."""
    content = reply(session, id_).get("result", {}).get("content", [])
    return content[0].get("text", "") if content else ""


def test_terms_with_names_answers_what_fgraph_terms_json_prints_for_them(
    record: Path, session: Outcome
) -> None:
    assert text(session, 2) == fgraph(["terms", "--format", "json", *NAMED], record).out


def test_terms_without_names_answers_the_whole_list(record: Path, session: Outcome) -> None:
    assert text(session, 4) == fgraph(["terms", "--format", "json"], record).out


def test_a_name_that_is_no_term_is_a_tool_error_naming_it(session: Outcome) -> None:
    refused = reply(session, 3).get("result", {})
    assert (refused.get("isError"), "nope" in text(session, 3)) == (True, True)
