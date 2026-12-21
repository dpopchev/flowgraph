"""The criterion of S-0382: docs/agents.md lists each command of fgraph that no tool serves, with
the reason it stays on the command line, and no command a tool serves.

The commands are the leaves of the parser: a path of build_command_line that no other path extends,
so an action of a group counts and the group does not. A tool of fgraph mcp serves the command its
name gives with each underscore a space, so add_story is add story and config_show is config show.
The list is the section of the page under its heading, one line a command that opens with the
command in backticks.
"""

import re
from pathlib import Path

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.functional

AGENTS = Path(__file__).parents[2] / "docs" / "agents.md"
SECTION = "## Commands no tool serves"
LINE = re.compile(r"^- `fgraph ([a-z][a-z ]*)`:")
CommandPath = tuple[str, ...]


def leaves() -> set[CommandPath]:
    """The commands of the parser: the paths no other path extends."""
    paths = [path for path in build_command_line().commands if path]
    return {
        path
        for path in paths
        if not any(len(other) > len(path) and other[: len(path)] == path for other in paths)
    }


def served() -> set[CommandPath]:
    """The commands the tools of the server serve, each tool named as its command."""
    return {tuple(tool.name.split("_")) for tool in SERVED}


def listed() -> list[CommandPath]:
    """The commands the section of the page names, one a line, in the order of the page."""
    section = AGENTS.read_text().partition(SECTION)[2].partition("\n## ")[0]
    return [
        tuple(found.group(1).split()) for found in map(LINE.match, section.splitlines()) if found
    ]


def test_every_command_no_tool_serves_is_listed() -> None:
    assert [path for path in sorted(leaves()) if path not in served() | set(listed())] == []


def test_no_command_a_tool_serves_is_listed() -> None:
    assert [path for path in listed() if path in served()] == []


def test_every_listed_command_is_a_command_of_fgraph() -> None:
    assert [path for path in listed() if path not in leaves()] == []


def test_every_tool_serves_a_command_of_fgraph() -> None:
    assert [path for path in sorted(served()) if path not in leaves()] == []
