"""The renames of the history of HEAD, read by one git log against the real git in tmp_path.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import open_git
from flowgraph.development.rename_git import renamed_paths

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str, message: str) -> None:
    """Write the file of that name, commit it under the message."""
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(f"{message}\n", encoding="utf-8")
    git(cwd, "add", "--all")
    git(cwd, "commit", "--quiet", "--message", message)


def move(cwd: Path, old: str, new: str, message: str) -> None:
    """Rename the file old to new and commit the rename under the message."""
    (cwd / new).parent.mkdir(parents=True, exist_ok=True)
    (cwd / old).rename(cwd / new)
    git(cwd, "add", "--all")
    git(cwd, "commit", "--quiet", "--message", message)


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
    """A git repository on main with no commit."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    return path


def test_a_repository_with_no_commit_has_no_renames(checkout: Path) -> None:
    assert renamed_paths(checkout) == {}


def test_a_file_a_commit_renamed_is_listed_under_its_old_path(checkout: Path) -> None:
    commit(checkout, "src/a.py", "add a")
    move(checkout, "src/a.py", "src/b.py", "move a to b")
    assert renamed_paths(checkout) == {"src/a.py": "src/b.py"}


def test_a_file_a_commit_added_is_no_rename(checkout: Path) -> None:
    commit(checkout, "src/a.py", "add a")
    assert renamed_paths(checkout) == {}


def test_a_file_renamed_twice_is_listed_under_its_latest_path(checkout: Path) -> None:
    commit(checkout, "src/a.py", "add a")
    move(checkout, "src/a.py", "src/b.py", "move a to b")
    move(checkout, "src/b.py", "src/c.py", "move b to c")
    assert renamed_paths(checkout) == {"src/a.py": "src/b.py", "src/b.py": "src/c.py"}


def test_the_work_tree_reads_the_renames_through_its_step(checkout: Path) -> None:
    commit(checkout, "src/a.py", "add a")
    move(checkout, "src/a.py", "src/b.py", "move a to b")
    opened = open_git(checkout)
    assert opened is not None
    assert opened.renamed() == {"src/a.py": "src/b.py"}
