"""The criterion of status across worktrees: on main it reads a started work item where its
Tasks are written, in its worktree.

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
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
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
    """The checkout of main of a repository with S-0001 started, its two Tasks in Backlog."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, repo, **UNCHECKED)
    return path


class TestAStoryWithOneOfItsTwoTasksCompletedInItsWorktree:
    @pytest.fixture
    def listed(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        fgraph(["start", "T-0001"], tmp_path / WORKTREE, repo, **UNCHECKED)
        sha = repo.head(tmp_path / WORKTREE).sha[:7]
        fgraph(["complete", "T-0001", "--commit", sha], tmp_path / WORKTREE, repo, **UNCHECKED)
        return fgraph(["status"], checkout, repo, **UNCHECKED)

    def test_status_on_main_exits_with_zero(self, listed: Outcome) -> None:
        assert listed.status == 0

    def test_status_on_main_lists_the_story_with_the_tasks_its_worktree_holds(
        self, listed: Outcome
    ) -> None:
        assert listed.out == (
            f"Backlog (0)\nIn Progress (1)\n  S-0001  1/2 T  {TITLE}\nCompleted (0)\n"
        )


def test_status_on_main_lists_the_task_started_in_the_worktree(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    fgraph(["start", "T-0002"], tmp_path / WORKTREE, repo, **UNCHECKED)
    assert (
        fgraph(["status"], checkout, repo, **UNCHECKED).out.splitlines()[3]
        == "    => T-0002  a task title"
    )
