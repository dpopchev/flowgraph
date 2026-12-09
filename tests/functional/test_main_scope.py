"""The criterion of the scope of main: a Task of a started Story is written in its worktree.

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
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with one Task, started on its worktree branch."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


class TestATaskAddedToAStartedStoryInTheCheckoutOfMain:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(ADD_TASK, checkout, repo)

    def test_add_task_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_add_task_names_the_worktree_of_the_story(
        self, refused: Outcome, worktree: Path
    ) -> None:
        assert refused.err.splitlines()[-1:] == [
            f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"
        ]

    def test_nothing_is_written_on_main(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(checkout), repo.head(checkout).message) == (
            [],
            "fgraph: start S-0001 in the record",
        )


def test_a_task_of_a_started_story_started_in_the_checkout_of_main_is_refused(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(["start", "T-0001"], checkout, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"],
    )


def test_a_task_added_to_a_started_story_in_its_worktree_is_written(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(ADD_TASK, worktree, repo)
    assert (outcome.status, outcome.out) == (0, "added T-0002 to S-0001\n")


def test_a_task_added_on_main_to_a_started_story_without_a_worktree_is_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    repo.remove_worktree(worktree)
    outcome = fgraph(ADD_TASK, checkout, repo)
    assert (outcome.status, outcome.out) == (0, "added T-0002 to S-0001\n")
