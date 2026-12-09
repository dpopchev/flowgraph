"""Where a progress line is written with the development on: a started work item in its worktree.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
NOTE_ITEM = ["note", "S-0001", "--progress", "the parser is read"]
NOTE_TASK = ["note", "T-0001", "--progress", "red: 1 failed"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with one Task, started on its worktree branch."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


@pytest.fixture
def task_noted(worktree: Path, repo: FakeGit) -> Outcome:
    """The progress line of T-0001 noted in the worktree, once the Task is started there."""
    fgraph(["start", "T-0001"], worktree, repo)
    return fgraph(NOTE_TASK, worktree, repo)


@pytest.mark.parametrize("argv", [NOTE_ITEM, NOTE_TASK], ids=["a-work-item", "a-task"])
def test_a_progress_line_noted_on_main_is_refused_naming_the_worktree(
    checkout: Path, worktree: Path, argv: list[str], repo: FakeGit
) -> None:
    outcome = fgraph(argv, checkout, repo)
    assert (
        outcome.status,
        outcome.err.splitlines()[-1:],
        "\n".join(repo.uncommitted(checkout)),
        repo.head(checkout).message,
    ) == (
        2,
        [f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"],
        "",
        "fgraph: start S-0001 in the record",
    )


def test_a_progress_line_of_the_work_item_is_noted_and_committed_in_its_worktree(
    worktree: Path,
    repo: FakeGit,
) -> None:
    outcome = fgraph(NOTE_ITEM, worktree, repo)
    assert (outcome.status, outcome.out, repo.head(worktree).message) == (
        0,
        "noted S-0001\n",
        "fgraph: note S-0001 in the record",
    )


def test_a_progress_line_of_a_task_is_noted_and_committed_in_the_worktree(
    task_noted: Outcome, worktree: Path, repo: FakeGit
) -> None:
    assert (task_noted.status, task_noted.out, repo.head(worktree).message) == (
        0,
        "noted T-0001 of S-0001\n",
        "fgraph: note T-0001 of S-0001 in the record",
    )


def test_the_commit_of_a_progress_line_holds_the_file_of_the_work_item_alone(
    task_noted: Outcome, worktree: Path, repo: FakeGit
) -> None:
    shown = "\n".join(repo.changed_files(repo.head(worktree).sha) or [])
    assert (task_noted.status, shown) == (0, ".fgraph/items/S-0001.toml")


def test_show_on_main_lists_the_line_of_the_task_noted_in_the_worktree(
    task_noted: Outcome, checkout: Path, repo: FakeGit
) -> None:
    shown = fgraph(["show", "S-0001"], checkout, repo)
    assert "    progress         2026-01-01 UTC  red: 1 failed\n" in shown.out


def test_a_progress_line_noted_from_main_on_the_record_of_the_worktree_is_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(["--dir", str(worktree / ".fgraph"), *NOTE_ITEM], checkout, repo)
    assert (outcome.status, outcome.out) == (0, "noted S-0001\n")


def test_a_progress_line_of_a_work_item_in_backlog_is_noted_on_main(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(["add", "story", "another title", *CRITERION], checkout, repo)
    outcome = fgraph(["note", "S-0002", "--progress", "a text"], checkout, repo)
    assert (outcome.status, outcome.out) == (0, "noted S-0002\n")
