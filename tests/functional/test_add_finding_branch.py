"""A finding filed from the branch of a started Story: refused, and the refusal names the hand-back.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read.
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.command import fgraph_on_git as fgraph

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
ADD_FINDING = [
    "add",
    "bug",
    "a finding title",
    "--observed",
    "something happens",
    "--expected",
    "something else happens",
    "--filed-during",
    "S-0001",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ALONE = f"the branch {BRANCH} writes S-0001 alone"
HAND_BACK = (
    "put the finding in your hand-back and the coordinator files it on main "
    "with fgraph add --filed-during S-0001"
)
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
    """The checkout of main: S-0001 started on its worktree branch."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    turn_development_on(path)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path)
    return path


@pytest.fixture
def branch(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the branch of the started Story."""
    return tmp_path / WORKTREE


@pytest.fixture
def refused(branch: Path) -> Outcome:
    return fgraph(ADD_FINDING, branch)


def test_add_finding_exits_with_two(refused: Outcome) -> None:
    assert refused.status == 2


def test_add_finding_names_the_hand_back(refused: Outcome) -> None:
    assert refused.err.splitlines()[-1:] == [
        f"fgraph: error: B-0001 is not written here: {ALONE}; {HAND_BACK}"
    ]


def test_nothing_is_written_on_the_branch(refused: Outcome, branch: Path) -> None:
    assert (git(branch, "status", "--porcelain"), git(branch, "log", "-1", "--format=%s")) == (
        "",
        "chore: start S-0001 in the record",
    )
