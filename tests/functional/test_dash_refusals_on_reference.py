"""The seven kinds of a word a tool refuses for a leading dash, as docs/reference.md quotes them,
are the refusals the tools give, one call for each kind (U-0156)."""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import DASH_KINDS, DASH_REFUSED, Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
STORY = {"given": "g", "when": "w", "then": "t"}
# One call for each kind of word: its kind as the page quotes it, the tool and the arguments.
CALLS = [
    ("id", "show", {"id": "-x"}),
    ("name", "add_term", {"name": "-x", "means": "m"}),
    ("key", "config_set", {"key": "-x", "value": "v"}),
    ("value", "config_set", {"key": "development.gate", "value": "-x"}),
    ("title", "add_story", {"title": "-x", **STORY}),
    ("kind", "relate", {"first": "a", "kind": "-x", "second": "b"}),
    ("ref", "place", {"ref": "-x", "side": "project"}),
]


def tool(name: str) -> Tool[Any]:
    """The tool of that name."""
    return next(each for each in SERVED if each.name == name)


def refusal(name: str, arguments: dict[str, Any]) -> str:
    """The refusal the tool gives for the call, or none when the call is not refused."""
    try:
        command_of(tool(name), {"directory": "/src/project", **arguments})
    except ToolArgumentsError as error:
        return str(error)
    return ""


def quoted(kind: str) -> str:
    """The line of the page that quotes the refusal of a word of that kind, X for the word."""
    lines = REFERENCE.read_text(encoding="utf-8").splitlines()
    prefix = f"- refused: X is no {kind} of "
    return next((line[2:] for line in lines if line.startswith(prefix)), "")


def test_the_kinds_the_page_quotes_are_the_kinds_the_program_refuses() -> None:
    lines = REFERENCE.read_text(encoding="utf-8").splitlines()
    quoted_lines = sorted(line[2:] for line in lines if line.startswith("- refused: X is no "))
    refused = [
        DASH_REFUSED.format(word="X", what=what, noun=noun) for what, noun in DASH_KINDS.values()
    ]
    assert quoted_lines == sorted(refused)


@pytest.mark.parametrize(("kind", "name", "arguments"), CALLS, ids=[kind for kind, _, _ in CALLS])
def test_the_refusal_of_a_dash_is_the_line_the_page_quotes_for_its_kind(
    kind: str, name: str, arguments: dict[str, Any]
) -> None:
    assert refusal(name, arguments) == quoted(kind).replace("X", "-x")
