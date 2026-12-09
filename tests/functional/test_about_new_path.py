"""The criterion of B-0100: fgraph about of a path with a slash no commit knows answers as a file.

Run end to end through `run` on a record in the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NEW = "src/pkgx/other.py"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A repository with one commit of a file no record item knows, NEW not among them."""
    (repo.checkout / "README.md").write_text("a readme\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "docs: a readme", "README.md")
    return repo.checkout


class TestAPathWithASlashNoCommitKnows:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph_on_fake(["about", NEW], checkout, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_says_no_commit_touched_it(self, about: Outcome) -> None:
        assert about.out == f"no commit of the record touched {NEW}\n"


class TestAPathWithASlashNoCommitKnowsAsJson:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph_on_fake(["about", NEW, "--format", "json"], checkout, repo)

    def test_about_lists_no_commit_touching_it(self, about: Outcome) -> None:
        assert json.loads(about.out)["touched_by"] == []


class TestADirectoryWithASlashRefused:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        (checkout / "src" / "pkgx").mkdir(parents=True)
        return fgraph_on_fake(["about", "src/pkgx"], checkout, repo)

    def test_about_exits_with_two(self, about: Outcome) -> None:
        assert about.status == 2


class TestAPatternWithASlashRefused:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph_on_fake(["about", "src/*.py"], checkout, repo)

    def test_about_exits_with_two(self, about: Outcome) -> None:
        assert about.status == 2
