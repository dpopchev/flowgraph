"""The tool brief of fgraph mcp: the command it runs with not_named, and without it."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import BRIEF
from flowgraph.mcp.tools import Command, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def test_brief_with_not_named_ends_its_command_in_the_option() -> None:
    command = command_of(BRIEF, {"directory": str(DIRECTORY), "id": "S-0236", "not_named": True})
    assert command == Command(DIRECTORY, ["brief", "S-0236", "--format", "json", "--not-named"])


def test_brief_without_not_named_builds_the_command_as_before() -> None:
    command = command_of(BRIEF, {"directory": str(DIRECTORY), "id": "S-0236"})
    assert command == Command(DIRECTORY, ["brief", "S-0236", "--format", "json"])


def test_the_schema_of_brief_lists_not_named_as_optional() -> None:
    schema = BRIEF.arguments.model_json_schema()
    assert "not_named" in schema["properties"]
    assert "not_named" not in schema.get("required", [])
