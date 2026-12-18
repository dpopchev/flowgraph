"""The line under a cut Backlog counts more, can start and next on three lines of their own.

A Backlog of five Stories that wait for nothing, the top at one: the one shown can start and
none hidden can, so the lines count the four hidden ones, the one that can start and the next.
Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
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
JSON_STATUS = ["status", "--format", "json"]


def apart(out: str) -> list[str]:
    """The three lines under the cut Backlog, from the line that starts with '  ... ' on."""
    lines = out.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("  ... "))
    return lines[start : start + 3]


@pytest.mark.parametrize("argv", [STATUS, WATCH], ids=["status", "watch"])
def test_the_lines_under_a_cut_backlog_are_apart(tmp_path: Path, argv: list[str]) -> None:
    out = runs(tmp_path, *FIVE, CUT_AT_ONE, argv, load_config=read_config).out
    assert apart(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]


@pytest.mark.parametrize("argv", [STATUS, WATCH], ids=["status", "watch"])
def test_no_line_under_a_cut_backlog_joins_the_counts(tmp_path: Path, argv: list[str]) -> None:
    out = runs(tmp_path, *FIVE, argv).out
    assert not any("; " in line for line in out.splitlines())


def test_status_json_keeps_the_next_to_start(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, JSON_STATUS).out
    assert json.loads(out)["next_to_start"] == "S-0001"


def test_the_first_line_is_the_heading_of_the_backlog(tmp_path: Path) -> None:
    lines = runs(tmp_path, *FIVE, STATUS).out.splitlines()
    assert lines[0].startswith("Backlog (")


def test_a_frame_holds_the_heading_of_the_backlog(tmp_path: Path) -> None:
    lines = runs(tmp_path, *FIVE, WATCH).out.splitlines()
    assert any(line.startswith("Backlog (") for line in lines)
