"""The criterion of the development off: a start is committed on main and makes no branch.

A record that holds no `config.toml` has the development off. Run end to end through `run` on the
fake of the port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TITLE = "Raise the Stories fgraph lists from 0 to 1"
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo) for argv in argvs]
    return outcomes[-1]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main whose record holds no config.toml, and a Story with one Task."""
    path = repo.checkout
    runs(path, repo, ADD_STORY, ADD_TASK)
    return path


class TestAStoryStartedInARecordWithNoConfig:
    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0001"], checkout, repo)

    def test_start_names_the_story_alone_and_writes_no_error(self, started: Outcome) -> None:
        assert started == Outcome(0, "started S-0001\n", "")

    def test_the_start_is_the_commit_of_main_the_one_branch(
        self, started: Outcome, repo: FakeGit
    ) -> None:
        assert [(name, repo.at(name).message) for name in repo.heads] == [
            ("main", "fgraph: start S-0001 in the record")
        ]

    def test_git_lists_no_new_worktree(self, started: Outcome, repo: FakeGit) -> None:
        assert len(repo.worktrees) == 1


@pytest.mark.parametrize(
    ("argvs", "item"),
    [
        ([["start", "S-0001", "--slug", "a-slug"]], "S-0001"),
        (
            [
                ["add", "feature", "a feature title", "--criterion", "a criterion"],
                ["add", "story", "another title", *CRITERION, "--parent", "F-0001"],
                ["add", "task", "a task title", "--parent", "S-0002", "--output", "an output"],
                ["start", "F-0001", "--slug", "a-slug"],
            ],
            "F-0001",
        ),
    ],
    ids=["work-item", "feature"],
)
def test_a_start_given_a_slug_exits_with_two_and_names_the_key_that_turns_the_development_on(
    argvs: list[list[str]], item: str, checkout: Path, repo: FakeGit
) -> None:
    refused = runs(checkout, repo, *argvs)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        f"fgraph: error: {item} takes no --slug: the development is off, so its start makes no"
        f" branch -- set development.enabled = true in {checkout / '.fgraph' / 'config.toml'}",
    )


def test_a_start_outside_a_git_work_tree_warns_of_nothing(tmp_path: Path, repo: FakeGit) -> None:
    assert runs(tmp_path, repo, ADD_STORY, ADD_TASK, ["start", "S-0001"]).err == ""


class TestAStoryLandedInARecordWithNoConfig:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return runs(
            checkout,
            repo,
            ["start", "S-0001"],
            ["start", "T-0001"],
            ["complete", "T-0001", "--commit", "abc1234"],
            ["land", "S-0001", "--message", "feat: land the first Story"],
        )

    def test_land_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_land_names_the_set_that_turns_the_development_on(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[-1] == (
            "fgraph: error: S-0001 cannot land: the development is off"
            " -- run fgraph config set development.enabled true"
        )
