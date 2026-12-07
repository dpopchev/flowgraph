"""The criterion of show across worktrees: on main it reads a started work item where its Tasks
are written, in its worktree.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read.
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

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
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def turn_development_on(checkout: Path) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """The checkout of main of a repository with S-0001 started, its one Task in Backlog."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    turn_development_on(path)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, **UNCHECKED)
    return path


class TestAStoryWithItsTaskCompletedInItsWorktree:
    @pytest.fixture
    def shown(self, checkout: Path, tmp_path: Path) -> Outcome:
        fgraph(["start", "T-0001"], tmp_path / WORKTREE, **UNCHECKED)
        sha = git(tmp_path / WORKTREE, "rev-parse", "--short", "HEAD")
        fgraph(["complete", "T-0001", "--commit", sha], tmp_path / WORKTREE, **UNCHECKED)
        return fgraph(["show", "S-0001"], checkout, **UNCHECKED)

    def test_show_on_main_exits_with_zero(self, shown: Outcome) -> None:
        assert shown.status == 0

    def test_show_on_main_lists_the_task_with_its_bucket_completed_and_its_commit(
        self, shown: Outcome, tmp_path: Path
    ) -> None:
        sha = git(tmp_path / WORKTREE, "rev-parse", "--short", "HEAD~1")
        assert shown.out.splitlines()[-5:] == [
            "  T-0001  a task title",
            "    bucket           completed",
            f"    commit           {sha}",
            "    expected output  an output",
            "    check            make test",
        ]
