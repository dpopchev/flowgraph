"""A landing taken up under squash completes with no sync; a file main changed still refuses.

Run end to end through `run` on a real git repository in a temporary directory whose origin is
a bare repository beside it, never a faked git; the identity of its commits comes from the
environment and no git config of the machine is read.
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCHES = "wi/S-0001-*"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
PUSH = "[delivery]\npush = true\n"
SQUASH = '[development]\nenabled = true\nmerge = "squash"\n'
XFAIL = pytest.mark.xfail(
    strict=True,
    reason="B-0067: the squash of the branch counts as a commit main has and it lacks",
)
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
def origin(tmp_path: Path) -> Path:
    """A bare repository on main, the origin of the project."""
    path = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(path))
    return path


def ready(tmp_path: Path, origin: Path, delivery: str, development: str) -> Path:
    """The checkout of main tracking the origin, a started Story ready to land.

    The configuration is committed and pushed before the Story starts, so main holds no commit
    its branch lacks. The work of its one Task is committed on the worktree branch and completed.
    """
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: set the configuration")
    git(checkout, "remote", "add", "origin", str(origin))
    git(checkout, "push", "--quiet", "--set-upstream", "origin", "main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    git(worktree, "add", "work.txt")
    git(worktree, "commit", "--quiet", "--message", "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")], worktree)
    return checkout


@pytest.fixture
def taken_up(tmp_path: Path, origin: Path) -> Outcome:
    """The squash landing refused at its push, then taken up once the origin is back, no sync."""
    checkout = ready(tmp_path, origin, PUSH, SQUASH)
    git(checkout, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    fgraph(LAND, checkout)
    git(checkout, "remote", "set-url", "origin", str(origin))
    return fgraph(LAND, checkout)


@XFAIL
def test_a_squash_landing_taken_up_exits_with_zero(taken_up: Outcome) -> None:
    assert taken_up.status == 0


@XFAIL
def test_a_squash_landing_taken_up_shows_the_story_under_completed(
    tmp_path: Path, origin: Path, taken_up: Outcome
) -> None:
    shown = fgraph(["show", "S-0001"], tmp_path / "project").out
    assert "bucket       completed" in shown


@XFAIL
def test_a_squash_landing_taken_up_pushes_main_to_the_origin(
    tmp_path: Path, origin: Path, taken_up: Outcome
) -> None:
    assert git(origin, "rev-parse", "main") == git(tmp_path / "project", "rev-parse", "main")


def test_a_squash_landing_is_refused_naming_sync_when_main_changed_another_file(
    tmp_path: Path, origin: Path
) -> None:
    checkout = ready(tmp_path, origin, "", SQUASH)
    (checkout / "notes.txt").write_text("main changed a file of its own\n", encoding="utf-8")
    git(checkout, "add", "notes.txt")
    git(checkout, "commit", "--quiet", "--message", "docs: change notes")
    refused = fgraph(LAND, checkout)
    assert (refused.status, "fgraph sync" in refused.err) == (2, True)
