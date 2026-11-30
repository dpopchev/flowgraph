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
XFAIL = pytest.mark.xfail(
    strict=True,
    reason=(
        "S-0195: the more-line does not say how many of the whole Backlog can start"
        " nor name the next one"
    ),
)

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


def more_line(out: str) -> str:
    """The line of the output that counts the items the top leaves out, found by its start."""
    return next(line for line in out.splitlines() if line.startswith("  ... "))


@XFAIL
def test_status_names_the_next_to_start_in_the_more_line(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, STATUS).out
    assert more_line(out) == "  ... 4 more; 1 can start, next S-0001"


@XFAIL
def test_watch_names_the_next_to_start_in_the_more_line(tmp_path: Path) -> None:
    out = runs(tmp_path, *FIVE, WATCH).out
    assert more_line(out) == "  ... 4 more; 1 can start, next S-0001"
