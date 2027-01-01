"""The record tools of fgraph mcp: the argv each call runs, and the arguments refused."""

import re
from pathlib import Path
from typing import Any

import pytest

from flowgraph.mcp.record import RECORD_TOOLS, HeldKey
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of
from tests.functional.test_release_approver import HELD, last_line, ready, run

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"


def tool(name: str) -> Tool[Any]:
    """The record tool of that name."""
    return next(each for each in RECORD_TOOLS if each.name == name)


def argv(name: str, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


def test_the_record_tools_are_release_goal_config_show_config_set_and_config_unset() -> None:
    assert [each.name for each in RECORD_TOOLS] == [
        "release",
        "goal",
        "config_show",
        "config_set",
        "config_unset",
    ]


def test_a_release_runs_release() -> None:
    assert argv("release") == ["release"]


def test_a_release_of_a_version_gives_it() -> None:
    assert argv("release", version="v1.0.0") == ["release", "--version=v1.0.0"]


@pytest.mark.parametrize("flag", ["yes", "patch", "minor"])
def test_a_release_of_a_bump_gives_the_flag(flag: str) -> None:
    assert argv("release", **{flag: True}) == ["release", f"--{flag}"]


def test_a_goal_runs_goal_of_the_id() -> None:
    assert argv("goal", id=["F-0001"]) == ["goal", "F-0001"]


def test_a_goal_bound_to_hours_gives_them() -> None:
    assert argv("goal", id=["F-0001"], hours="4") == ["goal", "F-0001", "--hours=4"]


def test_a_goal_with_no_id_is_refused() -> None:
    message = "^the arguments of goal are refused: id: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("goal")


def test_a_config_show_runs_config_show() -> None:
    assert argv("config_show") == ["config", "show"]


def test_a_config_set_runs_config_set_of_the_key_and_value() -> None:
    assert argv("config_set", key="status.backlog", value="3") == [
        "config",
        "set",
        "--",
        "status.backlog",
        "3",
    ]


@pytest.mark.parametrize(
    "key",
    [
        "development.approver",
        "development.gate",
        "delivery.push",
        "delivery.bump",
        "delivery.install",
        "development.lint",
        "tracker.token-file",
        "tracker.resolution-text",
        "delivery.main",
        "delivery.approver",
        "tracker.approver",
    ],
)
def test_a_config_set_of_a_held_key_is_refused(key: str) -> None:
    line = f"refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"
    message = "^" + re.escape(line) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_set", key=key, value="x")


def test_a_config_set_of_delivery_install_at_is_refused_naming_the_key() -> None:
    line = "refused: delivery.install_at is the developer's to set; "
    line += "run `fgraph config set delivery.install_at VALUE` yourself"
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(line) + "$"):
        argv("config_set", key="delivery.install_at", value="release")


def test_a_config_set_of_development_parallel_runs_config_set() -> None:
    assert argv("config_set", key="development.parallel", value="3") == [
        "config",
        "set",
        "--",
        "development.parallel",
        "3",
    ]


def test_the_held_keys_are_those_of_development_delivery_and_tracker_then_main_then_approver() -> (
    None
):
    assert [key.value for key in HeldKey] == [
        "development.approver",
        "development.gate",
        "delivery.push",
        "delivery.bump",
        "delivery.install",
        "development.lint",
        "tracker.token-file",
        "tracker.resolution-text",
        "tracker.name",
        "tracker.organization",
        "tracker.project",
        "tracker.area",
        "tracker.team",
        "tracker.iteration",
        "development.enabled",
        "development.merge",
        "delivery.tag",
        "delivery.install_at",
        "development.mode",
        "git.commit",
        "about.exclude",
        "delivery.main",
        "delivery.approver",
        "tracker.approver",
    ]


def test_a_config_set_with_no_value_is_refused() -> None:
    message = "^the arguments of config_set are refused: value: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_set", key="status.backlog")


def test_a_release_that_tags_under_the_developer_is_a_tool_error_naming_the_command_line(
    tmp_path: Path,
) -> None:
    repo = ready(tmp_path, 'approver = "developer"\n')
    assert last_line(run(repo, *argv("release", yes=True))[0]) == HELD


def test_a_release_given_the_approval_is_refused() -> None:
    message = "^the arguments of release are refused: approved: Extra inputs are not permitted$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("release", approved=True)
