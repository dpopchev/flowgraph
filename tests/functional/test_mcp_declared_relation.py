"""The tools relate, terms, about and show of `fgraph mcp` write and read a declared relation as
their commands do (S-0345); fgraph mcp has no tool graph.

Run end to end in process, `fgraph mcp`, on the files of a record in a temporary directory.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from flowgraph.mcp.terms import TERM_TOOLS
from flowgraph.mcp.tools import tool_listed
from tests.functional import command

pytestmark = pytest.mark.functional

RECORD = (
    ("add", "term", "order", "--means", "a purchase"),
    ("add", "term", "customer", "--means", "the one who buys"),
    ("add", "term", "paid-by", "--means", "the one who pays for it"),
    ("amend", "paid-by", "--category", "relation"),
)
TRIPLE = {"from": "order", "relation": "paid-by", "to": "customer"}
CALLS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("relate", {"first": "order", "kind": "paid-by", "second": "customer"}),
    ("terms", {"names": ["order"]}),
    ("about", {"id": "customer"}),
    ("show", {"id": "paid-by"}),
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
    for id_, (name, arguments) in enumerate(CALLS, 1):
        params = {"name": name, "arguments": {"directory": str(directory), **arguments}}
        sent.append({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})
    done = command.mcp_session("".join(json.dumps(each) + "\n" for each in sent), directory)
    return {json.loads(line).get("id"): json.loads(line) for line in done.out.splitlines()}


def text_of(reply: dict[str, Any]) -> str:
    """The text of the first content of the reply to a call."""
    return str(reply["result"]["content"][0]["text"])


@pytest.fixture
def replies(tmp_path: Path) -> dict[Any, dict[str, Any]]:
    """The replies of the session on the record of RECORD."""
    command.runs(tmp_path, *RECORD)
    return served(tmp_path)


def test_relate_writes_the_declared_relation(replies: dict[Any, dict[str, Any]]) -> None:
    assert text_of(replies[1]) == "related order paid-by customer\n"


def test_terms_holds_it_on_the_term_it_starts_from(replies: dict[Any, dict[str, Any]]) -> None:
    assert json.loads(text_of(replies[2]))[0]["relations"] == [TRIPLE]


def test_about_holds_it_on_the_term_it_ends_on(replies: dict[Any, dict[str, Any]]) -> None:
    assert json.loads(text_of(replies[3]))["relations"] == [TRIPLE]


def test_show_holds_it_on_the_term_that_names_it(replies: dict[Any, dict[str, Any]]) -> None:
    assert json.loads(text_of(replies[4]))["relations"] == [TRIPLE]


@pytest.mark.parametrize(
    ("name", "said"),
    [("relate", "a term of the category relation"), ("terms", "relations")],
)
def test_the_description_of_the_tool_names_it(name: str, said: str) -> None:
    listed = tool_listed(next(each for each in TERM_TOOLS if each.name == name))
    assert said in json.dumps(listed)
