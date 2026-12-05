"""The criterion of S-0199: the line of what a work item in Backlog depends on opens with `--`.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0199: the line of what an item depends on opens with nothing"
)
ARGVS = [["status", "--backlog"], ["watch", "--backlog", "--count", "1"]]


def later() -> datetime:
    """An hour after the record was written."""
    return START + timedelta(hours=1)


def fgraph(argv: Sequence[str], cwd: Path, now: Callable[[], datetime]) -> str:
    """Run the command in cwd on the files of `.fgraph/`, its clock the callable now; its output."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        out.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=now,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )
    return "".join(out)


def record(cwd: Path, argvs: Sequence[Sequence[str]]) -> Path:
    """Run each command in cwd a second after the one before; the directory."""
    for seconds, argv in enumerate(argvs):
        moment = START + timedelta(seconds=seconds)
        fgraph(argv, cwd, lambda moment=moment: moment)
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
@XFAIL
def test_the_line_of_what_an_item_depends_on_opens_with_two_dashes(
    waiting: Path, argv: list[str]
) -> None:
    assert below(fgraph(argv, waiting, later), "S-0002") == [
        "~ S-0002  []  title 2",
        "  -- depends on S-0001",
    ]


@pytest.mark.parametrize("argv", ARGVS)
@XFAIL
def test_no_line_of_the_output_is_the_dependency_without_dashes(
    waiting: Path, argv: list[str]
) -> None:
    lines = fgraph(argv, waiting, later).splitlines()
    assert "  depends on S-0001" not in lines


@pytest.mark.parametrize("argv", ARGVS)
def test_the_line_of_a_waiting_item_still_starts_with_its_mark(
    waiting: Path, argv: list[str]
) -> None:
    assert below(fgraph(argv, waiting, later), "S-0002")[0].startswith("~ ")
