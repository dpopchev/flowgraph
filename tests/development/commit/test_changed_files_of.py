"""The files of many commits, asked of the work tree at once, against the real git (B-0139).

Each answer is the one `changed_files` gives for the commit alone.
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


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str, message: str) -> str:
    """Write the file of that name, commit it under the message; the sha of the commit."""
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(f"{message}\n", encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", message)
    return git(cwd, "rev-parse", "HEAD")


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


def work_tree(checkout: Path, below: str = ".") -> WorkTree:
    """The work tree git finds from a directory of the checkout, as the commands open it."""
    opened = open_git(checkout / below)
    assert opened is not None
    return opened


def test_each_commit_answers_with_the_files_it_changed(checkout: Path) -> None:
    first = commit(checkout, "README", "first")
    second = commit(checkout, "src/pkg/a file é.py", "second")
    assert work_tree(checkout).changed_files_of([second, first]) == {
        first: ["README"],
        second: ["src/pkg/a file é.py"],
    }


def test_the_answers_are_those_of_changed_files_for_a_merge_and_an_unknown_sha(
    checkout: Path,
) -> None:
    commit(checkout, "README", "first")
    git(checkout, "switch", "--quiet", "--create", "wi/work")
    work = commit(checkout, "work.txt", "the work")
    git(checkout, "switch", "--quiet", "main")
    commit(checkout, "main.txt", "main moves on")
    git(checkout, "merge", "--quiet", "--no-ff", "--message", "land the work", "wi/work")
    merge = git(checkout, "rev-parse", "HEAD")
    asked = [work, merge, "0" * 40, "nothere"]
    tree = work_tree(checkout)
    assert tree.changed_files_of(asked) == {sha: tree.changed_files(sha) for sha in asked}
    assert tree.changed_files_of(asked)[merge] == ["work.txt"]
    assert tree.changed_files_of(asked)["0" * 40] is None


def test_an_empty_text_is_left_out_and_no_commit_asks_nothing(checkout: Path) -> None:
    sha = commit(checkout, "README", "first")
    assert work_tree(checkout).changed_files_of(["", sha, sha]) == {sha: ["README"]}
    assert work_tree(checkout).changed_files_of([""]) == {}
