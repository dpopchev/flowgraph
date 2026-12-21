"""The adds of fgraph mcp: the argv of the command each call runs, and the arguments refused."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
GIVEN = {"given": "a state", "when": "an action", "then": "another"}


def tool(name: str) -> Tool[Any]:
    """The add tool of that name."""
    return next(each for each in ADD_TOOLS if each.name == name)


def argv(name: str, /, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_the_adds_are_the_eight_kinds_in_order() -> None:
    assert [each.name for each in ADD_TOOLS] == [
        "add_feature",
        "add_story",
        "add_upkeep",
        "add_bug",
        "add_spike",
        "add_risk",
        "add_task",
        "add_term",
    ]


def test_a_story_given_its_required_arguments_alone() -> None:
    assert argv("add_story", title="a title", **GIVEN) == [
        "add",
        "story",
        "--given=a state",
        "--when=an action",
        "--then=another",
        "--",
        "a title",
    ]


def test_an_upkeep_given_its_required_arguments_alone() -> None:
    assert argv("add_upkeep", title="a title", **GIVEN) == [
        "add",
        "upkeep",
        "--given=a state",
        "--when=an action",
        "--then=another",
        "--",
        "a title",
    ]


def test_a_bug_given_its_required_arguments_alone() -> None:
    assert argv(
        "add_bug",
        title="a title",
        observed="it fails",
        expected="it holds",
        steps="fgraph init",
        seen_on="fgraph 0.37.0",
    ) == [
        "add",
        "bug",
        "--observed=it fails",
        "--expected=it holds",
        "--steps=fgraph init",
        "--seen-on=fgraph 0.37.0",
        "--",
        "a title",
    ]


def test_a_spike_given_its_required_arguments_alone() -> None:
    assert argv("add_spike", title="a title", hypothesis="Can it be?") == [
        "add",
        "spike",
        "--hypothesis=Can it be?",
        "--",
        "a title",
    ]


def test_a_spike_given_options_and_a_measure_and_no_hypothesis() -> None:
    assert argv("add_spike", title="a title", option=["A", "B"], measure=["M"]) == [
        "add",
        "spike",
        "--option=A",
        "--option=B",
        "--measure=M",
        "--",
        "a title",
    ]


def test_a_feature_given_one_criterion() -> None:
    assert argv("add_feature", title="a title", criterion=["it runs"]) == [
        "add",
        "feature",
        "--criterion=it runs",
        "--",
        "a title",
    ]


def test_a_feature_of_two_criteria_gives_each_in_order() -> None:
    given = argv("add_feature", title="a title", criterion=["one", "two"])
    assert given[2:4] == ["--criterion=one", "--criterion=two"]


def test_a_feature_of_no_criterion_is_refused() -> None:
    message = "^the arguments of add_feature are refused: criterion: List should have at least 1"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("add_feature", title="a title", criterion=[])


def test_a_feature_about_a_term_and_with_a_description() -> None:
    given = argv("add_feature", title="t", criterion=["c"], description="free text", about=["gate"])
    assert given[3:6] == ["--description=free text", "--about=gate", "--"]


def test_a_story_given_every_relation_passes_each_as_its_option() -> None:
    given = argv(
        "add_story",
        title="a title",
        **GIVEN,
        description="free text",
        parent="F-0001",
        realizes="1",
        complexity="low",
        depends_on=["S-0001"],
        filed_during="S-0002",
        amends="S-0003",
        about=["gate"],
    )
    assert given[2:10] == [
        "--description=free text",
        "--parent=F-0001",
        "--realizes=1",
        "--complexity=low",
        "--depends-on=S-0001",
        "--filed-during=S-0002",
        "--amends=S-0003",
        "--about=gate",
    ]


def test_depends_on_is_given_once_per_value_in_its_order() -> None:
    given = argv(
        "add_bug",
        title="t",
        observed="o",
        expected="e",
        steps="s",
        seen_on="v",
        depends_on=["S-0002", "S-0001"],
    )
    assert given[2:4] == ["--depends-on=S-0002", "--depends-on=S-0001"]


def test_about_is_given_once_per_value_in_its_order() -> None:
    given = argv("add_spike", title="t", hypothesis="h", about=["gate", "lint"])
    assert given[2:4] == ["--about=gate", "--about=lint"]


def test_a_task_with_a_check() -> None:
    assert argv(
        "add_task", title="a title", parent="S-0001", output="changed: a.py", check="make test"
    ) == [
        "add",
        "task",
        "--parent=S-0001",
        "--output=changed: a.py",
        "--check=make test",
        "--",
        "a title",
    ]


def test_a_task_without_a_check() -> None:
    given = argv("add_task", title="a title", parent="S-0001", output="changed: a.py")
    assert given == ["add", "task", "--parent=S-0001", "--output=changed: a.py", "--", "a title"]


def test_a_task_with_a_guard_gives_a_bare_guard() -> None:
    given = argv("add_task", title="a title", parent="S-0001", output="changed: a.py", guard=True)
    assert given == [
        "add",
        "task",
        "--parent=S-0001",
        "--output=changed: a.py",
        "--guard",
        "--",
        "a title",
    ]


def test_a_task_with_no_guard_gives_no_guard() -> None:
    given = argv("add_task", title="a title", parent="S-0001", output="changed: a.py", guard=False)
    assert given == ["add", "task", "--parent=S-0001", "--output=changed: a.py", "--", "a title"]


def test_a_task_with_a_description() -> None:
    given = argv("add_task", title="t", parent="S-0001", output="o", description="free text")
    assert given[-3] == "--description=free text"


def test_a_term_runs_add_term_of_the_name_and_what_it_means() -> None:
    assert argv("add_term", name="gate", means="a check") == [
        "add",
        "term",
        "--means=a check",
        "--",
        "gate",
    ]


def test_a_title_that_starts_with_a_dash_is_refused() -> None:
    message = "^refused: -x is no title of an item: a title does not begin with a dash$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("add_story", title="-x", **GIVEN)


def test_a_story_with_no_given_is_refused() -> None:
    message = "^the arguments of add_story are refused: given: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("add_story", title="a title", when="an action", then="another")


def test_an_argument_no_add_takes_is_refused_as_an_extra_input() -> None:
    message = "^the arguments of add_story are refused: approved: Extra inputs are not permitted$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("add_story", title="a title", **GIVEN, approved=True)


@pytest.mark.parametrize("name", [each.name for each in ADD_TOOLS])
def test_every_add_holds_the_directory_in_its_required(name: str) -> None:
    assert "directory" in tool(name).arguments.model_json_schema()["required"]
