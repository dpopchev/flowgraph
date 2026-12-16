"""The git step that lists the files a worktree differs in from a commit, against the real git.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.before_git import checked_out_at
from flowgraph.development.tag_git import differs_from
from flowgraph.development.work_tree import open_git

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, files: dict[str, str]) -> str:
    """Commit those files with that content in cwd; the whole sha."""
    for name, content in files.items():
        (cwd / name).write_text(content, encoding="utf-8")
    git(cwd, "add", "--all")
    git(cwd, "commit", "--quiet", "--message", "write")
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
def top(tmp_path: Path) -> Path:
    """A repository on main whose first commit holds VERSION and app.py, ignoring .venv."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, {"VERSION": "0.1.0\n", "app.py": "a\n", ".gitignore": ".venv\n"})
    return path


def bumped_in_folder(top: Path, commit: str, *, more: str = "", gone: str = "") -> list[str]:
    """What differs from the commit once VERSION is written 0.2.0 in a worktree of its parent,
    the file `more` made, the file `gone` removed and an ignored file made beside them."""
    with checked_out_at(top, f"{commit}^") as folder:
        (folder / "VERSION").write_text("0.2.0\n", encoding="utf-8")
        (folder / ".venv").write_text("made\n", encoding="utf-8")
        if more:
            (folder / more).write_text("more\n", encoding="utf-8")
        if gone:
            (folder / gone).unlink()
        return differs_from(top, folder, commit)


def test_a_commit_the_folder_reproduces_differs_in_no_file(top: Path) -> None:
    bump = commit(top, {"VERSION": "0.2.0\n"})
    assert bumped_in_folder(top, bump) == []


def test_a_commit_that_changes_one_more_file_differs_in_that_file(top: Path) -> None:
    lookalike = commit(top, {"VERSION": "0.2.0\n", "app.py": "b\n"})
    assert bumped_in_folder(top, lookalike) == ["app.py"]


def test_a_file_the_folder_adds_is_listed(top: Path) -> None:
    bump = commit(top, {"VERSION": "0.2.0\n"})
    assert bumped_in_folder(top, bump, more="extra.txt") == ["extra.txt"]


def test_a_file_the_folder_lacks_is_listed(top: Path) -> None:
    bump = commit(top, {"VERSION": "0.2.0\n"})
    assert bumped_in_folder(top, bump, gone="app.py") == ["app.py"]


def test_a_file_git_ignores_is_not_listed(top: Path) -> None:
    bump = commit(top, {"VERSION": "0.2.0\n"})
    assert ".venv" not in bumped_in_folder(top, bump, more="other.txt")


def test_open_git_binds_it_on_the_steps_of_a_release(top: Path) -> None:
    bump = commit(top, {"VERSION": "0.2.0\n"})
    work_tree = open_git(top)
    assert work_tree is not None
    with work_tree.checked_out_at(f"{bump}^") as folder:
        (folder / "VERSION").write_text("0.2.0\n", encoding="utf-8")
        assert work_tree.release.differs_from(folder, bump) == []
