"""The criterion of Task ids across worktrees: main and a worktree hand out no id twice.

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
ADD_OTHER = ["add", "story", "another title", *CRITERION]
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
TASK_FOR_OTHER = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0002",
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
    """The checkout of main and the worktree of started S-0001, T-0002 the highest in both."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_OTHER, ADD_TASK, TASK_FOR_OTHER, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


def test_a_task_added_in_the_worktree_after_one_on_main_takes_the_id_after_it(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    fgraph(TASK_FOR_OTHER, checkout, repo)
    assert fgraph(ADD_TASK, tmp_path / WORKTREE, repo).out == "added T-0004 to S-0001\n"


def test_a_task_added_on_main_after_one_in_the_worktree_takes_the_id_after_it(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    fgraph(ADD_TASK, tmp_path / WORKTREE, repo)
    assert fgraph(TASK_FOR_OTHER, checkout, repo).out == "added T-0004 to S-0002\n"
