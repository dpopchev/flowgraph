"""The criterion of S-0105: a frame of `fgraph watch` opens with the progress and the time.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command one second after the one before it. `fgraph status` prints no such line.
"""

import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
UNDER_FEATURE = ["--parent", "F-0001"]
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]
CLEAR = "\x1b[H\x1b[2J"
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0105: a frame of watch is fgraph status byte for byte"
)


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
# A Feature with one Story completed and one started, then a Story standing alone in Backlog.
UNDER = [
    ADD_FEATURE,
    ["add", "story", "title 1", *CRITERION, *UNDER_FEATURE],
    ["add", "story", "title 2", *CRITERION, *UNDER_FEATURE],
    [*ADD_TASK, "--parent", "S-0001"],
    [*ADD_TASK, "--parent", "S-0002"],
    ["start", "F-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1231"],
    ["complete", "S-0001", "--commit", "abc1231"],
    ["start", "T-0002"],
    ["add", "story", "title 3", *CRITERION],
]
EMPTY: list[list[str]] = []


def head(done: int, held: int, at: datetime) -> str:
    """The first line of a frame: the work items completed of those held, then the time."""
    return f"{done}/{held} W  {at.isoformat(sep=' ', timespec='seconds')}"


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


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
        width=lambda: width,
        height=lambda: height,
    )
    return Outcome(status, "".join(out), "".join(err))


def at(moment: datetime) -> Callable[[], datetime]:
    """A clock that always gives that time."""
    return lambda: moment


def ticking(*moments: datetime) -> Callable[[], datetime]:
    """A clock that gives each of the times once, in order."""
    given: Iterator[datetime] = iter(moments)
    return lambda: next(given)


def record(cwd: Path, argvs: Sequence[Sequence[str]]) -> Path:
    """Run each command in cwd a second after the one before; the directory."""
    for seconds, argv in enumerate(argvs):
        fgraph(argv, cwd, at(START + timedelta(seconds=seconds)))
    return cwd


@pytest.fixture
def every(tmp_path: Path) -> Path:
    return record(tmp_path, EVERY)


LATER = START + timedelta(hours=1, seconds=9)


def watched(cwd: Path, now: Callable[[], datetime] | None = None, count: str = "1") -> Outcome:
    """The outcome of watch for that many frames, not on a terminal; by default at LATER."""
    return fgraph(["watch", "--count", count], cwd, now or at(LATER))


@XFAIL
def test_the_first_line_of_a_frame_is_the_progress_and_the_time(every: Path) -> None:
    assert watched(every).out.splitlines()[0] == head(1, 3, LATER)


@XFAIL
def test_a_frame_without_its_first_line_is_what_status_prints(every: Path) -> None:
    printed = fgraph(["status"], every, at(LATER)).out
    assert watched(every).out.partition("\n")[2] == printed


@XFAIL
def test_a_feature_counts_its_work_items_with_those_standing_alone(tmp_path: Path) -> None:
    first = watched(record(tmp_path, UNDER)).out.splitlines()[0]
    assert first.startswith("1/3 W")


@XFAIL
def test_an_empty_record_has_no_work_item_completed_of_none_held(tmp_path: Path) -> None:
    first = watched(record(tmp_path, EMPTY)).out.splitlines()[0]
    assert first.startswith("0/0 W")


@XFAIL
def test_each_frame_carries_the_time_the_clock_gives_for_it(every: Path) -> None:
    later = START + timedelta(seconds=5)
    out = watched(every, ticking(START, later), count="2").out
    stamped = [line for line in out.splitlines() if line.endswith("+00:00")]
    assert stamped == [head(1, 3, START), head(1, 3, later)]


@XFAIL
def test_on_a_terminal_a_frame_starts_with_clear_then_the_head(every: Path) -> None:
    out = fgraph(["watch", "--count", "1"], every, at(LATER), width=80).out
    assert out.startswith(f"{CLEAR}{head(1, 3, LATER)}\n")


@XFAIL
def test_on_a_terminal_the_head_counts_toward_the_height_of_the_frame(every: Path) -> None:
    printed = fgraph(["status"], every, at(LATER)).out.splitlines()
    out = fgraph(["watch", "--count", "1"], every, at(LATER), width=80, height=4).out
    left = len(printed) - 1
    assert out == f"{CLEAR}{head(1, 3, LATER)}\n{printed[0]}\n... {left} more lines\n"


def test_the_first_line_of_status_is_the_heading_of_its_first_bucket(every: Path) -> None:
    printed = fgraph(["status"], every, at(LATER)).out
    assert printed.splitlines()[0].startswith("backlog (")


def test_watch_exits_with_zero(every: Path) -> None:
    assert watched(every).status == 0


def test_status_as_json_holds_no_key_named_progress(every: Path) -> None:
    printed = fgraph(["status", "--format", "json"], every, at(LATER)).out
    assert "progress" not in json.loads(printed)
