"""The held tracker keys of the record tools: config_set refuses the six tracker keys."""

import re
from pathlib import Path
from typing import Any

import pytest

from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of
from tests.functional.command import fgraph

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
TRACKER_HELD = (
    "tracker.name",
    "tracker.organization",
    "tracker.project",
    "tracker.area",
    "tracker.team",
    "tracker.iteration",
)


def config_set() -> Tool[Any]:
    """The record tool config_set."""
    return next(each for each in RECORD_TOOLS if each.name == "config_set")


def refusal(key: str) -> str:
    """The line the tool refuses a held key with, in the words of the other held keys."""
    return f"refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"


@pytest.mark.parametrize("key", TRACKER_HELD)
def test_a_config_set_of_a_tracker_key_is_refused_as_held(key: str) -> None:
    arguments = {"directory": DIRECTORY, "key": key, "value": "Contoso"}
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(refusal(key)) + "$"):
        command_of(config_set(), arguments)


def test_a_config_set_of_a_state_key_is_passed_on_to_the_command() -> None:
    arguments = {
        "directory": DIRECTORY,
        "key": "tracker.state-backlog-also",
        "value": "in-progress",
    }
    argv = command_of(config_set(), arguments).argv
    assert argv == ["config", "set", "--", "tracker.state-backlog-also", "in-progress"]


def test_the_command_line_still_sets_the_tracker_area(tmp_path: Path) -> None:
    said = fgraph(["config", "set", "tracker.area", "Platform"], tmp_path)
    assert said.status == 0
    config = (tmp_path / ".fgraph" / "config.toml").read_text(encoding="utf-8")
    assert 'area = "Platform"' in config


@pytest.mark.parametrize("key", ("tracker.token-file", "tracker.resolution-text"))
def test_a_config_set_of_token_file_or_resolution_text_is_still_refused(key: str) -> None:
    arguments = {"directory": DIRECTORY, "key": key, "value": "x"}
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(refusal(key)) + "$"):
        command_of(config_set(), arguments)
