"""The criterion of S-0200: status, a frame of watch and context head each bucket with its word.

Run end to end on a record in a temporary directory, through the file adapters of the package.
The buckets of the JSON of status and the keys of the configuration keep their names.
"""

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]
LATER = START + timedelta(hours=1, seconds=9)
HEADING = re.compile(r"^[A-Za-z]+( [A-Za-z]+)? [(][0-9]+[)]$")
COMMANDS = [["status"], ["watch", "--count", "1"], ["context"]]
WORDS = ["Backlog (1)", "In Progress (1)", "Completed (1)", "Removed (1)"]
XFAIL = pytest.mark.xfail(strict=True, reason="S-0200: the buckets are headed in lower case")

# One completed, one started, one in Backlog and one removed.
EVERY = [
    ["add", "story", "title 1", *CRITERION],
    [*ADD_TASK, "--parent", "S-0001"],
    ["start", "S-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1231"],
    ["complete", "S-0001", "--commit", "abc1231"],
    ["add", "story", "title 2", *CRITERION],
    [*ADD_TASK, "--parent", "S-0002"],
    ["start", "S-0002"],
    ["add", "story", "title 3", *CRITERION],
    ["add", "story", "title 4", *CRITERION],
    ["remove", "S-0004", "--reason", "not wanted"],
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, now: Callable[[], datetime]) -> Outcome:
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
        width=lambda: None,
        height=lambda: None,
    )
    return Outcome(status, "".join(out), "".join(err))


def at(moment: datetime) -> Callable[[], datetime]:
    """A clock that always gives that time."""
    return lambda: moment


def record(cwd: Path) -> Path:
    """Run each command of EVERY in cwd a second after the one before; the directory."""
    for seconds, argv in enumerate(EVERY):
        fgraph(argv, cwd, at(START + timedelta(seconds=seconds)))
    return cwd


@pytest.fixture
def every(tmp_path: Path) -> Path:
    return record(tmp_path)


def headings(out: str) -> list[str]:
    """The lines of a listing that are a heading: a word or two words, then a count in brackets."""
    return [line for line in out.splitlines() if HEADING.match(line)]


@pytest.mark.parametrize("argv", COMMANDS, ids=lambda argv: argv[0])
@pytest.mark.parametrize("word", WORDS)
@XFAIL
def test_each_bucket_is_headed_with_its_word(every: Path, argv: list[str], word: str) -> None:
    assert word in headings(fgraph(argv, every, lambda: LATER).out)


@pytest.mark.parametrize("argv", COMMANDS, ids=lambda argv: argv[0])
@XFAIL
def test_no_heading_is_in_lower_case(every: Path, argv: list[str]) -> None:
    assert [h for h in headings(fgraph(argv, every, lambda: LATER).out) if h[0].islower()] == []


def test_the_json_of_status_names_the_buckets_in_order(every: Path) -> None:
    document = json.loads(fgraph(["status", "--format", "json"], every, lambda: LATER).out)
    assert [bucket["name"] for bucket in document["buckets"]] == [
        "backlog",
        "in-progress",
        "completed",
        "removed",
    ]


def test_config_show_lists_the_buckets_by_their_names(every: Path) -> None:
    printed = fgraph(["config", "show"], every, lambda: LATER).out
    assert 'watch.buckets = "backlog, in-progress, completed, removed"' in printed
