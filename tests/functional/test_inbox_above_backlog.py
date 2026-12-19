"""The criterion of S-0204: fgraph status, a frame of fgraph watch and fgraph context list the notes
of local/inbox above the Backlog.

Run end to end on a record in a temporary directory, through the file adapters of the package.
The inbox is the folder local/inbox beside the `.fgraph` directory the run reads.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import (
    Effects,
    fgraph,
    fgraph_on_fake,
    mcp_session,
    read_config_lifted,
)
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
COMMANDS = [["status"], ["watch", "--count", "1"], ["context"]]
NOTES = ["2026-12-01-flowgraph-a.md", "2026-12-01-flowgraph-b.md"]

NO_TERMINAL: Effects = {"wait": lambda _: None, "width": lambda: None, "height": lambda: None}


def record(cwd: Path) -> Path:
    """Add one Story to the record of cwd, so the Backlog has a heading to stand above."""
    fgraph(["add", "story", "title 1", *CRITERION], cwd, **NO_TERMINAL)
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


@pytest.mark.parametrize("argv", COMMANDS)
def test_the_two_notes_are_listed_under_their_heading_above_the_backlog(
    two_notes: Path, argv: list[str]
) -> None:
    shown = block(fgraph(argv, two_notes, **NO_TERMINAL).out)
    assert shown[:3] == ["Inbox (2)", f"  {NOTES[0]}", f"  {NOTES[1]}"] and "Backlog (" in shown[3]


@pytest.mark.parametrize("argv", COMMANDS)
def test_no_line_starts_with_inbox_with_no_local_inbox(tmp_path: Path, argv: list[str]) -> None:
    record(tmp_path)
    lines = fgraph(argv, tmp_path, **NO_TERMINAL).out.splitlines()
    assert not any(line.startswith("Inbox") for line in lines)


@pytest.mark.parametrize("argv", COMMANDS)
def test_no_line_starts_with_inbox_with_an_empty_local_inbox(
    tmp_path: Path, argv: list[str]
) -> None:
    record(tmp_path)
    (tmp_path / "local" / "inbox").mkdir(parents=True)
    lines = fgraph(argv, tmp_path, **NO_TERMINAL).out.splitlines()
    assert not any(line.startswith("Inbox") for line in lines)


def test_status_as_json_is_the_same_bytes_with_the_notes(tmp_path: Path) -> None:
    record(tmp_path)
    before = fgraph(["status", "--format", "json"], tmp_path, **NO_TERMINAL).out
    write_notes(tmp_path)
    after = fgraph(["status", "--format", "json"], tmp_path, **NO_TERMINAL).out
    assert after == before


def test_a_dot_file_beside_the_notes_is_on_no_line_of_status(two_notes: Path) -> None:
    (two_notes / "local" / "inbox" / ".hidden").write_text("a file")
    lines = fgraph(["status"], two_notes, **NO_TERMINAL).out.splitlines()
    assert not any(".hidden" in line for line in lines)


CRITERION_ON_GIT = ("--given", "a state", "--when", "an action", "--then", "another")
CHECKOUT_NOTE = "2026-01-01-checkout.md"
WORKTREE_NOTE = "2026-01-02-worktree.md"
UNCHECKED: Effects = {"run_check": lambda command, directory: 0}


def on_fake(argv: list[str], cwd: Path, repo: FakeGit, *, record: bool = True) -> str:
    """The output of the command in cwd on the fake git of the test; record makes its .fgraph."""
    return fgraph_on_fake(argv, cwd, repo, record=record, **UNCHECKED).out


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def started(repo: FakeGit) -> Path:
    """The checkout of main, the development on, a note in its inbox and S-0001 started."""
    path = repo.checkout
    config = path / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    on_fake(["add", "story", "first title", *CRITERION_ON_GIT], path, repo)
    on_fake(
        [
            "add",
            "task",
            "a task title",
            "--parent",
            "S-0001",
            "--output",
            "changed: src/a.py",
            "--check",
            "true",
        ],
        path,
        repo,
    )
    write_notes_of_one(path, CHECKOUT_NOTE)
    on_fake(["start", "S-0001"], path, repo)
    return path


@pytest.fixture
def worktree(started: Path, tmp_path: Path) -> Path:
    """The worktree of S-0001, holding a note of its own in local/inbox."""
    path = tmp_path / "project.worktrees" / "S-0001-first-title"
    write_notes_of_one(path, WORKTREE_NOTE)
    return path


def write_notes_of_one(cwd: Path, name: str) -> None:
    """Write one note into local/inbox beside the `.fgraph` of cwd."""
    folder = cwd / "local" / "inbox"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("a note")


def test_status_in_a_worktree_lists_the_note_of_the_checkout_of_main(
    worktree: Path, repo: FakeGit
) -> None:
    lines = on_fake(["status"], worktree, repo, record=False).splitlines()
    assert lines[:2] == ["Inbox (1)", f"  {CHECKOUT_NOTE}"]


def test_context_in_a_worktree_lists_the_note_of_the_checkout_of_main(
    worktree: Path, repo: FakeGit
) -> None:
    lines = on_fake(["context"], worktree, repo, record=False).splitlines()
    assert lines[:2] == ["Inbox (1)", f"  {CHECKOUT_NOTE}"]


def test_the_mcp_context_in_a_worktree_lists_the_note_of_the_checkout_of_main(
    worktree: Path, repo: FakeGit
) -> None:
    call = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "context", "arguments": {"directory": str(worktree)}},
    }
    initialize = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "a-client", "version": "1"},
        },
    }
    messages = "".join(json.dumps(line) + "\n" for line in (initialize, call))
    session = mcp_session(
        messages,
        worktree,
        open_git=repo.open_git,
        load_config=read_config_lifted,
    )
    assert f"Inbox (1)\\n  {CHECKOUT_NOTE}" in session.out


def test_context_in_a_worktree_lists_no_inbox_when_the_checkout_of_main_has_none(
    started: Path, worktree: Path, repo: FakeGit
) -> None:
    (started / "local" / "inbox" / CHECKOUT_NOTE).unlink()
    lines = on_fake(["context"], worktree, repo, record=False).splitlines()
    assert not any(line.startswith("Inbox") for line in lines)
