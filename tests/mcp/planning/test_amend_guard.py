"""The guard of a Task through amend: a true guard is the bare option, a false one none."""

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


def test_an_amend_with_a_true_guard_gives_the_bare_guard() -> None:
    assert argv("amend", id="T-0001", guard=True) == ["amend", "T-0001", "--guard"]


def test_an_amend_with_a_false_guard_gives_no_guard_option() -> None:
    assert argv("amend", id="T-0001", guard=False) == ["amend", "T-0001"]
