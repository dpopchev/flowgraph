"""The nine arguments that were a Literal are each typed by the StrEnum of their words.

The listed text of each is what the Literal gave, and a word outside the set is refused with the
line of the arguments (U-0149).
"""

import json
from enum import StrEnum
from typing import Any, get_args

import pytest

from flowgraph.criterion import Reply
from flowgraph.knowledge import LineKind, LineMark, NoteKind
from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import ToolArgumentsError, command_of, tool_listed
from flowgraph.mcp.tracker import PullAnswer
from flowgraph.side import TermOf

pytestmark = pytest.mark.view

# The tool, its argument, the Enum of its words, the text it is listed as and a word outside them.
LISTED_AS = {
    ("verify", "answer"): (
        Reply,
        '{"description":"yes when the criterion holds","enum":["yes","no"],"type":"string"}',
    ),
    ("tracker_pull", "answer"): (
        PullAnswer,
        '{"enum":["keep","take"],"type":"string",'
        '"description":"keep puts the counterpart back, take takes its text"}',
    ),
    ("note", "kind"): (
        NoteKind,
        '{"enum":["finding","decision","deviation","progress"],"type":"string"}',
    ),
    ("note", "mark"): (
        LineMark,
        '{"enum":["standing","open"],"type":"string",'
        '"description":"standing: holds until superseded; open: not settled; none for progress"}',
    ),
    ("note", "side"): (
        TermOf,
        '{"enum":["project","process"],"type":"string","description":"its side"}',
    ),
    ("knowledge", "kind"): (
        LineKind,
        '{"enum":["finding","decision","deviation"],"type":"string",'
        '"description":"one kind alone"}',
    ),
    ("knowledge", "mark"): (
        LineMark,
        '{"enum":["standing","open"],"type":"string","description":"one mark alone"}',
    ),
    ("knowledge", "side"): (
        TermOf,
        '{"enum":["project","process"],"type":"string","description":"one side alone"}',
    ),
    ("place", "side"): (
        TermOf,
        '{"description":"the side of the line, set once","enum":["project","process"],'
        '"type":"string"}',
    ),
}
REFUSED = {
    ("verify", "answer"): "Input should be 'yes' or 'no'",
    ("tracker_pull", "answer"): "Input should be 'keep' or 'take'",
    ("note", "kind"): "Input should be 'finding', 'decision', 'deviation' or 'progress'",
    ("note", "mark"): "Input should be 'standing' or 'open'",
    ("note", "side"): "Input should be 'project' or 'process'",
    ("knowledge", "kind"): "Input should be 'finding', 'decision' or 'deviation'",
    ("knowledge", "mark"): "Input should be 'standing' or 'open'",
    ("knowledge", "side"): "Input should be 'project' or 'process'",
    ("place", "side"): "Input should be 'project' or 'process'",
}
# What a call needs beside the argument, as an id, a text or a ref.
BESIDE: dict[str, dict[str, Any]] = {
    "verify": {"id": "S-0001", "text": "ran"},
    "tracker_pull": {"ids": ["S-0001"]},
    "note": {"id": "S-0001", "text": "a line", "kind": "finding"},
    "knowledge": {},
    "place": {"ref": "S-0001#1"},
}
# The argv a call runs with the last word of the set.
ARGV = {
    ("verify", "answer"): ["verify", "S-0001", "--no=ran"],
    ("tracker_pull", "answer"): ["tracker", "pull", "--take", "S-0001"],
    ("note", "kind"): ["note", "S-0001", "--progress=a line"],
    ("note", "mark"): ["note", "S-0001", "--finding=a line", "--mark=open"],
    ("note", "side"): ["note", "S-0001", "--finding=a line", "--side=process"],
    ("knowledge", "kind"): ["knowledge", "--format", "json", "--kind=deviation"],
    ("knowledge", "mark"): ["knowledge", "--format", "json", "--mark=open"],
    ("knowledge", "side"): ["knowledge", "--format", "json", "--side=process"],
    ("place", "side"): ["place", "--side=process", "S-0001#1"],
}
CASES = [pytest.param(*key, id=f"{key[0]}-{key[1]}") for key in LISTED_AS]


def named(tool: str) -> Any:
    """The tool of that name."""
    return next(each for each in SERVED if each.name == tool)


def enum_of(annotation: Any) -> Any:
    """The type of an annotation with None left out of a union."""
    return next(part for part in (*get_args(annotation), annotation) if part is not type(None))


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_the_argument_is_typed_by_the_str_enum_of_its_words(tool: str, argument: str) -> None:
    annotation = named(tool).arguments.model_fields[argument].annotation
    enum = LISTED_AS[tool, argument][0]
    assert enum_of(annotation) is enum
    assert issubclass(enum, StrEnum)


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_the_argument_is_listed_as_the_text_the_literal_gave(tool: str, argument: str) -> None:
    listed = tool_listed(named(tool))["inputSchema"]["properties"][argument]
    assert json.dumps(listed, separators=(",", ":")) == LISTED_AS[tool, argument][1]


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_a_word_outside_the_set_is_refused_with_the_line_of_the_arguments(
    tool: str, argument: str
) -> None:
    arguments = {"directory": "/src/project", **BESIDE[tool], argument: "middle"}
    with pytest.raises(ToolArgumentsError) as refused:
        command_of(named(tool), arguments)
    assert str(refused.value) == (
        f"the arguments of {tool} are refused: {argument}: {REFUSED[tool, argument]}"
    )


@pytest.mark.parametrize(("tool", "argument"), CASES)
def test_a_word_of_the_set_runs_the_command_with_the_word(tool: str, argument: str) -> None:
    word = list(LISTED_AS[tool, argument][0])[-1]
    arguments = {"directory": "/src/project", **BESIDE[tool], argument: word.value}
    argv = command_of(named(tool), arguments).argv
    assert argv == ARGV[tool, argument]
    assert all(type(each) is str for each in argv)
