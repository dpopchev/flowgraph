"""The criterion of S-0199: the line of what a work item in Backlog depends on opens with `--`.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ARGVS = [["status", "--backlog"], ["watch", "--backlog", "--count", "1"]]


def later() -> datetime:
    """An hour after the record was written."""
    return START + timedelta(hours=1)


def at_clock(argv: Sequence[str], cwd: Path, now: Callable[[], datetime]) -> Outcome:
    """Run the command in cwd at the clock now, waiting for nothing, on no terminal."""
    return fgraph(argv, cwd, now=now, wait=lambda _: None, width=lambda: None, height=lambda: None)


def record(cwd: Path, argvs: Sequence[Sequence[str]]) -> Path:
    """Run each command in cwd a second after the one before; the directory."""
    for seconds, argv in enumerate(argvs):
        moment = START + timedelta(seconds=seconds)
        at_clock(argv, cwd, lambda moment=moment: moment)
    return cwd


def below(out: str, id: str) -> list[str]:
    """The two lines from the line that holds the id of the work item."""
    lines = out.splitlines()
    index = next(i for i, line in enumerate(lines) if f"{id} " in line)
    return lines[index : index + 2]


@pytest.fixture
def waiting(tmp_path: Path) -> Path:
    return record(
        tmp_path,
        [
            ["add", "story", "title 1", *CRITERION],
            ["add", "story", "title 2", *CRITERION],
            ["amend", "S-0002", "--depends-on", "S-0001"],
        ],
    )


@pytest.mark.parametrize("argv", ARGVS)
def test_the_line_of_what_an_item_depends_on_opens_with_two_dashes(
    waiting: Path, argv: list[str]
) -> None:
    assert below(at_clock(argv, waiting, later).out, "S-0002") == [
        "~ S-0002  []  title 2",
        "  -- depends on S-0001",
    ]


@pytest.mark.parametrize("argv", ARGVS)
def test_no_line_of_the_output_is_the_dependency_without_dashes(
    waiting: Path, argv: list[str]
) -> None:
    lines = at_clock(argv, waiting, later).out.splitlines()
    assert [line for line in lines if line.strip().startswith("depends on")] == []


@pytest.mark.parametrize("argv", ARGVS)
def test_the_line_of_a_waiting_item_still_starts_with_its_mark(
    waiting: Path, argv: list[str]
) -> None:
    assert below(at_clock(argv, waiting, later).out, "S-0002")[0].startswith("~ ")
