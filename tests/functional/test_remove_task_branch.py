"""The remove of a Task with the development on: written in the worktree of its work item.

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

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DROP_WAITING = ["remove", "T-0002", "--reason", "not needed"]
DROP_STARTED = ["remove", "T-0001", "--reason", "folded into T-0003"]
LAND = ["land", "S-0001", "--message", "feat: land it"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def task(number: int) -> list[str]:
    """The command that adds the Task of that number to S-0001, with the check it takes."""
    added = ["add", "task", f"task {number}", "--parent", "S-0001", "--output", "an output"]
    return [*added, "--check", "true"]


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


def complete(task_id: str, worktree: Path, repo: FakeGit) -> Outcome:
    """Complete the Task of that id in the worktree, in the commit its branch is at."""
    return fgraph(
        ["complete", task_id, "--commit", repo.head(worktree).sha], worktree, repo, **UNCHECKED
    )


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with three Tasks, started on its worktree branch."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, task(1), task(2), task(3), ["start", "S-0001"]):
        fgraph(argv, path, repo, **UNCHECKED)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path, repo: FakeGit) -> Path:
    """The worktree of the started Story, its first Task started there."""
    path = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], path, repo, **UNCHECKED)
    return path


def test_a_task_removed_in_the_worktree_is_one_commit_of_its_branch(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(DROP_WAITING, worktree, repo, **UNCHECKED)
    assert (
        outcome.status,
        outcome.out,
        repo.head(worktree).message,
        "\n".join(repo.changed_files(repo.head(worktree).sha) or []),
    ) == (
        0,
        "removed T-0002 of S-0001\n",
        "fgraph: remove T-0002 of S-0001 in the record",
        ".fgraph/items/S-0001.toml",
    )


def test_a_task_removed_on_main_is_refused_naming_the_worktree_and_writes_nothing(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(DROP_WAITING, checkout, repo, **UNCHECKED)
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


def test_a_story_whose_tasks_are_completed_or_removed_lands(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    for argv in (DROP_WAITING, DROP_STARTED, ["start", "T-0003"]):
        fgraph(argv, worktree, repo, **UNCHECKED)
    complete("T-0003", worktree, repo)
    outcome = fgraph(LAND, checkout, repo, **UNCHECKED)
    assert (outcome.status, outcome.out.startswith("landed S-0001 at")) == (0, True)


def test_a_story_with_tasks_in_backlog_is_refused_its_landing(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    complete("T-0001", worktree, repo)
    outcome = fgraph(LAND, checkout, repo, **UNCHECKED)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: S-0001 has Tasks to complete first: T-0002, T-0003"],
    )
