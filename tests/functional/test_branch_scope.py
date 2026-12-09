"""The criterion of the scope of a branch: on the branch of a Story fgraph writes that Story alone.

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
ADD_THIRD = ["add", "story", "a third title", *CRITERION]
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
ALONE = f"the branch {BRANCH} writes S-0001 alone"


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


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1:]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 started on its worktree branch, two Stories in Backlog."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_OTHER, ADD_THIRD, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def branch(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the branch of the started Story."""
    return tmp_path / WORKTREE


class TestATaskAddedToAnotherStoryOnTheBranchOfAStartedStory:
    @pytest.fixture
    def refused(self, branch: Path, repo: FakeGit) -> Outcome:
        return fgraph(TASK_FOR_OTHER, branch, repo)

    def test_add_task_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_add_task_names_the_story_the_branch_owns(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[-1:] == [
            f"fgraph: error: S-0002 is not written here: {ALONE}"
        ]

    def test_nothing_is_written_on_the_branch(
        self, refused: Outcome, branch: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(branch), repo.head(branch).message) == (
            [],
            "fgraph: start S-0001 in the record",
        )


def test_a_task_added_to_its_own_story_on_the_branch_is_written(
    branch: Path, repo: FakeGit
) -> None:
    outcome = fgraph(ADD_TASK, branch, repo)
    assert (outcome.status, outcome.out) == (0, "added T-0002 to S-0001\n")


def test_a_story_added_on_the_branch_is_refused(branch: Path, repo: FakeGit) -> None:
    assert refusal(fgraph(ADD_STORY, branch, repo)) == (
        2,
        [
            f"fgraph: error: S-0004 is not written here: {ALONE}; put the finding in your"
            " hand-back and the coordinator files it on main with fgraph add --filed-during S-0001"
        ],
    )


def test_a_reorder_on_the_branch_is_refused(branch: Path, repo: FakeGit) -> None:
    assert refusal(fgraph(["reorder", "S-0003", "--before", "S-0002"], branch, repo)) == (
        2,
        [f"fgraph: error: the Backlog is not reordered here: {ALONE}"],
    )


def test_a_task_added_to_another_story_in_the_checkout_of_main_is_written(
    checkout: Path, repo: FakeGit
) -> None:
    outcome = fgraph(TASK_FOR_OTHER, checkout, repo)
    assert (outcome.status, outcome.out) == (0, "added T-0002 to S-0002\n")
