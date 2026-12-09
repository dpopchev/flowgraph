"""The criterion of starting on main: a Story started in the worktree of another is refused.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1).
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
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 started on its worktree branch, S-0002 in Backlog."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_OTHER, ADD_TASK, TASK_FOR_OTHER, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


class TestAnotherStoryStartedInTheWorktreeOfAStartedStory:
    @pytest.fixture
    def refused(self, worktree: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0002"], worktree, repo)

    def test_start_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_start_names_the_checkout_to_start_it_in(
        self, refused: Outcome, checkout: Path, worktree: Path
    ) -> None:
        assert refused.err.splitlines()[-1:] == [
            f"fgraph: error: S-0002 starts on main, in {checkout}: {worktree} is on {BRANCH}"
        ]

    def test_nothing_is_written_in_the_worktree(
        self, refused: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(worktree), repo.head(worktree).message) == (
            [],
            "fgraph: start S-0001 in the record",
        )

    def test_no_branch_is_made(self, refused: Outcome, repo: FakeGit) -> None:
        assert [name for name in repo.heads if name.startswith("wi/S-0002-")] == []


def test_a_story_started_in_a_checkout_on_another_branch_names_that_branch(
    checkout: Path, repo: FakeGit
) -> None:
    repo.switch(checkout, "a-feature")
    outcome = fgraph(["start", "S-0002"], checkout, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0002 starts on main: {checkout} is on a-feature"],
    )


def test_a_story_started_in_the_checkout_of_main_is_started(checkout: Path, repo: FakeGit) -> None:
    outcome = fgraph(["start", "S-0002", "--slug", "another"], checkout, repo)
    assert (outcome.status, outcome.out.splitlines()[:1]) == (0, ["started S-0002"])


def test_a_task_started_in_the_worktree_of_its_story_is_started(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(["start", "T-0001"], worktree, repo)
    assert (outcome.status, outcome.out) == (0, "started T-0001 of S-0001\n")
