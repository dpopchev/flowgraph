"""The completion of a Feature with the development on: its last Story landed on main.

The landing completes the Feature in the commit of the record that completes the Story; on the
branch of the Story nothing completes it. A Story landed while another of its Feature is in Backlog
is in `test_start_next_branch.py`. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION, "--parent", "F-0001"]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "work.txt",
    "--check",
    "make test",
]
ONE_STORY = (ADD_FEATURE, ADD_STORY, ADD_TASK)
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LEAF = "S-0001-raise-the-stories-fgraph"
BRANCH = f"wi/{LEAF}"
FEATURE_FILE = ".fgraph/items/F-0001.toml"
STORY_FILE = ".fgraph/items/S-0001.toml"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def ready_to_land(repo: FakeGit, added: Sequence[Sequence[str]]) -> Path:
    """The checkout of main of a repository whose started Feature holds S-0001 ready to land.

    The development is on and the commits of main hold what is added. The Feature is started
    with S-0001, whose one Task is worked and completed in the worktree of its branch.
    """
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (*added, ["start", "F-0001"]):
        fgraph(argv, checkout, repo, **UNCHECKED)
    worktree = repo.checkout.parent / "project.worktrees" / LEAF
    fgraph(["start", "T-0001"], worktree, repo, **UNCHECKED)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(
        ["complete", "T-0001", "--commit", done],
        worktree,
        repo,
        **UNCHECKED,
    )
    return checkout


class TestTheLastStoryOfAStartedFeatureLanded:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        return ready_to_land(repo, ONE_STORY)

    @pytest.fixture
    def landed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, repo, **UNCHECKED)

    def test_land_names_the_story_then_the_feature_completed_at_the_merge_commit(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        merge = repo.at("HEAD^").sha[:7]
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {merge}\nrun: an action -> another\ncompleted F-0001 at {merge}\n",
        )

    def test_the_complete_is_one_commit_of_the_record_with_the_files_of_both(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert (repo.at("main").message, repo.changed_files("main")) == (
            "fgraph: complete S-0001 and F-0001 in the record",
            [FEATURE_FILE, STORY_FILE],
        )

    def test_status_lists_the_feature_under_completed_with_the_merge_commit(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("HEAD^").sha[:7]
        assert fgraph(["status"], checkout, repo, **UNCHECKED).out == (
            f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  F-0001  {merge}  a feature title\n"
        )

    def test_nothing_is_left_to_commit(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.uncommitted(checkout) == []


class TestTheLastStoryOfAStartedFeatureCompletedOnItsBranch:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        ready_to_land(repo, ONE_STORY)
        return repo.checkout.parent / "project.worktrees" / LEAF

    @pytest.fixture
    def refused(self, worktree: Path, repo: FakeGit) -> Outcome:
        return fgraph(["complete", "S-0001", "--commit", "abc1234"], worktree, repo, **UNCHECKED)

    def test_complete_exits_with_two_naming_main_and_the_work_tree_on_it(
        self, refused: Outcome, repo: FakeGit, worktree: Path
    ) -> None:
        on_main = f"main, in {repo.checkout}"
        assert (refused.status, refused.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: S-0001 completes on {on_main}: {worktree} is on {BRANCH}",
        )

    def test_nothing_is_written(self, refused: Outcome, worktree: Path, repo: FakeGit) -> None:
        assert repo.uncommitted(worktree) == []
