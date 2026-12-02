"""The criterion of B-0062: fgraph commit commits a deletion and both sides of a rename.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started in the worktree of its Story, where its work is done.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0062: fgraph commit drops or refuses the deletion of a named file"
)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a title",
    "--parent",
    "S-0001",
    "--output",
    "changed: old.txt, new.txt and gone.txt",
    "--description",
    "Files old.txt, new.txt and gone.txt.",
    "--check",
    "true",
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
MESSAGE = ("--message", "feat: delete the files")
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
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
        now=lambda: NOW,
        open_git=open_git,
        load_config=read_config,
    )
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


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
def worktree(tmp_path: Path) -> Path:
    """The worktree of a started Story with T-0001 started, old, gone and other tracked on main."""
    checkout = tmp_path / "project"
    (checkout / ".fgraph").mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    for name in ("old.txt", "gone.txt", "other.txt"):
        (checkout / name).write_text(f"{name}\n", encoding="utf-8")
    git(checkout, "add", ".")
    git(checkout, "commit", "--quiet", "--message", "chore: track the files")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    where = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], where)
    return where


def commit(cwd: Path) -> Outcome:
    """The outcome of fgraph commit T-0001 run in cwd."""
    return fgraph(["commit", "T-0001", *MESSAGE], cwd)


def shown(cwd: Path) -> list[str]:
    """The name and status of each file the last commit changed, as `D gone.txt`."""
    return git(cwd, "show", "--no-renames", "--name-status", "--format=", "HEAD").splitlines()


class TestAFileRemovedWithGitRm:
    @pytest.fixture
    def removed(self, worktree: Path) -> Path:
        git(worktree, "rm", "--quiet", "gone.txt")
        return worktree

    @XFAIL
    def test_the_commit_exits_0(self, removed: Path) -> None:
        assert commit(removed).status == 0

    @XFAIL
    def test_the_commit_holds_the_deletion(self, removed: Path) -> None:
        commit(removed)
        assert shown(removed) == ["D\tgone.txt"]


class TestAFileRenamedWithGitMv:
    @pytest.fixture
    def renamed(self, worktree: Path) -> Path:
        git(worktree, "mv", "old.txt", "new.txt")
        return worktree

    @XFAIL
    def test_nothing_is_left_in_the_status(self, renamed: Path) -> None:
        commit(renamed)
        assert git(renamed, "status", "--porcelain") == ""

    @XFAIL
    def test_the_commit_holds_the_deletion_of_the_old_path(self, renamed: Path) -> None:
        commit(renamed)
        assert shown(renamed) == ["A\tnew.txt", "D\told.txt"]


class TestWhatTheBriefDoesNotName:
    def test_a_plain_rm_is_committed_as_a_deletion(self, worktree: Path) -> None:
        (worktree / "gone.txt").unlink()
        commit(worktree)
        assert shown(worktree) == ["D\tgone.txt"]

    def test_a_file_staged_by_hand_stays_staged_when_the_commit_is_refused(
        self, worktree: Path
    ) -> None:
        (worktree / "gone.txt").unlink()
        (worktree / "other.txt").write_text("a change\n", encoding="utf-8")
        git(worktree, "add", "other.txt")
        commit(worktree)
        assert git(worktree, "diff", "--cached", "--name-only") == "other.txt"

    def test_a_file_the_brief_does_not_name_is_refused(self, worktree: Path) -> None:
        (worktree / "gone.txt").unlink()
        (worktree / "other.txt").write_text("a change\n", encoding="utf-8")
        assert commit(worktree).status == 2
