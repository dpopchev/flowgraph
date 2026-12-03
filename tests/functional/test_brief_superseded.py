"""The criterion of S-0172: fgraph brief tells a line superseded since the start of the work item.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so a --governs path is kept as given. Each command runs at its own
time, given as an argument.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOTED = datetime(2026, 1, 1, tzinfo=UTC)
STARTED = datetime(2026, 1, 2, 9, 0, tzinfo=UTC)
LATER = datetime(2026, 1, 3, 9, 0, tzinfo=UTC)
STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "changed: src/gate.py holds the gate",
]
OLD = "the gate holds a state"
NEW = "the gate holds no state"
FIRST = ["note", "S-0001", "--decision", OLD, "--governs", "src/gate.py"]
SUPERSEDING = [
    "note",
    "S-0001",
    "--decision",
    NEW,
    "--governs",
    "src/gate.py",
    "--supersedes",
    "S-0001#1",
]
START = ["start", "S-0001"]
START_TASK = ["start", "T-0001"]
COMPLETE_TASK = ["complete", "T-0001"]
COMPLETE = ["complete", "S-0001"]
BRIEF = ["brief", "S-0001"]
BRIEF_JSON = ["brief", "S-0001", "--format", "json"]
HEADING = "Superseded since its start"
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0172: a brief says nothing of a line superseded since the start"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, now: datetime) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record, at now."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: now,
            open_git=lambda _: None,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *steps: tuple[Sequence[str], datetime]) -> Outcome:
    """Run each command at its time in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, now) for argv, now in steps]
    return outcomes[-1]


def started(cwd: Path) -> Outcome:
    """A record whose S-0001 started at STARTED, a line superseded by another noted at LATER."""
    return runs(
        cwd,
        (STORY, NOTED),
        (TASK, NOTED),
        (FIRST, NOTED),
        (START, STARTED),
        (SUPERSEDING, LATER),
    )


def brief_out(cwd: Path) -> str:
    """The text of the brief of S-0001, read at LATER."""
    return runs(cwd, (BRIEF, LATER)).out


def test_the_brief_of_a_started_record_exits_0(tmp_path: Path) -> None:
    started(tmp_path)
    assert runs(tmp_path, (BRIEF, LATER)).status == 0


@XFAIL
def test_the_brief_tells_the_line_superseded_since_the_start(tmp_path: Path) -> None:
    started(tmp_path)
    assert f"{HEADING}\n  S-0001#1 superseded by S-0001#2 on 2026-01-03\n" in brief_out(tmp_path)


@XFAIL
def test_the_section_comes_right_after_governed_by(tmp_path: Path) -> None:
    started(tmp_path)
    assert f"Governed by\n  decision  2026-01-03  S-0001  {NEW}\n{HEADING}\n" in brief_out(tmp_path)


@XFAIL
def test_the_json_brief_holds_the_superseded_line(tmp_path: Path) -> None:
    started(tmp_path)
    document = json.loads(runs(tmp_path, (BRIEF_JSON, LATER)).out)
    assert document["superseded"] == [
        {"new": "S-0001#2", "noted": "2026-01-03T09:00:00+00:00", "old": "S-0001#1"}
    ]


def test_a_supersede_noted_before_the_start_is_not_told(tmp_path: Path) -> None:
    runs(
        tmp_path,
        (STORY, NOTED),
        (TASK, NOTED),
        (FIRST, NOTED),
        (SUPERSEDING, NOTED),
        (START, STARTED),
    )
    assert HEADING not in brief_out(tmp_path)


def test_a_work_item_in_backlog_is_told_nothing(tmp_path: Path) -> None:
    runs(tmp_path, (STORY, NOTED), (TASK, NOTED), (FIRST, NOTED), (SUPERSEDING, LATER))
    assert HEADING not in brief_out(tmp_path)


def test_a_completed_work_item_is_told_nothing(tmp_path: Path) -> None:
    runs(
        tmp_path,
        (STORY, NOTED),
        (TASK, NOTED),
        (FIRST, NOTED),
        (START, STARTED),
        (START_TASK, STARTED),
        (COMPLETE_TASK, STARTED),
        (COMPLETE, STARTED),
        (SUPERSEDING, LATER),
    )
    assert HEADING not in brief_out(tmp_path)
