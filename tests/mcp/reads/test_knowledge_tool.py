"""The tool knowledge: the command it runs for each argument it takes, and for none."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import KNOWLEDGE
from flowgraph.mcp.tools import Command, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")
BASE = ["knowledge", "--format", "json"]


def command_for(**arguments: object) -> Command:
    return command_of(KNOWLEDGE, {"directory": str(DIRECTORY), **arguments})


@pytest.mark.parametrize(
    ("arguments", "options"),
    [
        ({"kind": "decision"}, ["--kind=decision"]),
        ({"about": "gate"}, ["--about=gate"]),
        ({"search": "one store"}, ["--search=one store"]),
        ({"live": True}, ["--live"]),
        ({"unreached": True}, ["--unreached"]),
        ({"mark": "standing"}, ["--mark=standing"]),
        ({"mark": "open"}, ["--mark=open"]),
        ({"live": True, "mark": "standing"}, ["--live", "--mark=standing"]),
    ],
)
def test_each_argument_given_is_an_option_of_the_command(
    arguments: dict[str, object], options: list[str]
) -> None:
    assert command_for(**arguments) == Command(DIRECTORY, [*BASE, *options])


@pytest.mark.parametrize("name", ["live", "unreached"])
def test_a_flag_given_false_adds_no_option(name: str) -> None:
    assert command_for(**{name: False}) == Command(DIRECTORY, BASE)


def test_a_word_that_is_no_mark_is_refused_by_the_tool() -> None:
    with pytest.raises(ToolArgumentsError, match="mark"):
        command_for(mark="bogus")


def test_the_schema_lists_every_argument_as_optional() -> None:
    schema = KNOWLEDGE.arguments.model_json_schema()
    names = {"kind", "about", "search", "live", "unreached", "mark"}
    assert names <= set(schema["properties"]) and not names & set(schema.get("required", []))
