"""The flags no tool takes, as docs/agents.md lists them, name the option of the record folder,
-d or --dir of fgraph, with the directory a tool takes in its place (U-0156)."""

from pathlib import Path

import pytest

from flowgraph.parser.arguments import DIR

pytestmark = pytest.mark.functional

AGENTS = Path(__file__).parents[2] / "docs" / "agents.md"
SECTION = "The flags no tool takes stay on the command line as well:"


def bullets() -> list[str]:
    """The bullets of the list of the flags no tool takes, as they stand."""
    text = AGENTS.read_text(encoding="utf-8")
    section = text.partition(SECTION)[2].partition("\n## ")[0]
    return [line for line in section.splitlines() if line.startswith("- ")]


def record_folder_bullets() -> list[str]:
    """The bullets that name both words of the option of the record folder."""
    return [line for line in bullets() if all(f"`{flag}`" in line for flag in DIR)]


def test_the_flags_no_tool_takes_name_the_option_of_the_record_folder() -> None:
    assert len(record_folder_bullets()) == 1


def test_the_option_of_the_record_folder_is_served_by_each_tool_as_its_directory() -> None:
    assert "`directory`" in "".join(record_folder_bullets())
