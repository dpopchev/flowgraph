"""The title of add_task is described by the rule of a Task title; the other adds keep theirs."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.tools import Tool, tool_listed

pytestmark = pytest.mark.view


def title_of(name: str) -> str:
    """The description the listed tool of that name gives its argument title."""
    chosen: Tool[Any] = next(each for each in ADD_TOOLS if each.name == name)
    return str(tool_listed(chosen)["inputSchema"]["properties"]["title"]["description"])


def test_the_title_of_add_task_is_an_action_verb_and_its_work_object() -> None:
    rule = "an action verb and its work object, with no arrow or target state"
    assert title_of("add_task") == rule


def test_the_title_of_add_story_keeps_what_is_true_once_done() -> None:
    assert title_of("add_story") == "what is true once done"
