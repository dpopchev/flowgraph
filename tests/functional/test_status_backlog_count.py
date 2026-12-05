"""The criterion of S-0198: a Feature of the Backlog is listed as [n W], not as 0/n W.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command one second after the one before it.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(strict=True, reason="S-0198: the Backlog lists a Feature as 0/2 W")
RECORD = [
    ["add", "feature", "a feature title", "--criterion", "a criterion"],
    ["add", "story", "title 1", *CRITERION, "--parent", "F-0001"],
    ["add", "story", "title 2", *CRITERION, "--parent", "F-0001"],
    ["add", "story", "title 3", *CRITERION],
    ["add", "task", "a task title", "--parent", "S-0003", "--output", "an output"],
    ["add", "task", "a task title", "--parent", "S-0003", "--output", "an output"],
    ["add", "task", "a task title", "--parent", "S-0003", "--output", "an output"],
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, at: datetime) -> Outcome:
    """Run the command at that time in cwd, whose record is `.fgraph/`, on the files of it."""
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
        now=lambda: at,
    )
    return Outcome(status, "".join(out), "".join(err))


def after(cwd: Path, argvs: Sequence[Sequence[str]], last: Sequence[str]) -> Outcome:
    """Run each command in cwd a second after the one before, then the last; its outcome."""
    for seconds, argv in enumerate(argvs):
        fgraph(argv, cwd, START + timedelta(seconds=seconds))
    return fgraph(last, cwd, START + timedelta(seconds=len(argvs)))


def line_of(out: str, item: str) -> str:
    """The line that lists that item, found by its id."""
    return next(line for line in out.splitlines() if item in line)


STATUS = ["status", "--backlog"]
WATCH = ["watch", "--backlog", "--count", "1"]


@XFAIL
@pytest.mark.parametrize("argv", [STATUS, WATCH])
def test_a_feature_of_the_backlog_is_listed_with_its_work_items_in_brackets(
    tmp_path: Path, argv: list[str]
) -> None:
    listed = after(tmp_path, RECORD, argv)
    assert line_of(listed.out, "F-0001") == "  F-0001  [2 W]  a feature title"


@XFAIL
@pytest.mark.parametrize("argv", [STATUS, WATCH])
def test_no_line_of_a_feature_of_the_backlog_shows_progress(tmp_path: Path, argv: list[str]) -> None:
    listed = after(tmp_path, RECORD, argv)
    assert "0/2 W" not in listed.out


@pytest.mark.parametrize("argv", [STATUS, WATCH])
def test_a_work_item_of_three_tasks_in_the_backlog_is_listed_in_brackets(
    tmp_path: Path, argv: list[str]
) -> None:
    listed = after(tmp_path, RECORD, argv)
    assert line_of(listed.out, "S-0003") == "  S-0003  [3 T]  title 3"


def test_the_json_of_status_keeps_the_progress_of_the_feature(tmp_path: Path) -> None:
    listed = after(tmp_path, RECORD, ["status", "--format", "json"])
    items = json.loads(listed.out)["buckets"][0]["items"]
    feature = next(item for item in items if item["id"] == "F-0001")
    assert feature["progress"] == {"completed": 0, "total": 2}
