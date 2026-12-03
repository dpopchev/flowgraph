"""The criterion of S-0171: a record whose knowledge lines supersede one another in a cycle.

A cycle of supersedes is closed by a hand edit or a merge, never by a command, so the fixture
writes the cycle into the file fgraph wrote. Every command that reads the record exits with 2 and
one line naming the file and the cycle, and a write leaves every file as it was. Run end to end on
a record in a temporary directory, through the file adapters of the package.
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
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0171: no check reads the supersedes of the knowledge lines"
)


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
WITHIN_EDIT = replacing(FIRST_LINE, FIRST_LINE + 'supersedes = ["S-0001#2"]\n')
WITHIN = [("items/S-0001.toml", WITHIN_EDIT)]
BETWEEN = [("items/S-0001.toml", replacing(FIRST_LINE, FIRST_LINE + 'supersedes = ["S-0002#1"]\n'))]
WITH_FEATURE = [
    (
        "items/F-0001.toml",
        replacing(
            'text = "a line of the feature",',
            'text = "a line of the feature", supersedes = ["S-0001#2"],',
        ),
    ),
    (
        "items/S-0001.toml",
        replacing('    "S-0001#1",\n]', '    "S-0001#1",\n    "F-0001#1",\n]'),
    ),
]
ITSELF = [("items/S-0001.toml", replacing(FIRST_LINE, FIRST_LINE + 'supersedes = ["S-0001#1"]\n'))]

CYCLES = [
    pytest.param(
        WITHIN,
        "S-0001#1 -> S-0001#2 -> S-0001#1",
        "items/S-0001.toml",
        marks=XFAIL,
        id="within-an-item",
    ),
    pytest.param(
        BETWEEN,
        "S-0001#1 -> S-0002#1 -> S-0001#1",
        "items/S-0001.toml",
        marks=XFAIL,
        id="between-items",
    ),
    pytest.param(
        WITH_FEATURE,
        "F-0001#1 -> S-0001#2 -> F-0001#1",
        "items/F-0001.toml",
        marks=XFAIL,
        id="with-a-feature",
    ),
    pytest.param(
        ITSELF,
        "S-0001#1 -> S-0001#1",
        "items/S-0001.toml",
        marks=XFAIL,
        id="itself",
    ),
]


@pytest.mark.parametrize(("edits", "cycle", "named"), CYCLES)
def test_status_of_a_cycle_of_supersedes_exits_with_two_naming_the_file_and_the_cycle(
    edits: list[tuple[str, Callable[[str], str]]], cycle: str, named: str, record: Path
) -> None:
    for name, edit in edits:
        broken(record, name, edit)
    status, err = fgraph(["status"], record.parent)
    assert (status, err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: {record / named}: supersedes closes a cycle: {cycle}"],
    )


WITHIN_READS = [
    pytest.param(["show", "S-0001"], id="show"),
    pytest.param(["knowledge"], id="knowledge"),
    pytest.param(["brief", "S-0001"], id="brief"),
]


@pytest.mark.parametrize("argv", WITHIN_READS)
@XFAIL
def test_each_read_of_a_cycle_within_an_item_exits_with_two_naming_the_file_and_the_cycle(
    argv: list[str], record: Path
) -> None:
    broken(record, "items/S-0001.toml", WITHIN_EDIT)
    status, err = fgraph(argv, record.parent)
    assert (status, err.splitlines()[-1:]) == (
        2,
        [
            f"fgraph: error: {record / 'items/S-0001.toml'}: "
            "supersedes closes a cycle: S-0001#1 -> S-0001#2 -> S-0001#1"
        ],
    )


@XFAIL
def test_a_write_of_a_record_with_a_cycle_within_an_item_leaves_every_file_as_it_was(
    record: Path,
) -> None:
    broken(record, "items/S-0001.toml", WITHIN_EDIT)
    held = files_of(record)
    fgraph(["add", "story", "another title", *CRITERION], record.parent)
    assert files_of(record) == held


def test_status_of_a_record_whose_supersedes_form_a_chain_without_a_cycle_exits_with_zero(
    record: Path,
) -> None:
    assert fgraph(["status"], record.parent)[0] == 0
