"""The test of a Bug through amend: its argv, given as --test=PATH::NAME."""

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


def test_an_amend_of_a_test_gives_the_test() -> None:
    assert argv("amend", id="B-0001", test="tests/x.py::test_y") == [
        "amend",
        "B-0001",
        "--test=tests/x.py::test_y",
    ]
