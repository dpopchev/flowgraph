"""A tool refuses a value that begins with a dash where its command reads a positional word."""

from typing import Any

import pytest

from flowgraph.mcp.adds import ADD_TOOLS
from flowgraph.mcp.moves import MOVE_TOOLS
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.terms import TERM_TOOLS
from flowgraph.mcp.tools import Tool, ToolArgumentsError, command_of
from flowgraph.mcp.tracker import TRACKER_PULL

pytestmark = pytest.mark.model

ALL = (*READ_TOOLS, *MOVE_TOOLS, *ADD_TOOLS, *RECORD_TOOLS, *TERM_TOOLS, TRACKER_PULL)
LINE = "^refused: {value} is no {what}: {noun} does not begin with a dash$"
STORY = {"given": "g", "when": "w", "then": "t"}


def tool(name: str) -> Tool[Any]:
    """The tool of that name."""
    return next(each for each in ALL if each.name == name)


def refusal(name: str, value: str, what: str, noun: str, /, **arguments: Any) -> None:
    """Assert the call of the tool is refused in the line of its kind."""
    message = LINE.format(value=value, what=what, noun=noun)
    with pytest.raises(ToolArgumentsError, match=message):
        command_of(tool(name), {"directory": "/src/project", **arguments})


def test_an_id_that_begins_with_a_dash_is_refused() -> None:
    refusal("show", "--help", "id of an item", "an id", id="--help")


def test_the_id_of_start_that_aims_a_flag_is_refused() -> None:
    refusal("start", "--slug=hijack", "id of an item", "an id", id="--slug=hijack")


def test_start_with_no_id_is_not_refused() -> None:
    assert command_of(tool("start"), {"directory": "/src/project"}).argv[0] == "start"


def test_an_item_of_a_list_of_ids_that_begins_with_a_dash_is_refused() -> None:
    refusal("about", "-x", "id of an item", "an id", id=["S-0001", "-x"], through=True)


def test_a_name_of_a_term_that_begins_with_a_dash_is_refused() -> None:
    refusal("add_term", "-x", "name of a term", "a name", name="-x", means="m")


def test_the_second_word_of_a_relation_is_a_name() -> None:
    refusal("relate", "-b", "name of a term", "a name", first="a", kind="is-a", second="-b")


def test_a_key_that_begins_with_a_dash_is_refused() -> None:
    refusal("config_set", "--x", "key of the configuration", "a key", key="--x", value="v")


def test_a_value_that_begins_with_a_dash_is_refused() -> None:
    refusal("config_set", "-1", "value of a key", "a value", key="k", value="-1")


def test_a_title_that_begins_with_a_dash_is_refused() -> None:
    refusal("add_story", "-x", "title of an item", "a title", title="-x", **STORY)


def test_a_kind_of_relation_that_begins_with_a_dash_is_refused() -> None:
    given = {"first": "a", "kind": "--help", "second": "b"}
    refusal("relate", "--help", "kind of a relation", "a kind", **given)


def test_the_text_of_a_note_that_begins_with_a_dash_is_kept() -> None:
    given = {"directory": "/src/project", "id": "S-0001", "kind": "finding", "text": "-x is text"}
    assert "--finding=-x is text" in command_of(tool("note"), given).argv
