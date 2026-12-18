"""The criterion of S-0130: status and watch list the first line of the Backlog with no flag.

`fgraph status` and `fgraph watch --count 1` list the first line of the Backlog alone, then how
many more there are and how many of them can start; `--backlog` lists the whole of it.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command one second after the one before it.
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
SIX = range(1, 7)


def story(number: int) -> list[str]:
    """The command that adds the Story of that title."""
    return ["add", "story", f"title {number}", *CRITERION]


def completed(number: int) -> list[list[str]]:
    """The commands that add the Story of that number with one Task and complete both."""
    story_id, task, commit = f"S-{number:04}", f"T-{number:04}", f"abc123{number}"
    return [
        story(number),
        ["add", "task", "a task title", "--parent", story_id, "--output", "an output"],
        ["start", story_id],
        ["start", task],
        ["complete", task, "--commit", commit],
        ["complete", story_id, "--commit", commit],
    ]


SIX_COMPLETED = [argv for number in SIX for argv in completed(number)]
FIVE = [story(number) for number in range(1, 6)]
WAITING = [*FIVE, ["amend", "S-0001", "--depends-on", "S-0002"]]
BESIDE = [*SIX_COMPLETED, *(story(number) for number in range(7, 12))]
ONE = [story(1)]

WHOLE = (
    "Backlog (5)\n"
    "  S-0001  []  title 1\n"
    "  S-0002  []  title 2\n"
    "  S-0003  []  title 3\n"
    "  S-0004  []  title 4\n"
    "  S-0005  []  title 5\n"
    "In Progress (0/3)\n"
    "Completed (0)\n"
)
SHORT = (
    "Backlog (5)\n  S-0001  []  title 1\n  ... 4 more\n  1 can start\n  next S-0001\n"
    "In Progress (0/3)\nCompleted (0)\n"
)


def head(cwd: Path) -> str:
    """The head of the frame watch draws after FIVE in cwd: none of five completed, the record."""
    return f"0/5 W  2026-01-01 00:00:05+00:00\nrecord: {cwd / '.fgraph'}\n"


def unwaiting(argv: Sequence[str], cwd: Path, at: datetime) -> Outcome:
    """Run the command at that time in cwd, a watch that never waits."""
    return fgraph(argv, cwd, at, wait=lambda _: None, load_config=read_config)


def after(
    cwd: Path, argvs: Sequence[Sequence[str]], last: Sequence[str], cut_at_one: bool = False
) -> Outcome:
    """Run each command in cwd a second after the one before, then the last; its outcome.

    With cut_at_one the Backlog lists one line, as it did before its default was five.
    """
    for seconds, argv in enumerate(argvs):
        unwaiting(argv, cwd, START + timedelta(seconds=seconds))
    if cut_at_one:
        (cwd / ".fgraph" / "config.toml").write_text("[status]\nbacklog = 1\n")
    return unwaiting(last, cwd, START + timedelta(seconds=len(argvs)))


def pair(listed: Outcome) -> tuple[int, str]:
    """The exit status and the output of a run, the two facts of one behavior."""
    return listed.status, listed.out


def test_status_lists_the_first_line_of_the_backlog_alone(tmp_path: Path) -> None:
    assert pair(after(tmp_path, FIVE, ["status"], cut_at_one=True)) == (0, SHORT)


def test_watch_lists_the_first_line_of_the_backlog_alone(tmp_path: Path) -> None:
    listed = after(tmp_path, FIVE, ["watch", "--count", "1"], cut_at_one=True)
    assert pair(listed) == (0, head(tmp_path) + SHORT)


def test_status_counts_the_next_to_start_the_top_leaves_out_and_does_not_list_it(
    tmp_path: Path,
) -> None:
    listed = after(tmp_path, WAITING, ["status"], cut_at_one=True)
    assert listed.out.splitlines()[1:6] == [
        "~ S-0001  []  title 1",
        "  -- depends on S-0002",
        "  ... 4 more",
        "  1 can start",
        "  next S-0002",
    ]


def test_status_backlog_lists_the_whole_backlog(tmp_path: Path) -> None:
    assert pair(after(tmp_path, FIVE, ["status", "--backlog"])) == (0, WHOLE)


def test_watch_backlog_lists_the_whole_backlog(tmp_path: Path) -> None:
    listed = after(tmp_path, FIVE, ["watch", "--backlog", "--count", "1"])
    assert pair(listed) == (0, head(tmp_path) + WHOLE)


def test_status_backlog_leaves_completed_at_its_top_five(tmp_path: Path) -> None:
    listed = after(tmp_path, BESIDE, ["status", "--backlog"])
    lines = listed.out.splitlines()
    assert lines[lines.index("Completed (6)") :] == [
        "Completed (6)",
        "  S-0006  abc1236  title 6",
        "  S-0005  abc1235  title 5",
        "  S-0004  abc1234  title 4",
        "  S-0003  abc1233  title 3",
        "  S-0002  abc1232  title 2",
        "  ... 1 more",
    ]


def test_status_all_lists_the_whole_backlog(tmp_path: Path) -> None:
    assert pair(after(tmp_path, FIVE, ["status", "--all"])) == (0, WHOLE)


def test_watch_all_lists_the_whole_backlog(tmp_path: Path) -> None:
    listed = after(tmp_path, FIVE, ["watch", "--all", "--count", "1"])
    assert pair(listed) == (0, head(tmp_path) + WHOLE)


def test_status_json_lists_every_item_of_the_backlog(tmp_path: Path) -> None:
    listed = after(tmp_path, FIVE, ["status", "--format", "json"])
    buckets = {bucket["name"]: bucket["items"] for bucket in json.loads(listed.out)["buckets"]}
    assert len(buckets["backlog"]) == 5


def test_status_lists_a_backlog_of_one_line_with_no_more_line(tmp_path: Path) -> None:
    assert after(tmp_path, ONE, ["status"]).out == (
        "Backlog (1)\n  S-0001  []  title 1\nIn Progress (0/3)\nCompleted (0)\n"
    )
