"""The tool terms with names: the argv it builds for the names given, and the names it refuses."""

from typing import Any

import pytest

from flowgraph.mcp.terms import TERM_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"


def tool(name: str) -> Tool[Any]:
    """The term tool of that name."""
    return next(each for each in TERM_TOOLS if each.name == name)


def argv(name: str, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_terms_with_names_runs_terms_in_json_for_them() -> None:
    assert argv("terms", names=["gate", "lane"]) == [
        "terms",
        "--format",
        "json",
        "--",
        "gate",
        "lane",
    ]


def test_terms_with_no_names_runs_terms_in_json_as_before() -> None:
    assert argv("terms", names=[]) == ["terms", "--format", "json"]


def test_a_name_that_starts_with_a_dash_is_refused() -> None:
    message = "^refused: --format is no name of a term: a name does not begin with a dash$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("terms", names=["--format"])


def test_the_description_of_terms_says_it_takes_names() -> None:
    assert "names" in tool("terms").description
