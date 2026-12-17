"""The category of a term through the tools amend and terms: their argv, and their descriptions."""

from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.terms import TERM_TOOLS
from flowgraph.mcp.tools import Tool, command_of, tool_listed

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
WORDS = ("workflow", "activity", "actor", "relation")


def tool(name: str) -> Tool[Any]:
    """The planning or term tool of that name."""
    return next(each for each in (*PLANNING_TOOLS, *TERM_TOOLS) if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def described(name: str) -> str:
    """The description the tool lists for its argument category."""
    properties = tool_listed(tool(name))["inputSchema"]["properties"]
    return str(properties["category"]["description"])


def test_an_amend_given_a_category_passes_it_to_the_command() -> None:
    assert argv("amend", id="customer", category="actor") == [
        "amend",
        "customer",
        "--category=actor",
    ]


def test_an_amend_given_none_passes_it_to_take_the_category_back() -> None:
    assert argv("amend", id="customer", category="none") == [
        "amend",
        "customer",
        "--category=none",
    ]


def test_an_amend_given_no_category_passes_none_of_it() -> None:
    assert argv("amend", id="customer", means="a word") == ["amend", "customer", "--means=a word"]


def test_the_terms_given_a_category_list_that_category_alone() -> None:
    assert argv("terms", category="actor") == ["terms", "--format", "json", "--category=actor"]


def test_the_terms_given_a_category_and_names_keep_the_names_after_the_options() -> None:
    assert argv("terms", category="actor", names=["customer"]) == [
        "terms",
        "--format",
        "json",
        "--category=actor",
        "--",
        "customer",
    ]


def test_the_terms_given_no_category_run_as_before() -> None:
    assert argv("terms", names=["customer"]) == ["terms", "--format", "json", "--", "customer"]


@pytest.mark.parametrize("name", ["amend", "terms"])
def test_each_description_of_the_category_names_the_four_words(name: str) -> None:
    assert all(word in described(name) for word in WORDS)
