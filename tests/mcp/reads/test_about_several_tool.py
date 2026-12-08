"""The tool about of fgraph mcp with a list of ids: the one command it builds with them."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import ABOUT
from flowgraph.mcp.tools import Command, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def test_about_with_a_list_and_through_builds_the_one_command() -> None:
    arguments = {"directory": str(DIRECTORY), "id": ["src/a.py", "gate"], "through": True}
    assert command_of(ABOUT, arguments) == Command(
        DIRECTORY, ["about", "src/a.py", "gate", "--format", "json", "--through"]
    )


def test_about_with_a_list_and_no_through_builds_the_command_that_refuses() -> None:
    arguments = {"directory": str(DIRECTORY), "id": ["src/a.py", "gate"]}
    assert command_of(ABOUT, arguments) == Command(
        DIRECTORY, ["about", "src/a.py", "gate", "--format", "json"]
    )


def test_about_with_a_list_of_one_builds_the_command_of_one_id() -> None:
    arguments = {"directory": str(DIRECTORY), "id": ["src/a.py"]}
    assert command_of(ABOUT, arguments) == Command(
        DIRECTORY, ["about", "src/a.py", "--format", "json"]
    )


def test_about_with_one_text_builds_the_command_as_before() -> None:
    arguments = {"directory": str(DIRECTORY), "id": "src/a.py"}
    assert command_of(ABOUT, arguments) == Command(
        DIRECTORY, ["about", "src/a.py", "--format", "json"]
    )


def test_the_schema_of_about_keeps_id_required() -> None:
    assert "id" in ABOUT.arguments.model_json_schema()["required"]


def test_the_description_of_about_says_it_takes_a_list() -> None:
    assert "list of ids" in ABOUT.description
