"""The tools array of tools/list stays short: its compact JSON is pinned by a ceiling."""

import json

import pytest

from flowgraph.mcp.protocol import INSTRUCTIONS
from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed

pytestmark = pytest.mark.view

CEILING = 18697  # 18649 of S-0230 and the 48 characters of the phrase of steps, B-0143


def test_the_compact_tools_array_is_within_its_ceiling() -> None:
    listed = json.dumps([tool_listed(tool) for tool in SERVED], separators=(",", ":"))
    assert len(listed) <= CEILING


def test_no_directory_argument_carries_a_description() -> None:
    described = [
        tool.name
        for tool in SERVED
        if "description" in tool_listed(tool)["inputSchema"]["properties"]["directory"]
    ]
    assert described == []


def test_the_instructions_say_once_the_directory_every_tool_takes() -> None:
    assert ("directory" in INSTRUCTIONS, ". " not in INSTRUCTIONS) == (True, True)


def test_the_compact_tools_array_is_900_characters_shorter_than_before() -> None:
    listed = json.dumps([tool_listed(tool) for tool in SERVED], separators=(",", ":"))
    assert len(listed) <= 17792
