"""The tool status of fgraph mcp with the argument backlog: the command it runs, and its schema."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import STATUS
from flowgraph.mcp.tools import Command, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def test_status_with_backlog_true_lists_the_whole_backlog() -> None:
    command = command_of(STATUS, {"directory": str(DIRECTORY), "backlog": True})
    assert command == Command(DIRECTORY, ["status", "--backlog", "--format", "json", "--short"])


def test_status_without_backlog_builds_the_command_as_before() -> None:
    command = command_of(STATUS, {"directory": str(DIRECTORY)})
    assert command == Command(DIRECTORY, ["status", "--format", "json", "--short"])


def test_status_with_backlog_false_builds_the_command_as_before() -> None:
    command = command_of(STATUS, {"directory": str(DIRECTORY), "backlog": False})
    assert command == Command(DIRECTORY, ["status", "--format", "json", "--short"])


def test_the_schema_of_status_lists_backlog_as_optional_boolean() -> None:
    schema = STATUS.arguments.model_json_schema()
    assert schema["properties"]["backlog"]["type"] == "boolean"
    assert schema["properties"]["backlog"]["default"] is False
    assert "backlog" not in schema.get("required", [])
