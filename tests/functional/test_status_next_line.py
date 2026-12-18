"""The more-line of `fgraph status` and of `fgraph watch` names the next item that can start.

A Backlog of five Stories that wait for nothing, the top at one: the one shown can start and
none hidden can, so the more-line counts the four hidden ones and names the next to start.
Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FIVE = [["add", "story", f"title {number}", *CRITERION] for number in range(1, 6)]
CUT_AT_ONE = ["config", "set", "status.backlog", "1"]
STATUS = ["status"]
WATCH = ["watch", "--count", "1"]


def more_lines(out: str) -> list[str]:
    """The three lines that count what the top leaves out, from the line starting '  ... '."""
    lines = out.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("  ... "))
    return lines[start : start + 3]


def test_status_names_the_next_to_start_in_the_more_lines(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, CUT_AT_ONE, STATUS, load_config=read_config).out
    assert more_lines(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]


def test_watch_names_the_next_to_start_in_the_more_lines(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, CUT_AT_ONE, WATCH, load_config=read_config).out
    assert more_lines(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]
