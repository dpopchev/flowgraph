"""The commits since a time, asked of the work tree in one git command, against the real git.

Each answer is the committer time in UTC and the files a commit changed, a merge by what it
brought to its first parent. The identity and the dates of a commit come from the environment of
that commit, never from git config.
"""

import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, open_git

pytestmark = pytest.mark.edge

JANUARY = datetime(2026, 1, 10, 12, tzinfo=UTC)
FEBRUARY = datetime(2026, 2, 10, 12, tzinfo=UTC)
MARCH = datetime(2026, 3, 10, 12, tzinfo=UTC)
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str, when: datetime = JANUARY) -> str:
    """The output of the git command run in cwd at the time, stripped; a non-zero exit fails."""
    dates = {"GIT_AUTHOR_DATE": when.isoformat(), "GIT_COMMITTER_DATE": when.isoformat()}
    env = {**os.environ, **IDENTITY, **dates}
    done = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=env
    )
    return done.stdout.strip()


def commit(cwd: Path, name: str, when: datetime) -> None:
    """Write the file of that name and commit it, its author and committer time `when`."""
    (cwd / name).write_text(f"{name}\n", encoding="utf-8")
    git(cwd, "add", name, when=when)
    git(cwd, "commit", "--quiet", "--message", f"add {name}", when=when)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No git config of the machine reaches a commit of the test."""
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


def work_tree(checkout: Path) -> WorkTree:
    """The work tree git finds from the checkout, as the commands open it."""
    opened = open_git(checkout)
    assert opened is not None
    return opened


def test_each_commit_since_the_time_answers_its_time_and_its_files(checkout: Path) -> None:
    commit(checkout, "old.txt", JANUARY)
    commit(checkout, "a.txt", FEBRUARY)
    commit(checkout, "b.txt", MARCH)
    assert work_tree(checkout).changes_since(FEBRUARY) == [
        (MARCH, ["b.txt"]),
        (FEBRUARY, ["a.txt"]),
    ]


def test_a_commit_before_the_time_is_left_out(checkout: Path) -> None:
    commit(checkout, "old.txt", JANUARY)
    assert work_tree(checkout).changes_since(FEBRUARY) == []


def test_a_merge_answers_what_it_brought_to_its_first_parent_and_its_side_commit_none(
    checkout: Path,
) -> None:
    commit(checkout, "README", JANUARY)
    git(checkout, "switch", "--quiet", "--create", "wi/work")
    commit(checkout, "work.txt", FEBRUARY)
    git(checkout, "switch", "--quiet", "main")
    commit(checkout, "main.txt", FEBRUARY)
    git(checkout, "merge", "--quiet", "--no-ff", "--message", "land", "wi/work", when=MARCH)
    assert work_tree(checkout).changes_since(FEBRUARY) == [
        (MARCH, ["work.txt"]),
        (FEBRUARY, ["main.txt"]),
    ]


def test_a_repository_with_no_commit_answers_an_empty_list(checkout: Path) -> None:
    assert work_tree(checkout).changes_since(JANUARY) == []
