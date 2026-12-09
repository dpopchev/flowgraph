"""The criterion of S-0111: the Stories of a started Feature start side by side, up to parallel.

The record turns the development on with `parallel = 3` and holds a Feature started with the first
of its four Stories, each with a Task. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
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
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
TITLES = ("alpha story", "beta story", "gamma story", "delta story")
THREE_AT_ONCE = "[development]\nenabled = true\nparallel = 3\n"
BRANCHES = {
    "S-0001": "wi/S-0001-alpha-story",
    "S-0002": "wi/S-0002-beta-story",
    "S-0003": "wi/S-0003-gamma-story",
}
REFUSAL = "S-0004 cannot start: development.parallel = 3, started already: S-0001, S-0002, S-0003"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def story_with_task(number: int) -> list[list[str]]:
    """The commands that add the Story of that number under F-0001 and one Task of it."""
    story = ["add", "story", TITLES[number - 1], *CRITERION, "--parent", "F-0001"]
    task = [
        "add",
        "task",
        "a task title",
        "--parent",
        f"S-000{number}",
        "--output",
        "an output",
        "--check",
        "make test",
    ]
    return [story, task]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main under parallel = 3: F-0001 started with S-0001, three in Backlog."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(THREE_AT_ONCE, encoding="utf-8")
    repo.commit_all(path, "chore: start three work items at once")
    stories = [argv for number in range(1, 5) for argv in story_with_task(number)]
    for argv in (ADD_FEATURE, *stories, ["start", "F-0001"]):
        fgraph(argv, path, repo)
    return path


class TestTheStoriesOfAStartedFeatureStartedSideBySideUnderParallelThree:
    @pytest.fixture
    def second(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0002"], checkout, repo)

    @pytest.fixture
    def third(self, checkout: Path, second: Outcome, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0003"], checkout, repo)

    @pytest.fixture
    def fourth(self, checkout: Path, third: Outcome, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0004"], checkout, repo)

    def test_start_of_the_second_exits_with_zero_naming_its_branch(self, second: Outcome) -> None:
        assert (second.status, second.out.splitlines()[0]) == (0, "started S-0002")

    def test_start_of_the_third_exits_with_zero_naming_its_branch(self, third: Outcome) -> None:
        assert (third.status, third.out.splitlines()[0]) == (0, "started S-0003")

    def test_the_branch_of_the_second_is_named_in_its_output(self, second: Outcome) -> None:
        assert second.out.splitlines()[1].startswith(f"branch {BRANCHES['S-0002']} in ")

    def test_the_branch_of_the_third_is_named_in_its_output(self, third: Outcome) -> None:
        assert third.out.splitlines()[1].startswith(f"branch {BRANCHES['S-0003']} in ")

    def test_each_branch_is_at_the_commit_of_its_start(self, repo: FakeGit, third: Outcome) -> None:
        assert repo.at(BRANCHES["S-0003"]).sha == repo.at("main").sha

    def test_each_worktree_has_its_branch_checked_out(
        self, repo: FakeGit, tmp_path: Path, third: Outcome
    ) -> None:
        worktrees = tmp_path / "project.worktrees"
        assert [
            repo.worktrees[worktrees / branch.removeprefix("wi/")] for branch in BRANCHES.values()
        ] == list(BRANCHES.values())

    def test_start_of_the_fourth_exits_with_two_naming_development_parallel_and_the_three_started(
        self, fourth: Outcome
    ) -> None:
        assert (fourth.status, fourth.err.splitlines()[-1]) == (2, f"fgraph: error: {REFUSAL}")
