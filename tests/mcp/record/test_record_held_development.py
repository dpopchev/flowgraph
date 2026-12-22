"""The record tools config_set and config_unset refuse the keys of landing and release."""

import re
from typing import Any

import pytest

from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
HELD_SET = "refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"
HELD_UNSET = "refused: {key} is the developer's to clear; run `fgraph config unset {key}` yourself"
LANDING_KEYS = ["development.enabled", "development.merge", "delivery.tag", "delivery.install_at"]
MODE_OR_COMMIT_KEYS = ["development.mode", "git.commit"]


def tool(name: str) -> Tool[Any]:
    """The record tool of that name."""
    return next(each for each in RECORD_TOOLS if each.name == name)


def argv(name: str, **arguments: Any) -> list[str]:
    """The argv a call of the tool with those arguments runs, in DIRECTORY."""
    return command_of(tool(name), {"directory": DIRECTORY, **arguments}).argv


@pytest.mark.parametrize("key", LANDING_KEYS)
def test_a_config_set_of_a_landing_key_is_refused(key: str) -> None:
    message = "^" + re.escape(HELD_SET.format(key=key)) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_set", key=key, value="x")


@pytest.mark.parametrize("key", LANDING_KEYS)
def test_a_config_unset_of_a_landing_key_is_refused(key: str) -> None:
    message = "^" + re.escape(HELD_UNSET.format(key=key)) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_unset", key=key)


@pytest.mark.parametrize("key", MODE_OR_COMMIT_KEYS)
def test_a_config_set_of_mode_or_commit_is_refused(key: str) -> None:
    message = "^" + re.escape(HELD_SET.format(key=key)) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_set", key=key, value="x")


@pytest.mark.parametrize("key", MODE_OR_COMMIT_KEYS)
def test_a_config_unset_of_mode_or_commit_is_refused(key: str) -> None:
    message = "^" + re.escape(HELD_UNSET.format(key=key)) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv("config_unset", key=key)


def test_a_config_set_of_development_parallel_runs_config_set() -> None:
    assert argv("config_set", key="development.parallel", value="3") == [
        "config",
        "set",
        "--",
        "development.parallel",
        "3",
    ]


def test_a_config_set_of_status_backlog_runs_config_set() -> None:
    assert argv("config_set", key="status.backlog", value="3") == [
        "config",
        "set",
        "--",
        "status.backlog",
        "3",
    ]
