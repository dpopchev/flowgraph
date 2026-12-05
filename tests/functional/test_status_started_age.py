"""The criterion of S-0217: In Progress is headed against limits.started and shows each age.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command at a clock of its own, development off.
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
DAY = timedelta(days=1)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
UNDER_FEATURE = ["--parent", "F-0001"]
LIMIT = ["config", "set", "limits.started", "3"]
BLOCK = ["block", "S-0002", "--reason", "no key", "--waiting-on", "developer"]
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0217: In Progress is headed by its count only and no line shows an age"
)
COMMANDS = [["status"], ["watch", "--count", "1"]]
AGE = re.compile(r"[0-9]+d  ")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, moment: datetime) -> Outcome:
    """Run the command in cwd on the files of `.fgraph/`, its clock always that moment."""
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
        now=lambda: moment,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )
    return Outcome(status, "".join(out), "".join(err))


def story(number: int) -> list[list[str]]:
    """The commands that add the Story of that number with one Task."""
    return [
        ["add", "story", f"title {number}", *CRITERION],
        [*ADD_TASK, "--parent", f"S-{number:04}"],
    ]


def record(
    cwd: Path,
    argvs: Sequence[Sequence[str]],
    clock: Callable[[int], datetime] = lambda _: START,
) -> Path:
    """Run each command in cwd at the clock of its position; the directory."""
    for position, argv in enumerate(argvs):
        fgraph(argv, cwd, clock(position))
    return cwd


def two_started(cwd: Path, limited: bool = True) -> Path:
    """S-0001 started at START and S-0002 two days later, the limit set or not."""
    argvs = [*([LIMIT] if limited else []), *story(1), *story(2), ["start", "S-0001"]]
    record(cwd, argvs)
    fgraph(["start", "S-0002"], cwd, START + 2 * DAY)
    return cwd


READ = START + 3 * DAY


def lines_of(cwd: Path, command: Sequence[str], moment: datetime = READ) -> list[str]:
    """The lines the command prints at that moment."""
    return fgraph(command, cwd, moment).out.splitlines()


@XFAIL
@pytest.mark.parametrize("command", COMMANDS)
def test_in_progress_is_headed_with_the_started_against_the_limit(
    tmp_path: Path, command: list[str]
) -> None:
    assert "In Progress (2/3)" in lines_of(two_started(tmp_path), command)


@XFAIL
@pytest.mark.parametrize("command", COMMANDS)
def test_a_work_item_started_three_days_ago_shows_3d(tmp_path: Path, command: list[str]) -> None:
    assert "  S-0001  0/1 T  3d  title 1" in lines_of(two_started(tmp_path), command)


@XFAIL
@pytest.mark.parametrize("command", COMMANDS)
def test_a_work_item_started_one_day_ago_shows_1d(tmp_path: Path, command: list[str]) -> None:
    assert "  S-0002  0/1 T  1d  title 2" in lines_of(two_started(tmp_path), command)


@XFAIL
def test_a_work_item_started_at_the_clock_shows_0d(tmp_path: Path) -> None:
    moment = START + 2 * DAY
    assert "  S-0002  0/1 T  0d  title 2" in lines_of(two_started(tmp_path), ["status"], moment)


@XFAIL
def test_a_blocked_work_item_is_not_counted_in_the_heading(tmp_path: Path) -> None:
    two_started(tmp_path)
    fgraph(BLOCK, tmp_path, START + 2 * DAY)
    assert "In Progress (1/3)" in lines_of(tmp_path, ["status"])


@XFAIL
def test_a_blocked_work_item_still_shows_its_age_behind_its_mark(tmp_path: Path) -> None:
    two_started(tmp_path)
    fgraph(BLOCK, tmp_path, START + 2 * DAY)
    assert "! S-0002  0/1 T  1d  title 2" in lines_of(tmp_path, ["status"])


UNDER = [
    LIMIT,
    ADD_FEATURE,
    ["add", "story", "title 1", *CRITERION, *UNDER_FEATURE],
    [*ADD_TASK, "--parent", "S-0001"],
    ["start", "F-0001"],
    ["start", "S-0001"],
]


@XFAIL
def test_a_started_work_item_under_a_feature_shows_its_age(tmp_path: Path) -> None:
    out = lines_of(record(tmp_path, UNDER), ["status"], START + DAY)
    assert [line for line in out if "S-0001" in line and "1d  " in line] != []


def test_the_line_of_a_feature_shows_no_age(tmp_path: Path) -> None:
    out = lines_of(record(tmp_path, UNDER), ["status"], START + DAY)
    assert [line for line in out if "F-0001" in line and AGE.search(line)] == []


@pytest.mark.parametrize("command", COMMANDS)
def test_with_no_limit_the_heading_is_the_plain_count(tmp_path: Path, command: list[str]) -> None:
    assert "In Progress (2)" in lines_of(two_started(tmp_path, limited=False), command)


@pytest.mark.parametrize("command", COMMANDS)
def test_with_no_limit_no_line_shows_an_age(tmp_path: Path, command: list[str]) -> None:
    out = lines_of(two_started(tmp_path, limited=False), command)
    assert [line for line in out if AGE.search(line)] == []


def test_the_json_of_status_holds_no_key_named_started_days(tmp_path: Path) -> None:
    printed = fgraph(["status", "--format", "json"], two_started(tmp_path), READ).out
    assert "started_days" not in json.dumps(json.loads(printed))


def test_the_json_of_status_holds_no_key_named_age(tmp_path: Path) -> None:
    printed = fgraph(["status", "--format", "json"], two_started(tmp_path), READ).out
    assert '"age"' not in json.dumps(json.loads(printed))
