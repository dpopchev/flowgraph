"""The tool add_risk of fgraph mcp: the argv of fgraph add risk and the arguments it refuses."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of, tool_listed

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
GIVEN = {"title": "The push is refused", "trigger": "land exits 1", "impact": "main lags"}


def tool() -> Tool[Any]:
    """The tool add_risk."""
    return next(each for each in ADD_TOOLS if each.name == "add_risk")


def argv(**arguments: Any) -> list[str]:
    """The argv a call of add_risk with those arguments runs, in DIRECTORY."""
    return command_of(tool(), {"directory": DIRECTORY, **GIVEN, **arguments}).argv


def test_a_risk_given_its_required_arguments_alone() -> None:
    assert argv() == [
        "add",
        "risk",
        "--trigger=land exits 1",
        "--impact=main lags",
        "--",
        "The push is refused",
    ]


def test_a_risk_given_every_option_passes_each_as_its_option() -> None:
    assert argv(
        response="read it",
        parent="F-0001",
        complexity="low",
        depends_on=["S-0001", "B-0002"],
        filed_during="S-0003",
        about=["gate"],
        description="free text",
    ) == [
        "add",
        "risk",
        "--trigger=land exits 1",
        "--impact=main lags",
        "--response=read it",
        "--parent=F-0001",
        "--complexity=low",
        "--depends-on=S-0001",
        "--depends-on=B-0002",
        "--filed-during=S-0003",
        "--about=gate",
        "--description=free text",
        "--",
        "The push is refused",
    ]


@pytest.mark.parametrize("name", ["trigger", "impact", "title"])
def test_a_risk_with_no_required_argument_is_refused_naming_it(name: str) -> None:
    given = {key: value for key, value in GIVEN.items() if key != name}
    with pytest.raises(ToolArgumentsError, match=f"add_risk are refused: {name}"):
        command_of(tool(), {"directory": DIRECTORY, **given})


@pytest.mark.parametrize("name", ["realizes", "amends", "external_name"])
def test_an_argument_the_command_does_not_take_is_refused(name: str) -> None:
    with pytest.raises(ToolArgumentsError, match=f"add_risk are refused: {name}"):
        command_of(tool(), {"directory": DIRECTORY, **GIVEN, name: "1"})


def test_the_tool_lists_the_trigger_and_the_impact_as_required() -> None:
    required = tool_listed(tool())["inputSchema"]["required"]
    assert sorted(required) == ["directory", "impact", "title", "trigger"]
