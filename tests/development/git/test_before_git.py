"""The git reads of the red proof of a Task, against the real git in a temporary directory.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.before_git import checked_out_at, first_parent_subjects
from flowgraph.development.git_command import GitError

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


def committed(cwd: Path, name: str) -> str:
    """Commit a file NAME.txt with the subject NAME; the sha of that commit."""
    (cwd / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
    git(cwd, "add", f"{name}.txt")
    git(cwd, "commit", "--quiet", "--message", name)
    return git(cwd, "rev-parse", "HEAD")


def worktrees(cwd: Path) -> int:
    """The count of the worktrees git lists for the repository of cwd."""
    listed = git(cwd, "worktree", "list", "--porcelain").splitlines()
    return len([line for line in listed if line.startswith("worktree ")])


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
    """A git repository on main with one commit, holding `README`."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "--message", "first")
    return path


@pytest.fixture
def two(checkout: Path) -> tuple[str, str]:
    """The shas of the commits a then b, made on main after the first."""
    return committed(checkout, "a"), committed(checkout, "b")


@pytest.fixture
def merged(checkout: Path) -> list[str]:
    """The subjects of the branch side, holding x, once main, given y, is merged into it."""
    git(checkout, "switch", "--quiet", "--create", "side")
    committed(checkout, "x")
    git(checkout, "switch", "--quiet", "main")
    committed(checkout, "y")
    git(checkout, "switch", "--quiet", "side")
    git(checkout, "merge", "--quiet", "--no-ff", "-m", "merge main", "main")
    return [subject for _, subject in first_parent_subjects(checkout, "side")]


def test_the_history_ends_with_each_sha_and_subject_oldest_first(
    checkout: Path, two: tuple[str, str]
) -> None:
    sha_a, sha_b = two
    assert first_parent_subjects(checkout, sha_b)[-2:] == [(sha_a, "a"), (sha_b, "b")]


def test_a_merge_of_main_ends_the_history_after_the_commit_of_the_branch(
    merged: list[str],
) -> None:
    assert merged[-2:] == ["x", "merge main"]


def test_a_commit_main_brought_by_a_merge_is_not_read(merged: list[str]) -> None:
    assert "y" not in merged


def test_a_sha_git_does_not_know_raises_naming_git_log(checkout: Path) -> None:
    with pytest.raises(GitError, match=r"^git log"):
        first_parent_subjects(checkout, "0" * 40)


def test_the_parent_checked_out_holds_the_file_of_its_commit(
    checkout: Path, two: tuple[str, str]
) -> None:
    with checked_out_at(checkout, f"{two[1]}^") as path:
        held = (path / "a.txt").is_file()
    assert held


def test_the_parent_checked_out_holds_no_file_of_the_later_commit(
    checkout: Path, two: tuple[str, str]
) -> None:
    with checked_out_at(checkout, f"{two[1]}^") as path:
        held = (path / "b.txt").exists()
    assert not held


def test_no_worktree_is_left_after_the_check_out(checkout: Path, two: tuple[str, str]) -> None:
    with checked_out_at(checkout, f"{two[1]}^"):
        pass
    assert worktrees(checkout) == 1


def test_a_body_that_raises_leaves_no_worktree(checkout: Path, two: tuple[str, str]) -> None:
    with pytest.raises(ValueError), checked_out_at(checkout, f"{two[1]}^"):
        raise ValueError("the body failed")
    assert worktrees(checkout) == 1


def test_an_uncommitted_file_of_the_checkout_stays(checkout: Path, two: tuple[str, str]) -> None:
    (checkout / "draft.txt").write_text("draft\n", encoding="utf-8")
    with checked_out_at(checkout, f"{two[1]}^"):
        pass
    assert "?? draft.txt" in git(checkout, "status", "--porcelain")
