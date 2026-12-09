"""The worktrees of a bare git dir with a separate work tree, against the real git in a temp dir.

A bare git dir lists itself as its one worktree, marked bare, and no checkout: the work tree is
the one GIT_WORK_TREE names. The identity of every commit comes from the environment and no git
config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.git import worktrees

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, less its last newline; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.removesuffix("\n")


@pytest.fixture
def bare_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A bare git dir whose work tree is the home folder, with one commit of `a.sh`."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    git_dir = tmp_path / "dotfiles.git"
    home = tmp_path / "home"
    home.mkdir()
    subprocess.run(["git", "init", "--quiet", "--bare", str(git_dir)], check=True)
    monkeypatch.setenv("GIT_DIR", str(git_dir))
    monkeypatch.setenv("GIT_WORK_TREE", str(home))
    (home / "a.sh").write_text("echo a\n", encoding="utf-8")
    git(home, "add", "a.sh")
    git(home, "commit", "--quiet", "--message", "init")
    return home


def test_the_bare_git_dir_is_no_worktree_of_the_repository(bare_home: Path) -> None:
    assert worktrees(bare_home) == []
