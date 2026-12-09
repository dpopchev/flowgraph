"""The start of a Feature with the development on: one commit, and the branch of its first Story.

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
ADD_ALONE = ["add", "story", "a title that stands alone", *CRITERION]
TASK_FOR_ALONE = [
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
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION, "--parent", "F-0001"]
ADD_TASK = [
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
ADDED = (ADD_ALONE, TASK_FOR_ALONE, ADD_FEATURE, ADD_STORY, ADD_TASK)
LEAF = "S-0002-raise-the-stories-fgraph"
BRANCH = f"wi/{LEAF}"
DEVELOPMENT_ON = "[development]\nenabled = true\n"
ONE_AT_ONCE = "[development]\nenabled = true\nparallel = 1\n"
REFUSAL = "F-0001 cannot start: development.parallel = 1, started already: S-0001"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def checkout_under(repo: FakeGit, config: str) -> Path:
    """The checkout of main under that config.toml, its commits holding ADDED.

    S-0001 stands alone and F-0001 holds S-0002, each Story in Backlog with one Task.
    """
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in ADDED:
        fgraph(argv, path, repo)
    return path


class TestAFeatureStartedOnMain:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        return checkout_under(repo, DEVELOPMENT_ON)

    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "F-0001"], checkout, repo)

    def test_start_names_the_branch_of_its_first_story_and_its_worktree(
        self, started: Outcome, tmp_path: Path
    ) -> None:
        worktree = tmp_path / "project.worktrees" / LEAF
        assert (started.status, started.out) == (
            0,
            f"started F-0001 with S-0002\nbranch {BRANCH} in {worktree}\n",
        )

    def test_the_start_is_one_commit_on_main(self, started: Outcome, repo: FakeGit) -> None:
        assert [message for _, message in repo.subjects("main")[-2:]] == [
            "fgraph: add T-0002 of S-0002 in the record",
            "fgraph: start F-0001 in the record",
        ]

    def test_the_commit_holds_the_file_of_the_feature_and_that_of_its_first_story(
        self, started: Outcome, repo: FakeGit
    ) -> None:
        assert repo.changed_files("main") == [
            ".fgraph/items/F-0001.toml",
            ".fgraph/items/S-0002.toml",
        ]

    def test_the_branch_of_its_first_story_is_at_the_commit_of_the_start(
        self, started: Outcome, repo: FakeGit
    ) -> None:
        assert repo.at(BRANCH).sha == repo.at("main").sha

    def test_the_branch_is_checked_out_in_its_worktree(
        self, started: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        worktree = tmp_path / "project.worktrees" / LEAF
        assert repo.worktrees[worktree] == BRANCH

    def test_a_feature_is_not_started_in_the_worktree_of_its_story(
        self, started: Outcome, checkout: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = tmp_path / "project.worktrees" / LEAF
        refused = fgraph(["start", "F-0001"], worktree, repo)
        assert (refused.status, refused.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: F-0001 starts on main, in {checkout}: {worktree} is on {BRANCH}",
        )


def test_a_slug_given_names_the_branch_of_the_first_story(repo: FakeGit) -> None:
    checkout = checkout_under(repo, DEVELOPMENT_ON)
    fgraph(["start", "F-0001", "--slug", "a-slug"], checkout, repo)
    assert [name for name in repo.heads if name.startswith("wi/")] == ["wi/S-0002-a-slug"]


class TestAFeatureStartedBesideAStartedStoryUnderParallelOne:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        path = checkout_under(repo, ONE_AT_ONCE)
        fgraph(["start", "S-0001"], path, repo)
        return path

    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "F-0001"], checkout, repo)

    def test_start_exits_with_two_naming_the_started_story(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {REFUSAL}"])

    def test_nothing_is_written_after_the_start_of_the_story_standing_alone(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(checkout), repo.at("main").message) == (
            [],
            "fgraph: start S-0001 in the record",
        )

    def test_no_branch_is_made_for_the_first_story_of_the_feature(
        self, refused: Outcome, repo: FakeGit
    ) -> None:
        assert [name for name in repo.heads if name.startswith("wi/")] == [
            "wi/S-0001-a-title-that-stands"
        ]
