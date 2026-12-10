"""The tool about of fgraph mcp: the command it runs with through, and without it."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import ABOUT
from flowgraph.mcp.tools import Command, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def test_about_with_through_ends_its_command_in_the_option() -> None:
    command = command_of(ABOUT, {"directory": str(DIRECTORY), "id": "src/a.py", "through": True})
    assert command == Command(DIRECTORY, ["about", "src/a.py", "--format", "json", "--through"])


def test_about_without_through_builds_the_command_as_before() -> None:
    command = command_of(ABOUT, {"directory": str(DIRECTORY), "id": "src/a.py"})
    assert command == Command(DIRECTORY, ["about", "src/a.py", "--format", "json"])


def test_the_schema_of_about_lists_through_as_optional() -> None:
    schema = ABOUT.arguments.model_json_schema()
    assert "through" in schema["properties"]
    assert "through" not in schema.get("required", [])


def test_the_tool_and_its_argument_say_what_through_answers_of_a_term() -> None:
    schema = ABOUT.arguments.model_json_schema()
    texts = (ABOUT.description, schema["properties"]["through"]["description"])
    assert all("of a term, the live lines" in text for text in texts)
