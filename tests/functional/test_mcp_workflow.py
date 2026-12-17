"""The workflow of docs/reference.md (S-0346): its commands run as written there print what it
shows, and the tool about of `fgraph mcp` answers the activities in order, with no new argument.

Run end to end in process on a record in a temporary directory, each command of the page a minute
after the one before, from the day the page shows.
"""

import json
import shlex
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.functional import command
from tests.functional.page_commands import Block, Command, blocks, commands

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
DAY = datetime(2026, 12, 17, tzinfo=UTC)
ABOUT = "fgraph about order-to-cash"
DIAGRAM = "fgraph terms order-to-cash --format mermaid"


def page() -> list[Block]:
    """The fenced blocks of the reference, in order."""
    return blocks(REFERENCE.read_text(encoding="utf-8"))


def workflow() -> list[Command]:
    """The commands of the sh block of the reference that ends in the about of the workflow."""
    found = [commands(each.lines) for each in page() if each.fence == "sh"]
    return next(each for each in found if each and each[-1].line == ABOUT)


def drawn() -> tuple[str, ...]:
    """The lines of the Mermaid block of the reference that draws the workflow."""
    return next(
        each.lines
        for each in page()
        if each.fence == "mermaid" and any("t_order_to_cash" in line for line in each.lines)
    )


def ran(directory: Path, lines: list[str]) -> list[command.Outcome]:
    """The outcome of each line run as fgraph in the directory, a minute after the one before."""
    return [
        command.fgraph(shlex.split(line)[1:], directory, DAY + timedelta(minutes=minute))
        for minute, line in enumerate(lines)
    ]


@pytest.fixture
def recorded(tmp_path: Path) -> Path:
    """The record the commands of the reference leave, every command but the about run."""
    ran(tmp_path, [each.line for each in workflow()[:-1]])
    return tmp_path


def test_every_command_of_the_reference_exits_0(tmp_path: Path) -> None:
    outcomes = ran(tmp_path, [each.line for each in workflow()])
    assert [each.status for each in outcomes] == [0] * len(outcomes)


def test_the_about_of_the_reference_prints_what_it_shows(recorded: Path) -> None:
    printed = command.fgraph(shlex.split(ABOUT)[1:], recorded, DAY).out
    assert tuple(printed.splitlines()) == workflow()[-1].printed


def test_the_diagram_of_the_reference_is_what_fgraph_terms_draws(recorded: Path) -> None:
    printed = command.fgraph(shlex.split(DIAGRAM)[1:], recorded, DAY).out
    assert tuple(printed.splitlines()) == drawn()


def test_a_relation_renamed_to_followed_by_is_read_as_the_order(recorded: Path) -> None:
    ran(
        recorded,
        [
            "fgraph amend followed-by --name next",
            "fgraph amend next --name followed-by",
        ],
    )
    printed = command.fgraph(shlex.split(ABOUT)[1:], recorded, DAY).out
    assert tuple(printed.splitlines()) == workflow()[-1].printed


def test_a_relation_named_otherwise_is_read_as_no_order(recorded: Path) -> None:
    ran(recorded, ["fgraph amend followed-by --name next"])
    printed = command.fgraph(shlex.split(ABOUT)[1:], recorded, DAY).out
    assert "then" not in printed


def about(directory: Path) -> dict[str, Any]:
    """The JSON the tool about answers for order-to-cash in one session."""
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
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "about",
                "arguments": {"directory": str(directory), "id": "order-to-cash"},
            },
        },
    ]
    done = command.mcp_session("".join(json.dumps(each) + "\n" for each in sent), directory)
    replies = {json.loads(line).get("id"): json.loads(line) for line in done.out.splitlines()}
    return json.loads(replies[1]["result"]["content"][0]["text"])


def test_the_tool_about_answers_the_activities_of_a_workflow_in_order(recorded: Path) -> None:
    assert about(recorded)["activities"] == [
        {"name": "place-order", "actors": ["customer"], "then": ["pay-order"], "back_to": []},
        {"name": "pay-order", "actors": ["customer"], "then": ["ship-order"], "back_to": []},
        {"name": "ship-order", "actors": ["warehouse"], "then": [], "back_to": []},
    ]
