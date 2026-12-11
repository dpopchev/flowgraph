"""No tool listed by tools/list holds additionalProperties, at any level of its input schema."""

from typing import Any

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed

pytestmark = pytest.mark.view


def _holders(schema: Any, path: str = "") -> list[str]:
    """The paths of every object of the schema that holds the key additionalProperties."""
    if isinstance(schema, list):
        return [
            found
            for index, item in enumerate(schema)
            for found in _holders(item, f"{path}/{index}")
        ]
    if not isinstance(schema, dict):
        return []
    here = [path] if "additionalProperties" in schema else []
    return here + [
        found for key, value in schema.items() for found in _holders(value, f"{path}/{key}")
    ]


def test_no_listed_schema_holds_additional_properties() -> None:
    assert [
        found for tool in SERVED for found in _holders(tool_listed(tool)["inputSchema"], tool.name)
    ] == []
