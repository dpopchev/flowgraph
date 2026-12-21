"""The record tool config_unset: the argv it runs, and the held keys and words it refuses."""

import re
from typing import Any

import pytest

from flowgraph.mcp.record import RECORD_TOOLS, HeldKey
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
HELD = "refused: {key} is the developer's to clear; run `fgraph config unset {key}` yourself"


def config_unset() -> Tool[Any]:
    """The record tool config_unset."""
    return next(each for each in RECORD_TOOLS if each.name == "config_unset")


def argv(key: str) -> list[str]:
    """The argv a call of config_unset of that key runs, in DIRECTORY."""
    return command_of(config_unset(), {"directory": DIRECTORY, "key": key}).argv


def test_a_config_unset_runs_config_unset_of_the_key() -> None:
    assert argv("status.backlog") == ["config", "unset", "--", "status.backlog"]


@pytest.mark.parametrize("key", [each.value for each in HeldKey])
def test_a_config_unset_of_a_held_key_is_refused(key: str) -> None:
    message = "^" + re.escape(HELD.format(key=key)) + "$"
    with pytest.raises(ToolArgumentsError, match=message):
        argv(key)


def test_a_config_unset_of_a_word_that_begins_with_a_dash_is_refused() -> None:
    line = "refused: -x is no key of the configuration: a key does not begin with a dash"
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(line) + "$"):
        argv("-x")


def test_a_config_unset_with_no_key_is_refused() -> None:
    message = "^the arguments of config_unset are refused: key: Field required$"
    with pytest.raises(ToolArgumentsError, match=message):
        command_of(config_unset(), {"directory": DIRECTORY})


def test_a_config_unset_of_a_state_key_runs_config_unset() -> None:
    assert argv("tracker.state-backlog") == ["config", "unset", "--", "tracker.state-backlog"]
