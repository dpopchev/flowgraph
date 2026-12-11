"""The url of the remote a branch tracks, read by the real git from a checkout with a bare origin.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import open_git
from flowgraph.development.git import GitError
from flowgraph.development.pull_git import remote_url

pytestmark = pytest.mark.edge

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
    """A git repository on main with one commit and no remote."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("README\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "--message", "write README")
    return path


@pytest.fixture
def origin(tmp_path: Path, checkout: Path) -> Path:
    """A bare origin main of the checkout is pushed to and tracks, under the name upstream."""
    path = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(path))
    git(checkout, "remote", "add", "upstream", str(path))
    git(checkout, "push", "--quiet", "--set-upstream", "upstream", "main")
    return path


def test_the_url_of_the_remote_main_tracks_is_read(checkout: Path, origin: Path) -> None:
    assert remote_url(checkout, "main") == str(origin)


def test_a_main_that_tracks_no_branch_raises_naming_it(checkout: Path) -> None:
    with pytest.raises(GitError, match=r"^main tracks no branch of a remote to push to$"):
        remote_url(checkout, "main")


def test_the_work_tree_of_open_git_reads_it_through_remote_url(
    checkout: Path, origin: Path
) -> None:
    work_tree = open_git(checkout)
    assert (None if work_tree is None else work_tree.landing.remote_url("main")) == str(origin)
