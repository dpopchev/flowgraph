"""The invariants and cases of add_story, add_upkeep and amend: one --invariant or --case each."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import Tool, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
GIVEN = {"given": "a state", "when": "an action"}
INVARIANTS = ["an invariant", "another invariant"]
CASES = ["an input=>an output", "a second=>one"]


def tool(tools: tuple[Tool[Any], ...], name: str) -> Tool[Any]:
    """The tool of that name among those tools."""
    return next(each for each in tools if each.name == name)


def argv(tools: tuple[Tool[Any], ...], name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(tools, name), {"directory": DIRECTORY, **arguments}).argv


def test_a_story_given_invariants_runs_one_invariant_option_per_invariant() -> None:
    assert argv(ADD_TOOLS, "add_story", title="a title", invariant=INVARIANTS, **GIVEN) == [
        "add",
        "story",
        "--given=a state",
        "--when=an action",
        "--invariant=an invariant",
        "--invariant=another invariant",
        "--",
        "a title",
    ]


def test_a_story_given_cases_runs_one_case_option_per_case() -> None:
    assert argv(ADD_TOOLS, "add_story", title="a title", case=CASES, **GIVEN) == [
        "add",
        "story",
        "--given=a state",
        "--when=an action",
        "--case=an input=>an output",
        "--case=a second=>one",
        "--",
        "a title",
    ]


def test_an_upkeep_given_cases_runs_one_case_option_per_case() -> None:
    assert argv(ADD_TOOLS, "add_upkeep", title="a title", case=CASES, **GIVEN) == [
        "add",
        "upkeep",
        "--given=a state",
        "--when=an action",
        "--case=an input=>an output",
        "--case=a second=>one",
        "--",
        "a title",
    ]


def test_a_story_given_no_then_runs_no_then_option() -> None:
    assert not any(
        each.startswith("--then") for each in argv(ADD_TOOLS, "add_story", title="a title", **GIVEN)
    )


def test_an_amend_given_invariants_runs_one_invariant_option_per_invariant() -> None:
    assert argv(PLANNING_TOOLS, "amend", id="S-0001", invariant=INVARIANTS) == [
        "amend",
        "S-0001",
        "--invariant=an invariant",
        "--invariant=another invariant",
    ]


def test_an_amend_given_cases_runs_one_case_option_per_case() -> None:
    assert argv(PLANNING_TOOLS, "amend", id="S-0001", case=CASES) == [
        "amend",
        "S-0001",
        "--case=an input=>an output",
        "--case=a second=>one",
    ]
