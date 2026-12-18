"""The next Story of a Feature with the development on: the landing of the one before starts it.

The landing commits the completion and the start as one commit of the record and checks the
branch of the next Story out at it, in a worktree of its own; a next Story that cannot start
leaves the landing as it is. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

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
ADD_ALONE = ["add", "story", "a title that stands alone", *CRITERION]
TASK_FOR_ALONE = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0003",
    "--output",
    "work.txt",
    "--check",
    "make test",
]
SECOND_WITHOUT_A_TASK = (ADD_FEATURE, ADD_STORY, ADD_TASK, ADD_OTHER)
TWO_STORIES = (*SECOND_WITHOUT_A_TASK, TASK_FOR_OTHER)
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LEAF = "S-0001-raise-the-stories-fgraph"
BRANCH = f"wi/{LEAF}"
NEXT_LEAF = "S-0002-another-title"
NEXT_BRANCH = f"wi/{NEXT_LEAF}"
STORY_FILE = ".fgraph/items/S-0001.toml"
NEXT_FILE = ".fgraph/items/S-0002.toml"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks unrun."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def branches(repo: FakeGit) -> list[str]:
    """The branches of work items of the repository, by name."""
    return sorted(name for name in repo.heads if name.startswith("wi/"))


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def ready_to_land(repo: FakeGit, tmp_path: Path, added: Sequence[Sequence[str]]) -> Path:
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
        fgraph(argv, checkout, repo)
    worktree = tmp_path / "project.worktrees" / LEAF
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return checkout


class TestAStoryOfAStartedFeatureLandedWhileTheNextIsInBacklog:
    @pytest.fixture
    def checkout(self, tmp_path: Path, repo: FakeGit) -> Path:
        return ready_to_land(repo, tmp_path, TWO_STORIES)

    @pytest.fixture
    def landed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, repo)

    def test_land_names_the_next_story_started_then_its_branch_and_its_worktree(
        self, landed: Outcome, checkout: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("main^").sha[:7]
        worktree = tmp_path / "project.worktrees" / NEXT_LEAF
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {merge}\nrun: an action -> another\n"
            f"started S-0002\nbranch {NEXT_BRANCH} in {worktree}\n",
        )

    def test_the_complete_and_the_start_are_one_commit_of_the_record_with_the_files_of_both(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (
            repo.at("main").message,
            repo.changed_files("main"),
        ) == ("fgraph: complete S-0001 and start S-0002 in the record", [STORY_FILE, NEXT_FILE])

    def test_the_branch_of_the_next_story_is_at_that_commit_of_the_record(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.heads[NEXT_BRANCH] == repo.heads["main"]

    def test_the_branch_of_the_next_story_is_the_one_left_checked_out_in_its_worktree(
        self, landed: Outcome, checkout: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = tmp_path / "project.worktrees" / NEXT_LEAF
        assert (
            branches(repo),
            repo.worktrees[worktree],
        ) == ([NEXT_BRANCH], NEXT_BRANCH)

    def test_a_task_of_the_next_story_is_started_in_its_worktree(
        self, landed: Outcome, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = tmp_path / "project.worktrees" / NEXT_LEAF
        assert fgraph(["start", "T-0002"], worktree, repo).out == "started T-0002 of S-0002\n"

    def test_status_lists_the_next_story_started_under_the_feature(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert fgraph(["status"], checkout, repo).out == (
            "Backlog (0)\n"
            "In Progress (1)\n"
            "  F-0001  1/2 W  a feature title\n"
            "    S-0002  0/1 T  another title\n"
            "    S-0001  1/1 T  Raise the Stories fgraph lists\n"
            "Completed (0)\n"
        )

    def test_nothing_is_left_to_commit(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.uncommitted(checkout) == []


class TestAStoryLandedWhileTheNextOfItsStartedFeatureHasNoTask:
    @pytest.fixture
    def checkout(self, tmp_path: Path, repo: FakeGit) -> Path:
        path = ready_to_land(repo, tmp_path, (ADD_FEATURE, ADD_STORY, ADD_TASK))
        fgraph(ADD_OTHER, path, repo)
        return path

    @pytest.fixture
    def landed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, repo)

    def test_land_names_the_next_story_not_started_and_why(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("main^").sha[:7]
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {merge}\nrun: an action -> another\n"
            "not started: S-0002 has no Task to start with\n",
        )

    def test_the_complete_is_committed_with_the_file_of_the_story_alone(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (
            repo.at("main").message,
            repo.changed_files("main"),
        ) == ("fgraph: complete S-0001 in the record", [STORY_FILE])

    def test_no_branch_is_left(self, landed: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert branches(repo) == []


class TestAStoryLandedWhileAsManyWorkItemsAreStartedAsParallelStarts:
    """A Story standing alone is started beside S-0001, then `parallel` is set to 1."""

    @pytest.fixture
    def checkout(self, tmp_path: Path, repo: FakeGit) -> Path:
        path = ready_to_land(repo, tmp_path, TWO_STORIES)
        for argv in (ADD_ALONE, TASK_FOR_ALONE, ["start", "S-0003"]):
            fgraph(argv, path, repo)
        fgraph(["config", "set", "development.parallel", "1"], path, repo)
        return path

    @pytest.fixture
    def landed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, repo)

    def test_land_names_the_next_story_not_started_the_key_and_the_started_story(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("main^").sha[:7]
        refusal = "S-0002 cannot start: development.parallel = 1, started already: S-0003"
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {merge}\nrun: an action -> another\nnot started: {refusal}\n",
        )

    def test_status_lists_the_feature_in_progress_with_no_story_started_under_it(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        listed = fgraph(["status"], checkout, repo).out.splitlines()
        assert [line for line in listed if "F-0001" in line or "S-0002" in line] == [
            "  F-0001  1/2 W  a feature title",
            "    S-0002  [1 T]  another title",
        ]


class TestAStoryOfAStartedFeatureCompletedOnItsBranchWhileTheNextIsInBacklog:
    @pytest.fixture
    def worktree(self, tmp_path: Path, repo: FakeGit) -> Path:
        ready_to_land(repo, tmp_path, TWO_STORIES)
        return tmp_path / "project.worktrees" / LEAF

    @pytest.fixture
    def refused(self, worktree: Path, repo: FakeGit) -> Outcome:
        return fgraph(["complete", "S-0001", "--commit", "abc1234"], worktree, repo)

    def test_complete_exits_with_two_naming_main_and_the_work_tree_on_it(
        self, refused: Outcome, tmp_path: Path, worktree: Path
    ) -> None:
        on_main = f"main, in {tmp_path / 'project'}"
        assert (refused.status, refused.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: S-0001 completes on {on_main}: {worktree} is on {BRANCH}",
        )

    def test_nothing_is_written_on_the_branch(
        self, refused: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert (
            repo.uncommitted(worktree),
            repo.head(worktree).message,
        ) == (
            [],
            "fgraph: complete T-0001 of S-0001 in the record",
        )

    def test_its_landing_then_lands_it(
        self, refused: Outcome, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert fgraph(LAND, tmp_path / "project", repo).status == 0


@pytest.fixture
def on_another_branch(repo: FakeGit) -> Path:
    """The checkout on the branch `other`, its S-0001 ready to complete there, the next in Backlog.

    S-0001 is worked on main with the development off, so its record is the one of the checkout;
    the development is then turned on and the branch `other` checked out.
    """
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / "README").write_text("a project\n", encoding="utf-8")
    repo.commit_all(checkout, "first", "README")
    worked = (
        ["start", "F-0001"],
        ["start", "T-0001"],
        ["complete", "T-0001", "--commit", "abc1234"],
    )
    for argv in (*TWO_STORIES, *worked, ["config", "set", "development.enabled", "true"]):
        fgraph(argv, checkout, repo)
    repo.switch(checkout, "other")
    return checkout


def test_a_completion_on_another_branch_exits_with_two_naming_main(
    on_another_branch: Path, repo: FakeGit
) -> None:
    refused = fgraph(["complete", "S-0001", "--commit", "abc1234"], on_another_branch, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        f"fgraph: error: S-0001 completes on main: {on_another_branch} is on other",
    )


def test_a_completion_on_another_branch_starts_no_next_work_item_there(
    on_another_branch: Path, repo: FakeGit
) -> None:
    fgraph(["complete", "S-0001", "--commit", "abc1234"], on_another_branch, repo)
    assert branches(repo) == []
