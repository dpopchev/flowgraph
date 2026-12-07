"""The git adapters that say where a commit is held, against the real git in a temporary directory.

The identity of every commit comes from the environment and no git config is read; the remote is
a bare repository beside the checkout, read after a fetch, never over a network.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.done_git import ref_holds, tracking_ref

pytestmark = pytest.mark.edge

REMOTE = "refs/remotes/origin/main"

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str) -> str:
    """Commit a file of that name in cwd; the sha of the commit."""
    (cwd / name).write_text(f"{name}\n", encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", f"write {name}")
    return git(cwd, "rev-parse", "HEAD")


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
    """A git repository on main with one commit, README, and no remote."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, "README")
    return path


@pytest.fixture
def tracking(checkout: Path, tmp_path: Path) -> Path:
    """The checkout whose main tracks origin/main, fetched from a bare copy of it."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "--quiet", "--bare", str(checkout), str(origin))
    git(checkout, "remote", "add", "origin", str(origin))
    git(checkout, "fetch", "--quiet", "origin")
    git(checkout, "branch", "--set-upstream-to", "origin/main", "main")
    return checkout


def test_a_commit_of_main_is_held_by_main(checkout: Path) -> None:
    assert ref_holds(checkout, "refs/heads/main", git(checkout, "rev-parse", "HEAD")) is True


def test_a_commit_of_a_branch_is_not_held_by_main(checkout: Path) -> None:
    git(checkout, "switch", "--quiet", "--create", "wi/work")
    made = commit(checkout, "work.txt")
    assert ref_holds(checkout, "refs/heads/main", made) is False


def test_a_sha_git_does_not_know_is_held_by_no_answer(checkout: Path) -> None:
    assert ref_holds(checkout, "refs/heads/main", "abc1234") is None


def test_the_remote_tracking_ref_holds_a_commit_it_fetched(tracking: Path) -> None:
    assert ref_holds(tracking, REMOTE, git(tracking, "rev-parse", "HEAD")) is True


def test_the_remote_tracking_ref_does_not_hold_a_commit_made_after_the_fetch(
    tracking: Path,
) -> None:
    assert ref_holds(tracking, REMOTE, commit(tracking, "later.txt")) is False


def test_a_branch_tracks_the_remote_ref_it_was_set_to(tracking: Path) -> None:
    assert tracking_ref(tracking, "main") == REMOTE


def test_a_branch_with_no_upstream_tracks_none(checkout: Path) -> None:
    assert tracking_ref(checkout, "main") is None
