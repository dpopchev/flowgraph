"""The commit of a set over a hand-edited config file: a set commits the file whenever it differs.

The file is edited by hand and left uncommitted; a set of the value it already holds leaves its
bytes as they are, and the file must still be committed alone. Run end to end through `run` on a
real git repository in a temporary directory, never a faked git; the identity of its commits
comes from the environment and no git config is read.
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
CONFIG = ".fgraph/config.toml"
SET_BACKLOG = ["config", "set", "status.backlog", "10"]
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
REASON = "B-0056: a set that leaves a hand-edited file as it is makes no commit"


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


def changes(cwd: Path) -> str:
    """What git status lists in cwd, untracked files one by one; its first line is not stripped."""
    done = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.rstrip()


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
    """A main with a committed config file of backlog 5, then edited by hand to 10, uncommitted."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    (path / ".fgraph").mkdir()
    (path / CONFIG).write_text("[status]\nbacklog = 5\n", encoding="utf-8")
    git(path, "add", CONFIG)
    git(path, "commit", "--quiet", "--message", "first")
    (path / CONFIG).write_text("[status]\nbacklog = 10\n", encoding="utf-8")
    fgraph(SET_BACKLOG, path)
    return path


@pytest.mark.xfail(strict=True, reason=REASON)
def test_git_log_holds_the_set_commit_over_first(checkout: Path) -> None:
    assert git(checkout, "log", "--format=%s") == (
        "chore: set status.backlog in the record\nfirst"
    )


@pytest.mark.xfail(strict=True, reason=REASON)
def test_git_status_is_empty_after_the_set(checkout: Path) -> None:
    assert changes(checkout) == ""


@pytest.mark.xfail(strict=True, reason=REASON)
def test_the_commit_holds_the_config_file_alone(checkout: Path) -> None:
    assert git(checkout, "show", "--name-only", "--format=") == CONFIG
