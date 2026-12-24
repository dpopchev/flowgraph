"""The adapter that reads the value of the key fgraph.record as typed, against the real git.

The identity of every commit comes from the environment; the global configuration is a file of
the test, so the one key read is the one the test sets.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.config_git import record_value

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
    """The identity of every commit from the environment, and an empty global configuration."""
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


def test_no_key_has_no_value(checkout: Path) -> None:
    assert record_value(checkout) is None


def test_an_absolute_key_has_its_value_as_typed(checkout: Path) -> None:
    git(checkout, "config", "fgraph.record", str(checkout / "record"))
    assert record_value(checkout) == str(checkout / "record")


def test_a_relative_key_has_its_value_as_typed(checkout: Path) -> None:
    git(checkout, "config", "fgraph.record", "record")
    assert record_value(checkout) == "record"


def test_an_empty_key_has_no_value(checkout: Path) -> None:
    git(checkout, "config", "fgraph.record", "")
    assert record_value(checkout) is None


def test_a_directory_in_no_work_tree_has_no_value(tmp_path: Path) -> None:
    assert record_value(tmp_path) is None
