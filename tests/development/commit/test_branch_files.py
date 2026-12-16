"""The files a branch changed since it left main, asked of its work tree, against the real git.

The identity of every commit comes from the environment and no git config is read (B-0213).
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, open_git

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
TEXT = "".join(f"line {number}\n" for number in range(10))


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
def branch(tmp_path: Path) -> Path:
    """A repository whose main holds src/old.sh, checked out on a branch with no commit yet."""
    path = tmp_path / "project"
    (path / "src").mkdir(parents=True)
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "src" / "old.sh").write_text(TEXT, encoding="utf-8")
    git(path, "add", "src/old.sh")
    git(path, "commit", "--quiet", "--message", "first")
    git(path, "checkout", "--quiet", "-b", "wi/S-0002")
    return path


def commit_all(path: Path) -> WorkTree:
    """Commit what the work tree holds and open it."""
    git(path, "add", "--all")
    git(path, "commit", "--quiet", "--message", "work")
    opened = open_git(path)
    assert opened is not None
    return opened


def test_a_file_the_branch_renamed_is_listed_by_both_paths(branch: Path) -> None:
    git(branch, "mv", "src/old.sh", "src/new.sh")
    assert commit_all(branch).branch_files() == ["src/new.sh", "src/old.sh"]


def test_a_file_the_branch_renamed_and_changed_is_listed_by_both_paths(branch: Path) -> None:
    git(branch, "mv", "src/old.sh", "src/new.sh")
    (branch / "src" / "new.sh").write_text(TEXT + "one more\n", encoding="utf-8")
    assert commit_all(branch).branch_files() == ["src/new.sh", "src/old.sh"]


def test_a_file_the_branch_deleted_is_listed(branch: Path) -> None:
    (branch / "src" / "old.sh").unlink()
    assert commit_all(branch).branch_files() == ["src/old.sh"]


def test_a_file_the_branch_copied_is_listed_by_its_new_path_alone(branch: Path) -> None:
    (branch / "src" / "copy.sh").write_text(TEXT, encoding="utf-8")
    assert commit_all(branch).branch_files() == ["src/copy.sh"]


def test_a_file_main_gained_since_is_not_listed(branch: Path) -> None:
    git(branch, "checkout", "--quiet", "main")
    (branch / "other.txt").write_text("main\n", encoding="utf-8")
    git(branch, "add", "other.txt")
    git(branch, "commit", "--quiet", "--message", "main moves")
    git(branch, "checkout", "--quiet", "wi/S-0002")
    (branch / "work.txt").write_text("work\n", encoding="utf-8")
    assert commit_all(branch).branch_files() == ["work.txt"]
