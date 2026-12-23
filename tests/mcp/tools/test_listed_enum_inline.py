"""The schema of an Enum is written where its argument is listed, as that of a Literal is.

A reference to a definition would grow each tool by the definition and the docstring of the Enum,
so the listed tools would pass their ceiling (B-0154#2); inline, they are the same text as with a
Literal of the same words.
"""

import json
from enum import StrEnum
from typing import Any, Literal

import pytest
from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments, tool_listed

pytestmark = pytest.mark.view


class Hue(StrEnum):
    """How a lamp is lit, in words only a docstring would list."""

    RED = "red"
    BLUE = "blue"


class LampArguments(ToolArguments):
    """The arguments of a lamp, its hues typed by an Enum."""

    hue: Hue = Field(description="its hue")
    shade: Hue | None = Field(default=None, description="its shade")
    hues: list[Hue] = Field(default_factory=list)


class LiteralLampArguments(ToolArguments):
    """The arguments of a lamp, its hues typed by a Literal."""

    hue: Literal["red", "blue"] = Field(description="its hue")
    shade: Literal["red", "blue"] | None = Field(default=None, description="its shade")
    hues: list[Literal["red", "blue"]] = Field(default_factory=list)


def listed(arguments: type[ToolArguments]) -> dict[str, Any]:
    """The tool of a lamp as tools/list gives it."""
    return tool_listed(Tool("lamp", "Light a lamp", arguments, lambda given: ["lamp"]))


def test_a_tool_with_an_enum_lists_no_reference_and_no_definition() -> None:
    text = json.dumps(listed(LampArguments))
    assert ("$ref" in text, "$defs" in text, "docstring" in text) == (False, False, False)


def test_a_tool_with_an_enum_is_listed_as_the_same_text_as_with_a_literal() -> None:
    enum = json.dumps(listed(LampArguments), separators=(",", ":"))
    literal = json.dumps(listed(LiteralLampArguments), separators=(",", ":"))
    assert enum == literal
