"""The tool knowledge with unplaced: the option it adds, and the schema that lists it."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import KNOWLEDGE
from flowgraph.mcp.tools import Command, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")
BASE = ["knowledge", "--format", "json"]


def command_for(**arguments: object) -> Command:
    """The command a call of the tool knowledge with those arguments runs, in DIRECTORY."""
    return command_of(KNOWLEDGE, {"directory": str(DIRECTORY), **arguments})


def test_unplaced_true_adds_the_unplaced_option() -> None:
    assert command_for(unplaced=True) == Command(DIRECTORY, [*BASE, "--unplaced"])


def test_unplaced_false_adds_no_option() -> None:
    assert command_for(unplaced=False) == Command(DIRECTORY, BASE)


def test_unplaced_with_a_side_keeps_both_options() -> None:
    assert command_for(unplaced=True, side="project") == Command(
        DIRECTORY, [*BASE, "--side=project", "--unplaced"]
    )


def test_the_schema_lists_unplaced_as_an_optional_boolean() -> None:
    schema = KNOWLEDGE.arguments.model_json_schema()
    assert schema["properties"]["unplaced"]["type"] == "boolean"
    assert "unplaced" not in schema.get("required", [])
