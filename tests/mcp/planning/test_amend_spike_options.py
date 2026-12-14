"""The options of a Spike through amend: its argv, and a run of it on a Spike of yes or no."""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import Tool, command_of
from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
GIVEN = {"id": "Q-0001", "option": ["A", "B"], "measure": ["M"]}


def tool(name: str) -> Tool[Any]:
    """The planning tool of that name."""
    return next(each for each in PLANNING_TOOLS if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_an_amend_of_options_and_a_measure_gives_them() -> None:
    assert argv("amend", **GIVEN) == ["amend", "Q-0001", "--option=A", "--option=B", "--measure=M"]


@pytest.mark.functional
def test_a_run_of_it_on_a_spike_of_yes_or_no_states_it_as_options(tmp_path: Path) -> None:
    runs(
        tmp_path,
        [
            "add",
            "spike",
            "a spike",
            "--hypothesis",
            "Can it?",
            "--description",
            "falsified by: x\nbudget: one run",
        ],
    )
    amended = fgraph(argv("amend", **GIVEN), tmp_path)
    shown = fgraph(["show", "Q-0001"], tmp_path).out
    assert (amended.status, "  option 2     B" in shown, "  measure 1    M" in shown) == (
        0,
        True,
        True,
    )
