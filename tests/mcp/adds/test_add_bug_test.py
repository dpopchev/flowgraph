"""The test of a Bug through add_bug: its argv in place of steps, and steps no longer required."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.tools import Tool, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
TEST = "tests/x.py::test_y"


def tool(name: str) -> Tool[Any]:
    """The add tool of that name."""
    return next(each for each in ADD_TOOLS if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_a_bug_given_a_test_gives_test_in_place_of_steps() -> None:
    assert argv(
        "add_bug",
        title="a title",
        observed="it fails",
        expected="it holds",
        test=TEST,
        seen_on="fgraph 0.37.0",
    ) == [
        "add",
        "bug",
        "--observed=it fails",
        "--expected=it holds",
        f"--test={TEST}",
        "--seen-on=fgraph 0.37.0",
        "--",
        "a title",
    ]


def test_steps_are_not_required_by_add_bug() -> None:
    assert "steps" not in tool("add_bug").arguments.model_json_schema()["required"]
