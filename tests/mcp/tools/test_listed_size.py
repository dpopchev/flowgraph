"""The tools array of tools/list stays short: its compact JSON is pinned by a ceiling."""

import json

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed

pytestmark = pytest.mark.view

CEILING = 28400


def test_the_compact_tools_array_is_within_its_ceiling() -> None:
    listed = json.dumps([tool_listed(tool) for tool in SERVED], separators=(",", ":"))
    assert len(listed) <= CEILING
