"""The criterion of parallel: a Story started beside as many as `[development] parallel` is refused.

The record turns the development on with `parallel = 1` and holds a started Story. Run end to end
through `run` on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
TASK_FOR_OTHER = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0002",
    "--output",
    "an output",
    "--check",
    "make test",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
ONE_AT_ONCE = "[development]\nenabled = true\nparallel = 1\n"
REFUSAL = "S-0002 cannot start: development.parallel = 1, started already: S-0001"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def limit_to_one(repo: FakeGit) -> None:
    """Commit the config.toml of the record of the checkout: the development on, parallel = 1."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(ONE_AT_ONCE, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: start one work item at once")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main under parallel = 1: S-0001 started, S-0002 in Backlog with a Task."""
    path = repo.checkout
    limit_to_one(repo)
    for argv in (ADD_STORY, ADD_OTHER, ADD_TASK, TASK_FOR_OTHER, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


class TestASecondStoryStartedBesideAStartedOneUnderParallelOne:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0002"], checkout, repo)

    def test_start_exits_with_two_naming_the_started_story(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {REFUSAL}"])

    def test_nothing_is_written_after_the_start_of_the_first_story(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(checkout), repo.at("main").message) == (
            [],
            "fgraph: start S-0001 in the record",
        )

    def test_the_branch_of_the_first_story_is_the_one_branch_of_a_work_item(
        self, refused: Outcome, repo: FakeGit
    ) -> None:
        assert [name for name in repo.heads if name.startswith("wi/")] == [BRANCH]
