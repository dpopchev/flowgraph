"""The planning moves of fgraph mcp: the argv of each call, and the arguments refused."""

from typing import Any

import pytest

from flowgraph.mcp.planning import PLANNING_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"


def tool(name: str) -> Tool[Any]:
    """The planning tool of that name."""
    return next(each for each in PLANNING_TOOLS if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_the_planning_tools_are_amend_remove_and_reorder() -> None:
    assert [each.name for each in PLANNING_TOOLS] == ["amend", "remove", "reorder"]


def test_an_amend_of_a_title_runs_amend_with_the_title() -> None:
    assert argv("amend", id="S-0001", title="a new title") == [
        "amend",
        "S-0001",
        "--title=a new title",
    ]


def test_an_amend_of_a_term_gives_its_means() -> None:
    assert argv("amend", id="widget", means="new") == ["amend", "widget", "--means=new"]


def test_an_amend_of_a_term_gives_its_name() -> None:
    assert argv("amend", id="widget", name="gadget") == ["amend", "widget", "--name=gadget"]


def test_the_description_of_amend_names_the_name_of_a_term() -> None:
    assert "the name of a term" in tool("amend").description


def test_the_description_of_amend_for_means_names_the_meaning_of_a_term() -> None:
    assert "the meaning of a term" in tool("amend").description


def test_an_amend_of_the_criteria_of_a_feature_gives_each_in_order() -> None:
    given = argv("amend", id="F-0001", criterion=["one", "two"])
    assert given == ["amend", "F-0001", "--criterion=one", "--criterion=two"]


def test_an_amend_of_depends_on_none_gives_none() -> None:
    assert argv("amend", id="S-0001", depends_on=["none"]) == [
        "amend",
        "S-0001",
        "--depends-on=none",
    ]


def test_an_amend_of_a_task_gives_its_output_and_its_check() -> None:
    given = argv("amend", id="T-0001", output="changed: a.py", check="make test")
    assert given == ["amend", "T-0001", "--output=changed: a.py", "--check=make test"]


def test_an_amend_of_the_steps_and_seen_on_of_a_bug_gives_both() -> None:
    given = argv("amend", id="B-0001", steps="run it", seen_on="fgraph 0.37.0")
    assert given == ["amend", "B-0001", "--steps=run it", "--seen-on=fgraph 0.37.0"]


def test_an_amend_with_its_deviation_gives_it() -> None:
    given = argv("amend", id="S-0001", title="t", deviation="why it changed")
    assert given[-1] == "--deviation=why it changed"


def test_an_amend_text_that_starts_with_a_dash_is_kept_as_the_value() -> None:
    assert argv("amend", id="S-0001", title="--x")[-1] == "--title=--x"


def test_an_amend_given_nothing_but_the_id_runs_amend_of_the_id() -> None:
    assert argv("amend", id="S-0001") == ["amend", "S-0001"]


def test_an_amend_about_two_terms_gives_each_in_order() -> None:
    given = argv("amend", id="S-0001", about=["gate", "lint"])
    assert given[2:] == ["--about=gate", "--about=lint"]


def test_a_remove_with_a_reason() -> None:
    assert argv("remove", id="B-0001", reason="not a bug") == [
        "remove",
        "B-0001",
        "--reason=not a bug",
    ]


def test_a_remove_superseded_by_an_id() -> None:
    assert argv("remove", id="B-0001", superseded_by="S-0002") == [
        "remove",
        "B-0001",
        "--superseded-by=S-0002",
    ]


def test_a_reorder_runs_reorder_of_the_id_before_another() -> None:
    assert argv("reorder", id="S-0002", before="S-0001") == [
        "reorder",
        "S-0002",
        "--before=S-0001",
    ]


def test_a_reorder_with_no_before_is_refused() -> None:
    message = "^the arguments of reorder are refused: before: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("reorder", id="S-0002")


@pytest.mark.parametrize("name", [each.name for each in PLANNING_TOOLS])
def test_every_planning_tool_holds_the_directory_and_the_id_in_its_required(name: str) -> None:
    assert tool(name).arguments.model_json_schema()["required"][:2] == ["directory", "id"]
