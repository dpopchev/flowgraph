"""The tool place of fgraph mcp: the argv each call runs, and the arguments refused."""

from typing import Any

import pytest

from flowgraph.mcp.moves import MOVE_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
REFUSED_REF = "refused: -x is no ref of a line: a ref does not begin with a dash"


def place() -> Tool[Any]:
    """The move place."""
    return next(each for each in MOVE_TOOLS if each.name == "place")


def argv(**arguments: Any) -> list[str]:
    """The argv a call of place with those arguments runs, in DIRECTORY."""
    return command_of(place(), {"directory": DIRECTORY, **arguments}).argv


def test_a_place_of_project_runs_place_with_the_side_and_the_ref() -> None:
    assert argv(ref="S-0001#1", side="project") == ["place", "--side=project", "S-0001#1"]


def test_a_place_of_process_runs_place_with_the_side_and_the_ref() -> None:
    assert argv(ref="S-0001#2", side="process") == ["place", "--side=process", "S-0001#2"]


def test_a_ref_that_begins_with_a_dash_is_refused() -> None:
    with pytest.raises(ToolArgumentsError, match="^" + REFUSED_REF + "$"):
        argv(ref="-x", side="project")


def test_a_side_that_is_neither_project_nor_process_is_refused_by_the_arguments() -> None:
    with pytest.raises(ToolArgumentsError, match=r"^the arguments of place are refused: side:"):
        argv(ref="S-0001#1", side="middle")


def test_a_place_requires_the_directory_the_ref_and_the_side() -> None:
    assert sorted(place().arguments.model_json_schema()["required"]) == [
        "directory",
        "ref",
        "side",
    ]
