"""A file whose name is not UTF-8, asked of the work tree against the real git (B-0214).

Each name is read as the disk spells it (os.fsdecode), so a path built from it names the file;
the identity of every commit comes from the environment and no git config is read.
"""

import os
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
RAW = b"src/caf\xe9.txt"
NAME = os.fsdecode(RAW)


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
    """A repository on main with one commit and a file whose name is not UTF-8, not yet added."""
    path = tmp_path / "project"
    (path / "src").mkdir(parents=True)
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "src" / "a.txt").write_text("a\n", encoding="utf-8")
    git(path, "add", "--all")
    git(path, "commit", "--quiet", "--message", "first")
    (path / NAME).write_bytes(b"x")
    opened = open_git(path)
    assert opened is not None
    return opened


def conflicted(tree: WorkTree) -> None:
    """Leave the tree on wi/S-0001 with main and the branch each changed the file differently."""
    git(tree.path, "checkout", "--quiet", "-b", "wi/S-0001")
    (tree.path / NAME).write_bytes(b"branch")
    git(tree.path, "add", "--all")
    git(tree.path, "commit", "--quiet", "--message", "branch")
    git(tree.path, "checkout", "--quiet", "main")
    (tree.path / NAME).write_bytes(b"main")
    git(tree.path, "add", "--all")
    git(tree.path, "commit", "--quiet", "--message", "main")
    git(tree.path, "checkout", "--quiet", "wi/S-0001")


def test_an_untracked_name_that_is_not_utf8_is_listed_as_the_disk_spells_it(tree: WorkTree) -> None:
    assert tree.uncommitted_files() == [NAME]


def test_git_add_of_the_name_reaches_the_same_file(tree: WorkTree) -> None:
    tree.commit_files([Path(NAME)], "feat: cafe")
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=tree.path, check=True, capture_output=True
    ).stdout
    assert RAW in listed.split(b"\0")


def test_the_files_of_the_commit_hold_the_name(tree: WorkTree) -> None:
    sha = tree.commit_files([Path(NAME)], "feat: cafe")
    assert tree.changed_files(sha) == [NAME]


def test_the_files_of_several_commits_hold_the_name(tree: WorkTree) -> None:
    sha = tree.commit_files([Path(NAME)], "feat: cafe")
    assert tree.changed_files_of([sha]) == {sha: [NAME]}


def test_the_files_of_a_branch_hold_the_name(tree: WorkTree) -> None:
    git(tree.path, "checkout", "--quiet", "-b", "wi/S-0001")
    tree.commit_files([Path(NAME)], "feat: cafe")
    assert tree.branch_files() == [NAME]


def test_a_merge_that_conflicts_on_the_name_answers_it(tree: WorkTree) -> None:
    """The name is git's own, in the octal form it quotes, which is a Bug of its own."""
    conflicted(tree)
    assert tree.merge_branch("main", "merge main") == ['"src/caf\\351.txt"']


def test_a_merge_that_conflicts_on_the_name_is_taken_back(tree: WorkTree) -> None:
    conflicted(tree)
    tree.merge_branch("main", "merge main")
    assert not (tree.path / ".git" / "MERGE_HEAD").exists()
