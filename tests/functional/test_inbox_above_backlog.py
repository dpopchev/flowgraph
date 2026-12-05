"""The criterion of S-0204: fgraph status, a frame of fgraph watch and fgraph context list the notes
of local/inbox above the Backlog.

Run end to end on a record in a temporary directory, through the file adapters of the package.
The inbox is the folder local/inbox beside the `.fgraph` directory the run reads.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0204: status and watch show nothing of local/inbox"
)
COMMANDS = [["status"], ["watch", "--count", "1"], ["context"]]
NOTES = ["2026-12-01-flowgraph-a.md", "2026-12-01-flowgraph-b.md"]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on the files of `.fgraph/`, its clock fixed at NOW."""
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
        now=lambda: NOW,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )
    return Outcome(status, "".join(out), "".join(err))


def record(cwd: Path) -> Path:
    """Add one Story to the record of cwd, so the Backlog has a heading to stand above."""
    fgraph(["add", "story", "title 1", *CRITERION], cwd)
    return cwd


def write_notes(cwd: Path) -> Path:
    """Write the two notes of local/inbox beside the `.fgraph` of cwd; the folder."""
    folder = cwd / "local" / "inbox"
    folder.mkdir(parents=True, exist_ok=True)
    for name in NOTES:
        (folder / name).write_text("a note")
    return folder


def block(out: str) -> list[str]:
    """The four lines from the line that holds 'Inbox (2)': the heading, two notes, the Backlog."""
    lines = out.splitlines()
    starts = [index for index, line in enumerate(lines) if "Inbox (2)" in line]
    return lines[starts[0] : starts[0] + 4] if starts else []


@pytest.fixture
def two_notes(tmp_path: Path) -> Path:
    write_notes(tmp_path)
    return record(tmp_path)


@XFAIL
@pytest.mark.parametrize("argv", COMMANDS)
def test_the_two_notes_are_listed_under_their_heading_above_the_backlog(
    two_notes: Path, argv: list[str]
) -> None:
    shown = block(fgraph(argv, two_notes).out)
    assert shown[:3] == ["Inbox (2)", f"  {NOTES[0]}", f"  {NOTES[1]}"] and "Backlog (" in shown[3]


@pytest.mark.parametrize("argv", COMMANDS)
def test_no_line_starts_with_inbox_with_no_local_inbox(tmp_path: Path, argv: list[str]) -> None:
    record(tmp_path)
    lines = fgraph(argv, tmp_path).out.splitlines()
    assert not any(line.startswith("Inbox") for line in lines)


@pytest.mark.parametrize("argv", COMMANDS)
def test_no_line_starts_with_inbox_with_an_empty_local_inbox(
    tmp_path: Path, argv: list[str]
) -> None:
    record(tmp_path)
    (tmp_path / "local" / "inbox").mkdir(parents=True)
    lines = fgraph(argv, tmp_path).out.splitlines()
    assert not any(line.startswith("Inbox") for line in lines)


def test_status_as_json_is_the_same_bytes_with_the_notes(tmp_path: Path) -> None:
    record(tmp_path)
    before = fgraph(["status", "--format", "json"], tmp_path).out
    write_notes(tmp_path)
    after = fgraph(["status", "--format", "json"], tmp_path).out
    assert after == before


def test_a_dot_file_beside_the_notes_is_on_no_line_of_status(two_notes: Path) -> None:
    (two_notes / "local" / "inbox" / ".hidden").write_text("a file")
    lines = fgraph(["status"], two_notes).out.splitlines()
    assert not any(".hidden" in line for line in lines)
