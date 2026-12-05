"""The line under a cut Backlog counts more, can start and next on three lines of their own.

A Backlog of five Stories that wait for nothing, the top at one: the one shown can start and
none hidden can, so the lines count the four hidden ones, the one that can start and the next.
Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FIVE = [["add", "story", f"title {number}", *CRITERION] for number in range(1, 6)]
STATUS = ["status"]
WATCH = ["watch", "--count", "1"]
JSON_STATUS = ["status", "--format", "json"]
XFAIL = pytest.mark.xfail(
    strict=True,
    reason="S-0202: the line under a cut Backlog counts more, can start and next in one line",
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


def apart(out: str) -> list[str]:
    """The three lines under the cut Backlog, from the line that starts with '  ... ' on."""
    lines = out.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("  ... "))
    return lines[start : start + 3]


@XFAIL
@pytest.mark.parametrize("argv", [STATUS, WATCH], ids=["status", "watch"])
def test_the_lines_under_a_cut_backlog_are_apart(tmp_path: Path, argv: list[str]) -> None:
    out = runs(tmp_path, *FIVE, argv).out
    assert apart(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]


@XFAIL
@pytest.mark.parametrize("argv", [STATUS, WATCH], ids=["status", "watch"])
def test_no_line_under_a_cut_backlog_joins_the_counts(tmp_path: Path, argv: list[str]) -> None:
    out = runs(tmp_path, *FIVE, argv).out
    assert not any("; " in line for line in out.splitlines())


def test_status_json_keeps_the_next_to_start(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, JSON_STATUS).out
    assert json.loads(out)["next_to_start"] == "S-0001"


@pytest.mark.parametrize("argv", [STATUS, WATCH], ids=["status", "watch"])
def test_the_first_line_is_the_heading_of_the_backlog(tmp_path: Path, argv: list[str]) -> None:
    lines = runs(tmp_path, *FIVE, argv).out.splitlines()
    assert lines[0] != "" and not lines[0].startswith(" ")
