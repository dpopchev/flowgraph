"""The refusal of run_git when git has no identity, against the real git in a temporary directory.

The environment holds no identity and no git config of the machine is read: git is told to use
only the config it is given. A commit the arrangement needs is made with its identity on the
command line.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.git_command import GitError, run_git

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


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No identity in the environment, and a git config that gives none and guesses none."""
    for name in (*IDENTITY, "EMAIL"):
        monkeypatch.delenv(name, raising=False)
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tuseConfigOnly = true\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with one commit, made with its identity on the command line."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    git(
        path,
        "-c",
        "user.name=a developer",
        "-c",
        "user.email=developer@example.com",
        "commit",
        "--quiet",
        "--message",
        "first",
    )
    return path


def test_a_commit_without_identity_is_refused_in_one_line(checkout: Path) -> None:
    with pytest.raises(
        GitError, match=r"^git has no identity to commit with: set user.name and user.email$"
    ):
        run_git(checkout, "commit", "--quiet", "--allow-empty", "--message", "m")


def test_a_tag_without_identity_is_refused_in_one_line(checkout: Path) -> None:
    with pytest.raises(
        GitError, match=r"^git has no identity to commit with: set user.name and user.email$"
    ):
        run_git(checkout, "tag", "--annotate", "--message", "m", "v0.1.0")


def test_a_failed_read_without_identity_keeps_the_error_of_git(checkout: Path) -> None:
    with pytest.raises(GitError, match=r"^git rev-parse --verify --quiet nope failed: "):
        run_git(checkout, "rev-parse", "--verify", "--quiet", "nope")


def test_a_refused_commit_with_identity_keeps_the_error_of_git(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(GitError, match=r"^git commit --quiet --message m failed: "):
        run_git(checkout, "commit", "--quiet", "--message", "m")
