"""The tool amend rewrites the parts of a Risk its command takes: trigger, impact and response."""

from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import command_of, tool_listed

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
AMEND = next(each for each in PLANNING_TOOLS if each.name == "amend")


def argv(**arguments: Any) -> list[str]:
    """The argv a call of amend with those arguments runs, in DIRECTORY."""
    return command_of(AMEND, {"directory": DIRECTORY, **arguments}).argv


def test_amend_gives_each_part_of_a_risk_to_its_option() -> None:
    assert argv(id="R-0001", trigger="a", impact="b", response="c") == [
        "amend",
        "R-0001",
        "--trigger=a",
        "--impact=b",
        "--response=c",
    ]


def test_amend_gives_a_blank_response_as_it_is_to_clear_it() -> None:
    assert argv(id="R-0001", response="") == ["amend", "R-0001", "--response="]


def test_the_listing_of_amend_holds_the_three_parts_of_a_risk_as_optional() -> None:
    schema = tool_listed(AMEND)["inputSchema"]
    assert all(part in schema["properties"] for part in ("trigger", "impact", "response"))
    assert not {"trigger", "impact", "response"} & set(schema["required"])
