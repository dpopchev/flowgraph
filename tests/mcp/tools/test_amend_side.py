"""The side of a term through the tool amend: its argv, given as --side=process."""

from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import Tool, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"


def tool(name: str) -> Tool[Any]:
    """The planning tool of that name."""
    return next(each for each in PLANNING_TOOLS if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_an_amend_given_a_side_passes_it_to_the_command() -> None:
    assert argv("amend", id="sprint", side="process") == ["amend", "sprint", "--side=process"]


def test_an_amend_given_no_side_passes_none() -> None:
    assert argv("amend", id="sprint", means="a word") == ["amend", "sprint", "--means=a word"]
