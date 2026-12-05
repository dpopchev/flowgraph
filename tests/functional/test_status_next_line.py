"""The more-line of `fgraph status` and of `fgraph watch` names the next item that can start.

A Backlog of five Stories that wait for nothing, the top at one: the one shown can start and
none hidden can, so the more-line counts the four hidden ones and names the next to start.
Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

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


def more_lines(out: str) -> list[str]:
    """The three lines that count what the top leaves out, from the line starting '  ... '."""
    lines = out.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("  ... "))
    return lines[start : start + 3]


def test_status_names_the_next_to_start_in_the_more_lines(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, STATUS).out
    assert more_lines(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]


def test_watch_names_the_next_to_start_in_the_more_lines(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, WATCH).out
    assert more_lines(out) == ["  ... 4 more", "  1 can start", "  next S-0001"]
