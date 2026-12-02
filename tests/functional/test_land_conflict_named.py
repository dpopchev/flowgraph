"""The criterion of B-0065: `fgraph land` of a branch that conflicts with main names its files.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The gate
is set so the landing reaches its merge: a branch that conflicts with main is behind main too.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "notes.txt"]
ADD_TASK_CHECK = ["--check", "make test"]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = '[development]\nenabled = true\ngate = "true"\n'
WORK = "the work of the Task\n"
MAIN_CHANGE = "a change on main\n"
XFAIL = "B-0065: fgraph land names no file in conflict"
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
        run_check=lambda command, directory: 0,
    )
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def is_merged(cwd: Path, branch: str) -> bool:
    """True when the branch is an ancestor of main, so main holds every commit of it."""
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", branch, "main"],
        cwd=cwd,
        check=False,
        capture_output=True,
    )
    return done.returncode == 0


def last_line(err: str) -> str:
    """The last line of the error output, empty when there is none."""
    return "".join(err.splitlines()[-1:])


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
def conflicting(tmp_path: Path) -> Path:
    """The checkout of main, where the branch of the started Story and main changed notes.txt.

    The Task of the Story is completed on its branch with its change to notes.txt, then main
    changes the same file otherwise and is committed by git, so the two conflict.
    """
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    (checkout / "notes.txt").write_text("the first line\n", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml", "notes.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    for argv in ([*ADD_STORY], [*ADD_TASK, *ADD_TASK_CHECK], ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    (worktree / "notes.txt").write_text(WORK, encoding="utf-8")
    fgraph(["commit", "T-0001", "--message", "feat: change the notes"], worktree)
    fgraph(["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")], worktree)
    (checkout / "notes.txt").write_text(MAIN_CHANGE, encoding="utf-8")
    git(checkout, "add", "notes.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: change the notes on main")
    return checkout


class TestALandOfABranchThatConflictsWithMain:
    @pytest.fixture
    def refused(self, conflicting: Path) -> tuple[Outcome, str]:
        before = git(conflicting, "rev-parse", "HEAD")
        return fgraph(LAND, conflicting), before

    def test_land_exits_with_two(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].status == 2

    def test_main_holds_no_merge_held(
        self, refused: tuple[Outcome, str], conflicting: Path
    ) -> None:
        assert not (conflicting / ".git" / "MERGE_HEAD").exists()

    def test_main_does_not_move(self, refused: tuple[Outcome, str], conflicting: Path) -> None:
        assert git(conflicting, "rev-parse", "HEAD") == refused[1]

    def test_the_branch_of_the_story_is_not_merged(
        self, refused: tuple[Outcome, str], conflicting: Path
    ) -> None:
        assert not is_merged(conflicting, BRANCH)

    @pytest.mark.xfail(strict=True, reason=XFAIL)
    def test_the_last_line_names_the_file_in_conflict(self, refused: tuple[Outcome, str]) -> None:
        assert "notes.txt" in last_line(refused[0].err)

    @pytest.mark.xfail(strict=True, reason=XFAIL)
    def test_the_last_line_names_fgraph_sync(self, refused: tuple[Outcome, str]) -> None:
        assert "fgraph sync" in last_line(refused[0].err)
