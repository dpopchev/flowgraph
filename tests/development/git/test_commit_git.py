"""The commit of the named files, a deletion among them, against the real git.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit_git import GitError, commit_files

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
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with one commit, holding `README` and `gone.txt`."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    (path / "gone.txt").write_text("gone\n", encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "--quiet", "--message", "first")
    return path


def test_a_file_removed_with_git_rm_is_committed_as_a_deletion(checkout: Path) -> None:
    git(checkout, "rm", "--quiet", "gone.txt")
    commit_files(checkout, [Path("gone.txt")], "a message")
    assert git(checkout, "show", "--name-status", "--format=", "HEAD") == "D\tgone.txt"


def test_a_file_removed_with_a_plain_rm_is_committed_as_a_deletion(checkout: Path) -> None:
    (checkout / "gone.txt").unlink()
    commit_files(checkout, [Path("gone.txt")], "a message")
    assert git(checkout, "show", "--name-status", "--format=", "HEAD") == "D\tgone.txt"


def test_what_else_was_staged_stays_so_beside_a_deletion(checkout: Path) -> None:
    git(checkout, "rm", "--quiet", "gone.txt")
    (checkout / "other.txt").write_text("staged\n", encoding="utf-8")
    git(checkout, "add", "other.txt")
    commit_files(checkout, [Path("gone.txt")], "a message")
    assert git(checkout, "status", "--porcelain") == "A  other.txt"


def test_files_equal_to_main_make_no_commit_and_answer_the_head(checkout: Path) -> None:
    head = git(checkout, "rev-parse", "HEAD")
    (checkout / "README").write_text("a project\n", encoding="utf-8")
    assert commit_files(checkout, [Path("README")], "a message") == head


def test_one_file_equal_and_one_changed_commit_only_the_changed_one(checkout: Path) -> None:
    (checkout / "gone.txt").write_text("changed\n", encoding="utf-8")
    commit_files(checkout, [Path("README"), Path("gone.txt")], "a message")
    assert git(checkout, "show", "--name-status", "--format=", "HEAD") == "M\tgone.txt"


def test_a_path_git_does_not_know_raises_naming_the_command(checkout: Path) -> None:
    with pytest.raises(GitError, match=r"^git commit .*missing\.toml.* failed: .*missing\.toml"):
        commit_files(checkout, [Path("missing.toml")], "a message")
