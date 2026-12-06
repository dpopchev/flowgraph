"""The criterion of S-0219: `fgraph flow` prints the throughput and the cycle time of the record.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command at a clock of its own. The read is at NOW. `S-0003` is started and completed five
minutes apart nine days before NOW, in the window `1 week ago`; `S-0001` is started six days
before NOW and completed a day later (cycle 1d); `S-0002` is started four days before NOW and
completed two hours later (cycle 2h), both in `this week`. One Story is left in Backlog and one
is removed. So the windows hold 2, 1, 0, 0 and the cycles are 5m, 2h and 1d, the median 2h.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0219: fgraph has no flow command")
NOW = datetime(2026, 3, 1, tzinfo=UTC)
DAY = timedelta(days=1)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]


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
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            open_git=lambda _: None,
            now=lambda: at,
            load_config=read_config,
        )
    except SystemExit as refused:
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def story(number: int, started: datetime, took: timedelta) -> list[tuple[datetime, list[str]]]:
    """The commands that add the Story of that number with a Task, start it and complete both."""
    item, task = f"S-{number:04}", f"T-{number:04}"
    done = started + took
    return [
        (NOW - 10 * DAY, ["add", "story", f"title {number}", *CRITERION]),
        (NOW - 10 * DAY, [*ADD_TASK, "--parent", item]),
        (started, ["start", item]),
        (started, ["start", task]),
        (done, ["complete", task]),
        (done, ["complete", item]),
    ]


def build(cwd: Path) -> None:
    """Build the record: three Stories completed, one in Backlog, one removed."""
    nine = NOW - 9 * DAY
    steps = [
        *story(3, nine, timedelta(minutes=5)),
        *story(1, NOW - 6 * DAY, DAY),
        *story(2, NOW - 4 * DAY, timedelta(hours=2)),
        (NOW - 3 * DAY, ["add", "story", "title 4", *CRITERION]),
        (NOW - 3 * DAY, ["add", "story", "title 5", *CRITERION]),
        (NOW - 2 * DAY, ["remove", "S-0005", "--reason", "not wanted"]),
    ]
    for at, argv in steps:
        fgraph(argv, cwd, at)


@pytest.fixture(scope="module")
def cwd(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("flow")
    build(path)
    return path


def flow(cwd: Path, *argv: str) -> Outcome:
    """Run `fgraph flow` with the arguments at NOW in cwd."""
    return fgraph(["flow", *argv], cwd, NOW)


@XFAIL
def test_the_text_lists_the_windows_of_four_weeks(cwd: Path) -> None:
    assert flow(cwd).out.splitlines()[:5] == [
        "throughput, completed per week, last 4 weeks",
        "  this week  2",
        "  1 week ago  1",
        "  2 weeks ago  0",
        "  3 weeks ago  0",
    ]


@XFAIL
def test_weeks_two_lists_two_windows(cwd: Path) -> None:
    assert flow(cwd, "--weeks", "2").out.splitlines()[:3] == [
        "throughput, completed per week, last 2 weeks",
        "  this week  2",
        "  1 week ago  1",
    ]


@XFAIL
def test_the_text_lists_the_median_and_the_longest_cycle(cwd: Path) -> None:
    assert flow(cwd).out.splitlines()[5:] == [
        "cycle time, last 10 completed work items",
        "  median 2h, longest 1d (S-0001)",
    ]


@XFAIL
def test_last_one_takes_the_newest_completed_alone(cwd: Path) -> None:
    assert flow(cwd, "--last", "1").out.splitlines()[-1] == "  median 2h, longest 2h (S-0002)"


@XFAIL
def test_the_document_holds_the_same_numbers(cwd: Path) -> None:
    assert json.loads(flow(cwd, "--format", "json").out) == {
        "cycle": {
            "count": 3,
            "longest": {"id": "S-0001", "seconds": 86400},
            "median_seconds": 7200,
        },
        "throughput": {"weeks": [2, 1, 0, 0]},
    }


@XFAIL
def test_the_keys_of_the_document_are_sorted(cwd: Path) -> None:
    out = flow(cwd, "--format", "json").out
    assert out.index('"cycle"') < out.index('"throughput"')


@XFAIL
def test_an_empty_record_prints_no_median_and_no_longest(tmp_path: Path) -> None:
    assert flow(tmp_path).out.splitlines()[-1] == "  median none, longest none"


@XFAIL
def test_an_empty_record_holds_null_in_the_document(tmp_path: Path) -> None:
    cycle = json.loads(flow(tmp_path, "--format", "json").out)["cycle"]
    assert cycle == {"count": 0, "longest": None, "median_seconds": None}


@XFAIL
def test_weeks_zero_exits_two(cwd: Path) -> None:
    refused = flow(cwd, "--weeks", "0")
    assert (refused.status, bool(refused.err)) == (2, True)


@XFAIL
def test_weeks_zero_names_the_word(cwd: Path) -> None:
    assert "0" in flow(cwd, "--weeks", "0").err


@XFAIL
def test_format_xml_exits_two(cwd: Path) -> None:
    refused = flow(cwd, "--format", "xml")
    assert (refused.status, bool(refused.err)) == (2, True)


@XFAIL
def test_format_xml_names_the_word(cwd: Path) -> None:
    assert "xml" in flow(cwd, "--format", "xml").err


def test_status_prints_the_same_before_and_after_a_flow_run(cwd: Path) -> None:
    before = fgraph(["status"], cwd, NOW).out
    flow(cwd)
    assert fgraph(["status"], cwd, NOW).out == before
