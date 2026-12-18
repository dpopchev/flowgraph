"""The commit of a write that returns its config file to the commit of main, on the real git.

A write that changes the config file to the bytes the commit of main holds leaves nothing to
commit: git refuses the commit, and the write exits 2 with nothing after the colon (B-0198). Run
end to end through `fgraph_on_git` on a real git repository in a temporary directory; the
identity of the commits comes from the environment and no git config is read. The fake git never
refuses a commit with nothing in it, so these tests keep to the real one (F-0047#1).
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CONFIG = ".fgraph/config.toml"
SET = ["config", "set", "status.backlog", "5"]
UNSET_BACKLOG = ["config", "unset", "status.backlog"]
HAND_EDITED = "[status]\nbacklog = 10\n"
UNCHECKED: Effects = {"run_check": lambda command, directory: 0}
ON = "[development]\nenabled = true\n"
ADD_STORY = [
    "add",
    "story",
    "Raise the Stories fgraph lists from 0 to 1",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
]
ADD_TASK = [
    "add",
    "task",
    "a title",
    "--parent",
    "S-0001",
    "--output",
    "changed: notes.txt",
    "--description",
    "Files notes.txt.",
    "--check",
    "true",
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


def subject(cwd: Path) -> str:
    """The subject of the last commit of cwd."""
    return git(cwd, "log", "-1", "--format=%s")


def hand_edit(cwd: Path, text: str) -> None:
    """Write the config file by hand, as a developer edits it, and leave it uncommitted."""
    (cwd / CONFIG).write_text(text, encoding="utf-8")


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
    """A main whose last commit is fgraph's set of status.backlog to 5, and no file changed."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "--message", "first")
    fgraph(SET, path)
    return path


def test_a_set_of_the_committed_value_over_a_hand_edit_exits_zero(checkout: Path) -> None:
    hand_edit(checkout, HAND_EDITED)
    outcome = fgraph(SET, checkout)
    assert outcome.status == 0


def test_a_set_of_the_committed_value_over_a_hand_edit_leaves_the_status_clean(
    checkout: Path,
) -> None:
    hand_edit(checkout, HAND_EDITED)
    fgraph(SET, checkout)
    assert git(checkout, "status", "--short") == ""


def test_a_set_of_the_committed_value_over_a_hand_edit_makes_no_commit(
    checkout: Path,
) -> None:
    before = subject(checkout)
    hand_edit(checkout, HAND_EDITED)
    fgraph(SET, checkout)
    assert subject(checkout) == before


def test_an_unset_back_to_the_committed_file_over_a_hand_edit_exits_zero(
    checkout: Path,
) -> None:
    fgraph(UNSET_BACKLOG, checkout)
    hand_edit(checkout, HAND_EDITED)
    outcome = fgraph(UNSET_BACKLOG, checkout)
    assert outcome.status == 0


def test_an_unset_back_to_the_committed_file_over_a_hand_edit_prints_the_unset(
    checkout: Path,
) -> None:
    fgraph(UNSET_BACKLOG, checkout)
    hand_edit(checkout, HAND_EDITED)
    outcome = fgraph(UNSET_BACKLOG, checkout)
    assert "unset status.backlog = 5" in outcome.out


def test_an_unset_back_to_the_committed_file_over_a_hand_edit_leaves_the_status_clean(
    checkout: Path,
) -> None:
    fgraph(UNSET_BACKLOG, checkout)
    hand_edit(checkout, HAND_EDITED)
    fgraph(UNSET_BACKLOG, checkout)
    assert git(checkout, "status", "--short") == ""


def test_an_unset_back_to_the_committed_file_over_a_hand_edit_makes_no_commit(
    checkout: Path,
) -> None:
    fgraph(UNSET_BACKLOG, checkout)
    before = subject(checkout)
    hand_edit(checkout, HAND_EDITED)
    fgraph(UNSET_BACKLOG, checkout)
    assert subject(checkout) == before


@pytest.fixture
def task_worktree(tmp_path: Path) -> Path:
    """The worktree of a started Story with T-0001 started; its one file, notes.txt, is on main."""
    checkout = tmp_path / "project"
    (checkout / ".fgraph").mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    (checkout / "notes.txt").write_text("notes.txt\n", encoding="utf-8")
    git(checkout, "add", ".")
    git(checkout, "commit", "--quiet", "--message", "chore: track the notes")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    where = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], where)
    return where


def test_a_task_whose_one_file_was_staged_then_put_back_is_refused(task_worktree: Path) -> None:
    (task_worktree / "notes.txt").write_text("a change\n", encoding="utf-8")
    git(task_worktree, "add", "notes.txt")
    (task_worktree / "notes.txt").write_text("notes.txt\n", encoding="utf-8")
    outcome: Outcome = fgraph(
        ["commit", "T-0001", "--message", "feat: notes"], task_worktree, **UNCHECKED
    )
    assert outcome.status == 2
