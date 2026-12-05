"""The criterion of B-0074: a record whose supersedes names no line of the record is refused.

A supersedes naming a line that no line holds is written by a hand edit or a merge, never by a
command, so the fixture writes the ref into the file fgraph wrote. Every command that reads the
record exits with 2 and one line naming the file and the ref, and a write leaves every file as it
was. Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a", "--when", "b", "--then", "c")
BUILT = [
    ["add", "feature", "a feature", "--criterion", "a developer sees it"],
    ["add", "story", "a title", *CRITERION],
    ["add", "story", "a title", *CRITERION],
    ["note", "S-0001", "--finding", "the first line"],
    ["note", "S-0001", "--finding", "the second line", "--supersedes", "S-0001#1"],
    ["note", "S-0002", "--finding", "a third line", "--supersedes", "S-0001#1"],
    ["note", "F-0001", "--finding", "a line of the feature"],
]
XFAIL = pytest.mark.xfail(strict=True, reason="B-0074: a supersedes naming no line is let pass")


def fgraph(argv: list[str], cwd: Path) -> tuple[int, str]:
    """Run the command in cwd, whose record is `.fgraph/`: its exit status and error output."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        lambda _: None,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return status, "".join(err)


def replacing(old: str, new: str) -> Callable[[str], str]:
    """The edit that puts new for the first old of a file."""
    return lambda text: text.replace(old, new, 1)


def broken(record: Path, name: str, edit: Callable[[str], str]) -> Path:
    """Edit the file of the record of that name and give its path."""
    path = record / name
    path.write_text(edit(path.read_text(encoding="utf-8")), encoding="utf-8")
    return path


def files_of(record: Path) -> dict[Path, str]:
    """The text of every file of the record, by its path."""
    return {path: path.read_text(encoding="utf-8") for path in record.rglob("*") if path.is_file()}


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """The record of a Feature, two Stories and three lines, as fgraph wrote it."""
    for argv in BUILT:
        fgraph(argv, tmp_path)
    return tmp_path / ".fgraph"


FIRST_LINE = 'text = "the first line"\n'
DANGLING_EDIT = replacing(FIRST_LINE, FIRST_LINE + 'supersedes = ["S-0001#9"]\n')
DANGLING_ERROR = (
    "fgraph: error: {path}: supersedes names S-0001#9, which no line of the record holds"
)


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param(["status"], id="status", marks=XFAIL),
        pytest.param(["show", "S-0001"], id="show", marks=XFAIL),
        pytest.param(["knowledge"], id="knowledge", marks=XFAIL),
        pytest.param(["brief", "S-0001"], id="brief", marks=XFAIL),
    ],
)
def test_each_read_of_a_supersedes_naming_no_line_exits_with_two_naming_the_file_and_the_ref(
    argv: list[str], record: Path
) -> None:
    path = broken(record, "items/S-0001.toml", DANGLING_EDIT)
    status, err = fgraph(argv, record.parent)
    assert (status, err.splitlines()[-1:]) == (
        2,
        [DANGLING_ERROR.format(path=path)],
    )


@XFAIL
def test_a_write_of_a_record_with_a_supersedes_naming_no_line_leaves_every_file_as_it_was(
    record: Path,
) -> None:
    broken(record, "items/S-0001.toml", DANGLING_EDIT)
    held = files_of(record)
    status, _ = fgraph(["add", "story", "another title", *CRITERION], record.parent)
    assert (status, files_of(record)) == (2, held)
