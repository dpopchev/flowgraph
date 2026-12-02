"""The files outside the record that main changed since a branch left it, against the real git.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.sync_git import behind_main

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
INSIDE = Path(".fgraph")


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str) -> None:
    """Write the file of that name, its parents made, and commit it alone."""
    commit_text(cwd, name, "a change\n")


def commit_text(cwd: Path, name: str, text: str) -> None:
    """Write the file of that name with that text, its parents made, and commit it alone."""
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(text, encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", f"change {name}")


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
    """A repository on main with one commit, and a branch `wi/S-0001-a-slug` cut at it."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, "README")
    git(path, "branch", "wi/S-0001-a-slug")
    return path


def test_a_branch_that_holds_main_lists_none(checkout: Path) -> None:
    assert behind_main(checkout, "wi/S-0001-a-slug", INSIDE) == []


def test_main_moved_by_a_file_of_the_record_alone_lists_none(checkout: Path) -> None:
    commit(checkout, ".fgraph/config.toml")
    assert behind_main(checkout, "wi/S-0001-a-slug", INSIDE) == []


def test_main_moved_by_a_file_outside_the_record_lists_it(checkout: Path) -> None:
    commit(checkout, "a.txt")
    assert behind_main(checkout, "wi/S-0001-a-slug", INSIDE) == ["a.txt"]


def test_a_branch_whose_work_main_holds_as_one_squash_commit_is_behind_for_none(
    checkout: Path,
) -> None:
    git(checkout, "checkout", "--quiet", "wi/S-0001-a-slug")
    commit(checkout, "a.txt")
    git(checkout, "checkout", "--quiet", "main")
    (checkout / "a.txt").write_text("a change\n", encoding="utf-8")
    git(checkout, "add", "a.txt")
    git(checkout, "commit", "--quiet", "--message", "feat: squash the branch")
    assert behind_main(checkout, "wi/S-0001-a-slug", INSIDE) == []


def test_a_branch_behind_main_for_a_file_main_changed_otherwise_lists_it(checkout: Path) -> None:
    git(checkout, "checkout", "--quiet", "wi/S-0001-a-slug")
    commit_text(checkout, "a.txt", "the branch\n")
    git(checkout, "checkout", "--quiet", "main")
    commit_text(checkout, "a.txt", "main\n")
    assert behind_main(checkout, "wi/S-0001-a-slug", INSIDE) == ["a.txt"]
