"""The terms of fgraph mcp: the argv of the command each call runs, and the arguments refused."""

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


def test_the_term_tools_are_terms_and_relate() -> None:
    assert [each.name for each in TERM_TOOLS] == ["terms", "relate"]


def test_terms_runs_terms_in_json() -> None:
    assert argv("terms") == ["terms", "--format", "json"]


def test_terms_takes_the_directory_the_names_and_the_category() -> None:
    assert list(tool("terms").arguments.model_fields) == ["directory", "names", "category"]


def test_terms_given_an_id_is_refused() -> None:
    message = "^the arguments of terms are refused: id: Extra inputs are not permitted$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("terms", id="gate")


def test_relate_runs_relate_of_the_two_terms_and_the_kind() -> None:
    assert argv("relate", first="gate", kind="part-of", second="lane") == [
        "relate",
        "--",
        "gate",
        "part-of",
        "lane",
    ]


def test_relate_with_remove_runs_relate_with_remove() -> None:
    assert argv("relate", first="gate", kind="part-of", second="lane", remove=True) == [
        "relate",
        "--remove",
        "--",
        "gate",
        "part-of",
        "lane",
    ]


def test_relate_with_no_second_term_is_refused() -> None:
    message = "^the arguments of relate are refused: second: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("relate", first="gate", kind="part-of")


def test_a_kind_that_is_none_is_passed_on_as_given() -> None:
    assert argv("relate", first="gate", kind="owns", second="lane") == [
        "relate",
        "--",
        "gate",
        "owns",
        "lane",
    ]
