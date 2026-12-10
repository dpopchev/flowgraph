"""The criterion of S-0219: `fgraph flow` prints the throughput and the cycle time of the record.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command at a clock of its own. The read is at NOW. `S-0003` is started and completed five
minutes apart nine days before NOW, in the window `1 week ago`; `S-0001` is started six days
before NOW and completed a day later (cycle 1d); `S-0002` is started four days before NOW and
completed two hours later (cycle 2h), both in `this week`. One Story is left in Backlog and one
is removed. So the windows hold 2, 1, 0, 0 and the cycles are 5m, 2h and 1d, the median 2h.
Two terms are added, `alpha-term` this week and `beta-term` a week ago; a finding is noted on
`S-0001` a week and two days ago, and a decision supersedes it two days ago. So the terms hold
1, 1, 0, 0, the lines noted 1, 1, 0, 0 and the lines superseded 1, 0, 0, 0.
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

NOW = datetime(2026, 3, 1, tzinfo=UTC)
DAY = timedelta(days=1)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_TASK = ["add", "task", "a task title", "--output", "an output"]


def configured(argv: Sequence[str], cwd: Path, at: datetime) -> Outcome:
    """Run the command at that time in cwd on a record whose config is read from its file."""
    return fgraph(argv, cwd, at, load_config=read_config)


def story(number: int, started: datetime, took: timedelta) -> list[tuple[datetime, list[str]]]:
    """The commands that start the Story of that number and its Task, then complete both."""
    item, task = f"S-{number:04}", f"T-{number:04}"
    done = started + took
    return [
        (started, ["start", item]),
        (started, ["start", task]),
        (done, ["complete", task]),
        (done, ["complete", item]),
    ]


def build(cwd: Path) -> None:
    """Build the record: three Stories completed, one in Backlog, one removed."""
    created = NOW - 10 * DAY
    steps = [(created, ["add", "story", f"title {number}", *CRITERION]) for number in range(1, 6)]
    steps += [(created, [*ADD_TASK, "--parent", f"S-{number:04}"]) for number in range(1, 4)]
    steps += [
        *story(3, NOW - 9 * DAY, timedelta(minutes=5)),
        *story(1, NOW - 6 * DAY, DAY),
        *story(2, NOW - 4 * DAY, timedelta(hours=2)),
        (NOW - 2 * DAY, ["remove", "S-0005", "--reason", "not wanted"]),
        (NOW - 2 * DAY, ["add", "term", "alpha-term", "--means", "a word"]),
        (NOW - 8 * DAY, ["add", "term", "beta-term", "--means", "another word"]),
        (NOW - 9 * DAY, ["note", "S-0001", "--finding", "a finding"]),
        (NOW - 2 * DAY, ["note", "S-0001", "--decision", "a decision", "--supersedes", "S-0001#1"]),
    ]
    for at, argv in steps:
        configured(argv, cwd, at)


@pytest.fixture(scope="module")
def cwd(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("flow")
    build(path)
    return path


def flow(cwd: Path, *argv: str) -> Outcome:
    """Run `fgraph flow` with the arguments at NOW in cwd."""
    return configured(["flow", *argv], cwd, NOW)


def test_the_text_lists_the_windows_of_four_weeks(cwd: Path) -> None:
    assert flow(cwd).out.splitlines()[:5] == [
        "throughput, completed per week, last 4 weeks",
        "  this week  2  terms 1  noted 1  superseded 1",
        "  1 week ago  1  terms 1  noted 1  superseded 0",
        "  2 weeks ago  0  terms 0  noted 0  superseded 0",
        "  3 weeks ago  0  terms 0  noted 0  superseded 0",
    ]


def test_weeks_two_lists_two_windows(cwd: Path) -> None:
    assert flow(cwd, "--weeks", "2").out.splitlines()[:3] == [
        "throughput, completed per week, last 2 weeks",
        "  this week  2  terms 1  noted 1  superseded 1",
        "  1 week ago  1  terms 1  noted 1  superseded 0",
    ]


def test_the_text_lists_the_median_and_the_longest_cycle(cwd: Path) -> None:
    assert flow(cwd).out.splitlines()[5:] == [
        "cycle time, last 10 completed work items",
        "  median 2h, longest 1d (S-0001)",
    ]


def test_last_one_takes_the_newest_completed_alone(cwd: Path) -> None:
    assert flow(cwd, "--last", "1").out.splitlines()[-1] == "  median 2h, longest 2h (S-0002)"


def test_the_document_holds_the_same_numbers(cwd: Path) -> None:
    assert json.loads(flow(cwd, "--format", "json").out) == {
        "cycle": {
            "count": 3,
            "longest": {"id": "S-0001", "seconds": 86400},
            "median_seconds": 7200,
        },
        "knowledge": {
            "noted": {"weeks": [1, 1, 0, 0]},
            "superseded": {"weeks": [1, 0, 0, 0]},
        },
        "terms": {"weeks": [1, 1, 0, 0]},
        "throughput": {"weeks": [2, 1, 0, 0]},
    }


def test_the_keys_of_the_document_are_sorted(cwd: Path) -> None:
    out = flow(cwd, "--format", "json").out
    assert out.index('"cycle"') < out.index('"throughput"')


def test_an_empty_record_prints_no_median_and_no_longest(tmp_path: Path) -> None:
    assert flow(tmp_path).out.splitlines()[-1] == "  median none, longest none"


def test_an_empty_record_holds_null_in_the_document(tmp_path: Path) -> None:
    cycle = json.loads(flow(tmp_path, "--format", "json").out)["cycle"]
    assert cycle == {"count": 0, "longest": None, "median_seconds": None}


def test_weeks_zero_exits_two(cwd: Path) -> None:
    refused = flow(cwd, "--weeks", "0")
    assert (refused.status, bool(refused.err)) == (2, True)


def test_weeks_zero_names_the_word(cwd: Path) -> None:
    assert "0" in flow(cwd, "--weeks", "0").err


def test_format_xml_exits_two(cwd: Path) -> None:
    refused = flow(cwd, "--format", "xml")
    assert (refused.status, bool(refused.err)) == (2, True)


def test_format_xml_names_the_word(cwd: Path) -> None:
    assert "xml" in flow(cwd, "--format", "xml").err


def test_status_prints_the_same_before_and_after_a_flow_run(cwd: Path) -> None:
    before = configured(["status"], cwd, NOW).out
    flow(cwd)
    assert configured(["status"], cwd, NOW).out == before
