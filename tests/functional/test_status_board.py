"""The criterion of S-0218: `fgraph status --board` and `fgraph watch --board` print columns.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command one second after the one before it, on a terminal of a width given.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0218: fgraph status has no --board")

START = datetime(2026, 1, 1, tzinfo=UTC)
LATER = START + timedelta(hours=1, seconds=9)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]
REASON = "board needs 66 columns, this terminal has 50: listed as status lists"
LONG = "a title of forty characters, no less!!"


def completed(number: int) -> list[list[str]]:
    """The commands that add the Story of that number with one Task and complete both."""
    story, task, commit = f"S-{number:04}", f"T-{number:04}", f"abc123{number}"
    return [
        ["add", "story", f"title {number}", *CRITERION],
        [*ADD_TASK, "--parent", story],
        ["start", story],
        ["start", task],
        ["complete", task, "--commit", commit],
        ["complete", story, "--commit", commit],
    ]


# One completed, one started, one in Backlog and one removed.
EVERY = [
    *completed(1),
    ["add", "story", "title 2", *CRITERION],
    [*ADD_TASK, "--parent", "S-0002"],
    ["start", "S-0002"],
    ["add", "story", "title 3", *CRITERION],
    ["add", "story", "title 4", *CRITERION],
    ["remove", "S-0004", "--reason", "not wanted"],
]
LONGER = [["add", "story", LONG, *CRITERION]]
THREE = [
    ["config", "set", "status.backlog", "1"],
    *(["add", "story", f"title {number}", *CRITERION] for number in (1, 2, 3)),
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str

    @property
    def lines(self) -> list[str]:
        """The lines of the output."""
        return self.out.splitlines()


def fgraph(
    argv: Sequence[str],
    cwd: Path,
    now: Callable[[], datetime],
    width: int | None = None,
    height: int | None = None,
) -> Outcome:
    """Run the command in cwd on the files of `.fgraph/`, its clock the callable now."""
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
        now=now,
        wait=lambda _: None,
        load_config=read_config,
        width=lambda: width,
        height=lambda: height,
    )
    return Outcome(status, "".join(out), "".join(err))


def at(moment: datetime) -> Callable[[], datetime]:
    """A clock that always gives that time."""
    return lambda: moment


def record(cwd: Path, argvs: Sequence[Sequence[str]]) -> Path:
    """Run each command in cwd a second after the one before; the directory."""
    for seconds, argv in enumerate(argvs):
        fgraph(argv, cwd, at(START + timedelta(seconds=seconds)))
    return cwd


def board(cwd: Path, width: int | None = 80) -> Outcome:
    """The outcome of `status --board` on that width."""
    return fgraph(["status", "--board"], cwd, at(LATER), width)


def listed(cwd: Path, width: int | None = 80) -> Outcome:
    """The outcome of `status` on that width."""
    return fgraph(["status"], cwd, at(LATER), width)


@pytest.fixture
def every(tmp_path: Path) -> Path:
    return record(tmp_path, EVERY)


@pytest.fixture
def longer(tmp_path: Path) -> Path:
    return record(tmp_path, LONGER)


@pytest.fixture
def three(tmp_path: Path) -> Path:
    return record(tmp_path, THREE)


@XFAIL
def test_the_first_line_is_the_heading_of_each_column(every: Path) -> None:
    heading = "Backlog (1)              | In Progress (1)          | Completed (1)"
    assert board(every).lines[0] == heading


@XFAIL
def test_the_second_line_is_the_item_of_each_column(every: Path) -> None:
    item = "S-0003  title 3          | S-0002  title 2          | S-0001  title 1"
    assert board(every).lines[1] == item


@XFAIL
def test_the_board_holds_every_item_but_the_removed_one(every: Path) -> None:
    out = board(every).out
    assert [each for each in ("S-0001", "S-0002", "S-0003", "S-0004") if each in out] == [
        "S-0001",
        "S-0002",
        "S-0003",
    ]


@XFAIL
def test_the_board_has_no_heading_of_removed(every: Path) -> None:
    out = board(every).out
    assert out.startswith("Backlog") and "Removed" not in out


@XFAIL
def test_a_title_longer_than_the_column_ends_with_three_dots(longer: Path) -> None:
    assert board(longer).lines[1].endswith("...")


@XFAIL
def test_no_line_is_wider_than_the_terminal(longer: Path) -> None:
    assert max(len(line) for line in board(longer).lines) <= 80


@XFAIL
def test_a_column_holding_more_than_its_cut_ends_with_how_many_more(three: Path) -> None:
    assert board(three).lines[-1] == "... 2 more"


@XFAIL
def test_a_terminal_narrower_than_the_board_gets_one_line_that_says_why(every: Path) -> None:
    assert board(every, 50).lines[0] == REASON


@XFAIL
def test_a_terminal_narrower_than_the_board_gets_the_list_under_that_line(every: Path) -> None:
    assert board(every, 50).lines[1:] == listed(every, 50).lines


@XFAIL
def test_a_terminal_of_66_columns_keeps_the_board(every: Path) -> None:
    columns = ("Backlog (1)", "In Progress (1)", "Completed (1)")
    assert board(every, 66).lines[0] == " | ".join(name.ljust(20) for name in columns).rstrip()


@XFAIL
def test_a_frame_of_watch_board_opens_with_the_head(every: Path) -> None:
    out = fgraph(["watch", "--board", "--count", "1"], every, at(LATER))
    assert out.lines[0] == "1/3 W  2026-01-01 01:00:09+00:00"


@XFAIL
def test_a_frame_of_watch_board_is_the_board_under_its_head(every: Path) -> None:
    out = fgraph(["watch", "--board", "--count", "1"], every, at(LATER), 80)
    assert out.lines[2:] == board(every).lines


@XFAIL
def test_without_a_terminal_the_board_is_that_of_80_columns(every: Path) -> None:
    assert board(every, None).lines == board(every, 80).lines


def test_status_without_board_prints_no_column_separator(every: Path) -> None:
    assert " | " not in listed(every).out


def test_watch_without_board_prints_no_column_separator(every: Path) -> None:
    assert " | " not in fgraph(["watch", "--count", "1"], every, at(LATER), 80).out
