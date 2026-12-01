"""The criterion of a landing beside a dirty checkout: it is refused, with nothing merged.

A checkout of main is dirty when a tracked file is changed there and not committed, or a new file
is there that git neither tracks nor ignores. Run end to end through `run` on a real git
repository in a temporary directory, never a faked git; the identity of its commits comes from
the environment and no git config is read.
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
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "work.txt",
    "--check",
    "make test",
]
MESSAGE = "feat: land the first Story"
LAND = ["land", "S-0001", "--message", MESSAGE]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
SQUASH = '[development]\nenabled = true\nmerge = "squash"\n'
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0050: a landing is made with the checkout of main dirty"
)


def refusal(files: str) -> str:
    """The line of the refusal of a landing of S-0001 beside those dirty files."""
    return (
        "fgraph: error: S-0001 cannot land: the checkout of main holds changes not committed:"
        f" {files} -- nothing is merged; commit each or take it back"
    )


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@dataclass(frozen=True)
class Landed:
    """A landing run: what it left, the commit main was on before it and the tip of the branch."""

    outcome: Outcome
    before: str
    tip: str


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


def ready_to_land(tmp_path: Path, config: str) -> Path:
    """The checkout of main under that config.toml, holding a started Story ready to land."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(config, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: say how a landing merges")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    git(worktree, "add", "work.txt")
    git(worktree, "commit", "--quiet", "--message", "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")], worktree)
    return checkout


def land(argv: Sequence[str], checkout: Path) -> Landed:
    """Run the landing in the checkout, noting where main and the branch were before it."""
    before = git(checkout, "rev-parse", "HEAD")
    tip = git(checkout, "rev-parse", BRANCH)
    return Landed(fgraph(argv, checkout), before, tip)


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
def dirty(tmp_path: Path) -> Path:
    """The checkout of main, ready to land, holding other.txt changed and not committed."""
    checkout = ready_to_land(tmp_path, SQUASH)
    (checkout / "other.txt").write_text("other work on main\n", encoding="utf-8")
    git(checkout, "add", "other.txt")
    git(checkout, "commit", "--quiet", "--message", "feat: do other work on main")
    (checkout / "other.txt").write_text("other work, changed again\n", encoding="utf-8")
    return checkout


class TestALandingBesideATrackedFileChanged:
    @pytest.fixture
    def refused(self, dirty: Path) -> Landed:
        return land(LAND, dirty)

    @XFAIL
    def test_land_exits_with_two_and_names_the_file(self, refused: Landed) -> None:
        assert (refused.outcome.status, refused.outcome.err.splitlines()[-1:]) == (
            2,
            [refusal("other.txt")],
        )

    @XFAIL
    def test_main_stays_where_it_was(self, refused: Landed, dirty: Path) -> None:
        assert git(dirty, "rev-parse", "HEAD") == refused.before

    @XFAIL
    def test_the_branch_stays(self, refused: Landed, dirty: Path) -> None:
        assert git(dirty, "branch", "--list", BRANCH, "--format=%(refname:short)") == BRANCH


class TestALandingBesideANewFileGitDoesNotIgnore:
    @XFAIL
    def test_land_names_the_new_file_beside_the_changed_one(self, dirty: Path) -> None:
        (dirty / "new.txt").write_text("a new file\n", encoding="utf-8")
        outcome = land(LAND, dirty).outcome
        assert outcome.err.splitlines()[-1:] == [refusal("new.txt, other.txt")]


def test_the_file_changed_stays_as_it_was_changed(dirty: Path) -> None:
    land(LAND, dirty)
    assert git(dirty, "status", "--porcelain") == "M other.txt"


def test_a_path_git_ignores_does_not_refuse_the_landing(tmp_path: Path) -> None:
    checkout = ready_to_land(tmp_path, SQUASH)
    (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
    git(checkout, "add", ".gitignore")
    git(checkout, "commit", "--quiet", "--message", "chore: ignore local")
    (checkout / "local").mkdir()
    (checkout / "local" / "notes.txt").write_text("notes\n", encoding="utf-8")
    assert land(LAND, checkout).outcome.status == 0
