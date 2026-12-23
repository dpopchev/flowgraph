"""Every argument of every tool is read; one that takes a closed set of words is an Enum (U-0149).

An argument typed by a Literal of several words, or by str while its description names the words of
a set, fails here by tool and argument; the two that take the words of a set and more are listed
with the line that says why.
"""

import re
from enum import Enum, StrEnum
from typing import Any, Literal, get_args, get_origin

import pytest

from flowgraph.mcp.stdio import SERVED
from tests.mcp.tools.test_literal_arguments_enum import LISTED_AS
from tests.mcp.tools.test_string_arguments_enum import STRING_ARGUMENTS

pytestmark = pytest.mark.view

# A description that names a set of words: a list closed by or, at its start or after a colon, or
# two words with or between them and nothing else.
SET_OF_WORDS = re.compile(r"(?:^|: )[\w-]+(?:, [\w-]+)+ or [\w-]+|^[\w-]+ or [\w-]+$")
# The arguments that take the words of a set and more, so they keep their type str, and why.
KEEPS_STR = {
    ("relate", "kind"): "is-a, part-of or a term of the category relation, which the record adds",
    ("amend", "category"): "the four categories and none, which takes the category back",
}


def parts(annotation: Any) -> list[Any]:
    """Each type an annotation is made of: the members of a union, the item of a list."""
    inner = get_args(annotation)
    return [annotation] if not inner else [each for part in inner for each in parts(part)]


def arguments_of_the_tools() -> list[tuple[str, str, list[Any], str]]:
    """The tool, the argument, the types of its annotation and its description, each argument."""
    return [
        (tool.name, name, parts(field.annotation), field.description or "")
        for tool in SERVED
        for name, field in tool.arguments.model_fields.items()
    ]


def is_enum(part: Any) -> bool:
    """Whether the type is an Enum."""
    return isinstance(part, type) and issubclass(part, Enum)


def test_no_argument_of_a_tool_is_a_literal_of_several_words() -> None:
    wide = [
        (tool, argument)
        for tool, argument, kinds, _ in arguments_of_the_tools()
        for part in kinds
        if get_origin(part) is Literal and len(get_args(part)) > 1
    ]
    assert wide == []


def test_an_argument_left_as_str_that_names_a_set_of_words_says_why_in_one_line() -> None:
    named = {
        (tool, argument)
        for tool, argument, kinds, description in arguments_of_the_tools()
        if str in kinds and not any(is_enum(part) for part in kinds)
        if SET_OF_WORDS.search(description)
    }
    assert named == set(KEEPS_STR)
    assert all(one_line and "\n" not in one_line for one_line in KEEPS_STR.values())


def test_every_argument_typed_by_an_enum_is_one_of_the_seventeen_and_a_str_enum() -> None:
    typed = {
        (tool, argument): [part for part in kinds if is_enum(part)]
        for tool, argument, kinds, _ in arguments_of_the_tools()
        if any(is_enum(part) for part in kinds)
    }
    assert set(typed) == set(LISTED_AS) | set(STRING_ARGUMENTS)
    assert len(typed) == 17
    assert all(issubclass(only, StrEnum) for enums in typed.values() for only in enums)
