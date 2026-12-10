"""The tool remove takes the terms and files that keep the reason of a removal as a line."""

from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import command_of

pytestmark = pytest.mark.view


def argv(**arguments: Any) -> list[str]:
    """The argv a call of the tool remove with those arguments runs."""
    remove = next(each for each in PLANNING_TOOLS if each.name == "remove")
    return command_of(remove, {"directory": "/src/project", "id": "S-0001", **arguments}).argv


def test_a_remove_given_a_term_and_a_file_runs_remove_with_both_options() -> None:
    assert argv(reason="r", about=["gate"], governs=["src/a.py"]) == [
        "remove",
        "S-0001",
        "--reason=r",
        "--about=gate",
        "--governs=src/a.py",
    ]


def test_a_remove_given_neither_runs_remove_with_the_reason_alone() -> None:
    assert argv(reason="r") == ["remove", "S-0001", "--reason=r"]
