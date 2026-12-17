"""A file a commit renamed is listed by both paths, as `git diff --no-renames` lists it (B-0222).

Against the real git in tmp_path; the identity of every commit comes from the environment and no
git config is read.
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
TEXT = "".join(f"line {number}\n" for number in range(20))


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
def tree(tmp_path: Path) -> WorkTree:
    """A repository on main whose one commit holds src/old.sh."""
    path = tmp_path / "project"
    (path / "src").mkdir(parents=True)
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "src" / "old.sh").write_text(TEXT, encoding="utf-8")
    git(path, "add", "--all")
    git(path, "commit", "--quiet", "--message", "first")
    opened = open_git(path)
    assert opened is not None
    return opened


def commit_all(tree: WorkTree) -> str:
    """Commit what the work tree holds; the sha."""
    git(tree.path, "add", "--all")
    git(tree.path, "commit", "--quiet", "--message", "work")
    return git(tree.path, "rev-parse", "HEAD")


def test_a_renamed_file_is_listed_by_both_paths(tree: WorkTree) -> None:
    git(tree.path, "mv", "src/old.sh", "src/new.sh")
    sha = commit_all(tree)
    assert tree.changed_files(sha) == ["src/new.sh", "src/old.sh"]


def test_a_renamed_and_changed_file_is_listed_by_both_paths(tree: WorkTree) -> None:
    git(tree.path, "mv", "src/old.sh", "src/new.sh")
    (tree.path / "src" / "new.sh").write_text(TEXT + "one more\n", encoding="utf-8")
    sha = commit_all(tree)
    assert tree.changed_files(sha) == ["src/new.sh", "src/old.sh"]


def test_a_copied_file_is_listed_by_its_new_path_alone(tree: WorkTree) -> None:
    (tree.path / "src" / "copy.sh").write_text(TEXT, encoding="utf-8")
    sha = commit_all(tree)
    assert tree.changed_files(sha) == ["src/copy.sh"]


def test_the_read_of_many_commits_lists_a_renamed_file_by_both_paths(tree: WorkTree) -> None:
    git(tree.path, "mv", "src/old.sh", "src/new.sh")
    sha = commit_all(tree)
    assert tree.changed_files_of([sha]) == {sha: ["src/new.sh", "src/old.sh"]}
