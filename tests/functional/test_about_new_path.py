"""The criterion of B-0100: fgraph about of a path with a slash no commit knows answers as a file.

Run end to end through `run` on a record in a real git repository in a temporary directory, never
a faked git; the identity of its commits comes from the environment and no git config is read.
"""

import json
import subprocess
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_git

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
NEW = "src/pkgx/other.py"


def git(cwd: Path, *args: str) -> None:
    """Run the git command in cwd; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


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
    """A git repository with one commit of a file no record item knows; the path NEW is not in it."""
    git(tmp_path, "init", "--quiet", "--initial-branch", "main")
    (tmp_path / "README.md").write_text("a readme\n", encoding="utf-8")
    git(tmp_path, "add", "README.md")
    git(tmp_path, "commit", "--quiet", "--message", "docs: a readme")
    return tmp_path


class TestAPathWithASlashNoCommitKnows:
    @pytest.fixture
    def about(self, checkout: Path) -> Outcome:
        return fgraph_on_git(["about", NEW], checkout)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_says_no_commit_touched_it(self, about: Outcome) -> None:
        assert about.out == f"no commit of the record touched {NEW}\n"


class TestAPathWithASlashNoCommitKnowsAsJson:
    @pytest.fixture
    def about(self, checkout: Path) -> Outcome:
        return fgraph_on_git(["about", NEW, "--format", "json"], checkout)

    def test_about_lists_no_commit_touching_it(self, about: Outcome) -> None:
        assert json.loads(about.out)["touched_by"] == []


class TestADirectoryWithASlashRefused:
    @pytest.fixture
    def about(self, checkout: Path) -> Outcome:
        (checkout / "src" / "pkgx").mkdir(parents=True)
        return fgraph_on_git(["about", "src/pkgx"], checkout)

    def test_about_exits_with_two(self, about: Outcome) -> None:
        assert about.status == 2


class TestAPatternWithASlashRefused:
    @pytest.fixture
    def about(self, checkout: Path) -> Outcome:
        return fgraph_on_git(["about", "src/*.py"], checkout)

    def test_about_exits_with_two(self, about: Outcome) -> None:
        assert about.status == 2
