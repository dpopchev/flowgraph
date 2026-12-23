"""The eight arguments that were a str are each typed by the StrEnum of their words (U-0149).

The listed text of each is the string it was, its words said in its description, so the listed
tools keep their size; a word outside the set is refused by the arguments.
"""

import json
from enum import StrEnum
from typing import Any, get_args

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import ToolArgumentsError, command_of, tool_listed
from flowgraph.side import TermOf
from flowgraph.term.category import Category
from flowgraph.work_item import Complexity

pytestmark = pytest.mark.view

COMPLEXITY = '{"type":"string","description":"low, medium or high"}'
# The tool, its argument, the Enum of its words, the text it is listed as, its option for a word.
STRING_ARGUMENTS = {
    ("add_story", "complexity"): (Complexity, COMPLEXITY, "--complexity=high"),
    ("add_upkeep", "complexity"): (Complexity, COMPLEXITY, "--complexity=high"),
    ("add_bug", "complexity"): (Complexity, COMPLEXITY, "--complexity=high"),
    ("add_spike", "complexity"): (Complexity, COMPLEXITY, "--complexity=high"),
    ("add_risk", "complexity"): (Complexity, COMPLEXITY, "--complexity=high"),
    ("amend", "complexity"): (
        Complexity,
        '{"type":"string","description":"low, medium or high, in Backlog"}',
        "--complexity=high",
    ),
    ("amend", "side"): (
        TermOf,
        '{"type":"string","description":"project or process"}',
        "--side=process",
    ),
    ("terms", "category"): (
        Category,
        '{"type":"string","description":"only this category: '
        'workflow, activity, actor or relation"}',
        "--category=relation",
    ),
}
# What a call needs beside the argument.
BESIDE: dict[str, dict[str, Any]] = {
    "add_story": {"title": "A title", "given": "g", "when": "w"},
    "add_upkeep": {"title": "A title", "given": "g", "when": "w"},
    "add_bug": {"title": "A title", "observed": "o", "expected": "e", "seen_on": "v0.1.0"},
    "add_spike": {"title": "A title"},
    "add_risk": {"title": "A title", "trigger": "t", "impact": "i"},
    "amend": {"id": "S-0001"},
    "terms": {},
}
CASES = [pytest.param(*key, id=f"{key[0]}-{key[1]}") for key in STRING_ARGUMENTS]


def named(tool: str) -> Any:
    """The tool of that name."""
    return next(each for each in SERVED if each.name == tool)


def parts(annotation: Any) -> list[Any]:
    """Each type an annotation is made of: the members of a union, the item of a list."""
    inner = get_args(annotation)
    return [annotation] if not inner else [each for part in inner for each in parts(part)]


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_the_argument_is_typed_by_the_str_enum_of_its_words(tool: str, argument: str) -> None:
    annotation = named(tool).arguments.model_fields[argument].annotation
    enum = STRING_ARGUMENTS[tool, argument][0]
    assert enum in parts(annotation)
    assert issubclass(enum, StrEnum)


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_the_argument_is_listed_as_the_string_it_was(tool: str, argument: str) -> None:
    listed = tool_listed(named(tool))["inputSchema"]["properties"][argument]
    assert json.dumps(listed, separators=(",", ":")) == STRING_ARGUMENTS[tool, argument][1]


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_a_word_of_the_set_is_the_word_in_the_argv(tool: str, argument: str) -> None:
    word = list(STRING_ARGUMENTS[tool, argument][0])[-1]
    arguments = {"directory": "/src/project", **BESIDE[tool], argument: word.value}
    argv = command_of(named(tool), arguments).argv
    assert STRING_ARGUMENTS[tool, argument][2] in argv
    assert all(type(each) is str for each in argv)


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_a_word_outside_the_set_is_refused_by_the_arguments(tool: str, argument: str) -> None:
    arguments = {"directory": "/src/project", **BESIDE[tool], argument: "middle"}
    with pytest.raises(
        ToolArgumentsError, match=f"^the arguments of {tool} are refused: {argument}: "
    ):
        command_of(named(tool), arguments)
