"""The block of a Feature with the development on: written on main alone, each one commit.

A Story landed while its Feature is blocked starts no next one; the unblock starts it, with its
branch in a worktree of its own, in the commit of the unblock. Run end to end through `run` on the
fake of the port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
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
ADD_OTHER = ["add", "story", "another title", *CRITERION, "--parent", "F-0001"]
TASK_FOR_OTHER = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0002",
    "--output",
    "work.txt",
    "--check",
    "make test",
]
ADDED = (ADD_FEATURE, ADD_STORY, ADD_TASK, ADD_OTHER, TASK_FOR_OTHER)
BLOCK = ["block", "F-0001", "--reason", "the budget is not agreed", "--waiting-on", "the sponsor"]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LEAF = "S-0001-raise-the-stories-fgraph"
NEXT_LEAF = "S-0002-another-title"
FEATURE_FILE = ".fgraph/items/F-0001.toml"
NEXT_FILE = ".fgraph/items/S-0002.toml"
HELD = "F-0001 is blocked, waiting on the sponsor: unblock it first"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def last_commit(cwd: Path, repo: FakeGit) -> tuple[str, list[str]]:
    """The subject of the last commit of the branch cwd is on, and the files it holds."""
    head = repo.head(cwd)
    return head.message, repo.changed_files(head.sha) or []


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit, tmp_path: Path) -> Path:
    """The checkout of main of a repository whose started Feature holds S-0001 ready to land.

    The development is on and the commits of main hold what is added. The Feature is started
    with S-0001, whose one Task is worked and completed in the worktree of its branch; S-0002
    is in Backlog with a Task.
    """
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (*ADDED, ["start", "F-0001"]):
        fgraph(argv, path, repo, **UNCHECKED)
    worktree = tmp_path / "project.worktrees" / LEAF
    fgraph(["start", "T-0001"], worktree, repo, **UNCHECKED)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo, **UNCHECKED)
    return path


def test_the_block_of_a_feature_on_main_is_one_commit_with_its_file_alone(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(BLOCK, checkout, repo, **UNCHECKED)
    assert last_commit(checkout, repo) == ("fgraph: block F-0001 in the record", [FEATURE_FILE])


def test_the_block_of_a_feature_on_the_branch_of_its_story_is_refused(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    refused = fgraph(BLOCK, tmp_path / "project.worktrees" / LEAF, repo, **UNCHECKED)
    alone = f"the branch wi/{LEAF} writes S-0001 alone"
    assert (refused.status, refused.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: F-0001 is not written here: {alone}"],
    )


class TestAStoryOfABlockedFeatureLandedWhileTheNextIsInBacklog:
    @pytest.fixture
    def landed(self, checkout: Path, repo: FakeGit) -> Outcome:
        fgraph(BLOCK, checkout, repo, **UNCHECKED)
        return fgraph(LAND, checkout, repo, **UNCHECKED)

    def test_land_names_the_next_story_not_started_and_the_block(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        merge = repo.commits[repo.heads["main"]].parents[0][:7]
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {merge}\nrun: an action -> another\n"
            f"not started: S-0002 cannot start: {HELD}\n",
        )

    def test_unblock_names_the_next_story_started_then_its_branch_and_its_worktree(
        self, landed: Outcome, checkout: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = tmp_path / "project.worktrees" / NEXT_LEAF
        assert fgraph(["unblock", "F-0001"], checkout, repo, **UNCHECKED).out == (
            f"unblocked F-0001\nstarted S-0002\nbranch wi/{NEXT_LEAF} in {worktree}\n"
        )

    def test_the_unblock_and_the_start_are_one_commit_of_the_record_with_the_files_of_both(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        fgraph(["unblock", "F-0001"], checkout, repo, **UNCHECKED)
        assert last_commit(checkout, repo) == (
            "fgraph: unblock F-0001 and start S-0002 in the record",
            [FEATURE_FILE, NEXT_FILE],
        )
