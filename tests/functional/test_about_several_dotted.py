"""The criterion of B-0126: fgraph about of several ids refuses a dotted name nothing knows.

Run end to end through `run` on a record in the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1). A dotted name with no slash is
refused alone and among several ids alike; a file on the disk and a file a commit deleted are read.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
NOT_KNOWN = "nothere.txt"
ALSO = "also.txt"
NEW = "src/new.py"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A repository with a Story, a README.md on the disk and a file a later commit deleted."""
    fgraph_on_fake(["add", "story", "s one", *CRITERION], repo.checkout, repo)
    (repo.checkout / "README.md").write_text("a readme\n", encoding="utf-8")
    (repo.checkout / "gone.txt").write_text("gone\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "docs: a readme and a file", "README.md", "gone.txt")
    (repo.checkout / "gone.txt").unlink()
    repo.commit_all(repo.checkout, "chore: delete the file", "gone.txt")
    return repo.checkout


def about(checkout: Path, repo: FakeGit, *ids: str) -> Outcome:
    """fgraph about of the ids through, as text."""
    return fgraph_on_fake(["about", *ids, "--through"], checkout, repo)


def about_json(checkout: Path, repo: FakeGit, *ids: str) -> Outcome:
    """fgraph about of the ids through, as JSON."""
    return fgraph_on_fake(["about", *ids, "--through", "--format", "json"], checkout, repo)


class TestADottedNameNoOneKnowsAlone:
    def test_it_exits_with_two(self, checkout: Path, repo: FakeGit) -> None:
        assert about(checkout, repo, NOT_KNOWN).status == 2


class TestADottedNameNoOneKnowsAmongSeveralIds:
    def test_it_exits_with_two(self, checkout: Path, repo: FakeGit) -> None:
        assert about(checkout, repo, NOT_KNOWN, ALSO).status == 2

    def test_it_prints_nothing(self, checkout: Path, repo: FakeGit) -> None:
        assert about(checkout, repo, NOT_KNOWN, ALSO).out == ""

    def test_it_names_the_text_refused(self, checkout: Path, repo: FakeGit) -> None:
        assert (
            f"{NOT_KNOWN} is no term of the record, and no path"
            in about(checkout, repo, NOT_KNOWN, ALSO).err
        )


class TestAFileOnTheDiskAmongSeveralIds:
    def test_it_is_read_as_a_file(self, checkout: Path, repo: FakeGit) -> None:
        assert json.loads(about_json(checkout, repo, "README.md", NEW).out)["missing"] == [NEW]


class TestAFileACommitDeletedAmongSeveralIds:
    def test_it_is_read_as_a_path(self, checkout: Path, repo: FakeGit) -> None:
        assert about(checkout, repo, "gone.txt", NEW).status == 0
