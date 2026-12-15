"""The criterion of landing: `fgraph land` leaves the Story Completed at the merge of its branch.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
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
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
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
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
STORY_FILE = ".fgraph/items/S-0001.toml"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks unrun."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def enable_development(project: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of the project."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def started(repo: FakeGit, tmp_path: Path) -> Path:
    """The checkout of main of a repository holding a started Story with its worktree branch.

    Its one Task is started in the worktree, and the work of the Task is committed there.
    """
    checkout = repo.checkout
    enable_development(checkout)
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    return checkout


@pytest.fixture
def ready(started: Path, repo: FakeGit, tmp_path: Path) -> Path:
    """The checkout of main, every Task of the started Story completed on its worktree branch."""
    worktree = tmp_path / WORKTREE
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    return started


class TestAStoryLandedInTheCheckoutOfMain:
    @pytest.fixture
    def landed(self, ready: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, ready, repo)

    def test_land_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_land_names_the_story_and_the_merge_commit(
        self, landed: Outcome, ready: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("main^").sha[:7]
        assert landed.out == f"landed S-0001 at {merge}\nrun: an action -> another\n"

    def test_status_lists_it_under_completed_with_the_merge_commit(
        self, landed: Outcome, ready: Path, repo: FakeGit
    ) -> None:
        merge = repo.at("main^").sha[:7]
        assert fgraph(["status"], ready, repo).out == (
            f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  S-0001  {merge}  {TITLE}\n"
        )

    def test_the_merge_commit_is_worded_by_the_developer(
        self, landed: Outcome, ready: Path, repo: FakeGit
    ) -> None:
        assert repo.at("main^").message == "feat: land the first Story"

    def test_the_merge_commit_joins_main_and_the_branch(
        self, landed: Outcome, ready: Path, repo: FakeGit
    ) -> None:
        assert len(repo.at("main^").parents) == 2

    def test_the_work_of_the_branch_is_on_main(self, landed: Outcome, ready: Path) -> None:
        assert (ready / "work.txt").read_text(encoding="utf-8") == "the work of the Task\n"

    def test_the_complete_is_committed_by_fgraph_with_the_file_of_the_story(
        self, landed: Outcome, ready: Path, repo: FakeGit
    ) -> None:
        assert (
            repo.at("main").message,
            repo.changed_files("main"),
        ) == ("fgraph: complete S-0001 in the record", [STORY_FILE])

    def test_the_worktree_of_the_branch_is_removed(self, landed: Outcome, tmp_path: Path) -> None:
        assert not (tmp_path / WORKTREE).exists()

    def test_the_branch_is_removed(self, landed: Outcome, ready: Path, repo: FakeGit) -> None:
        assert [name for name in repo.heads if name.startswith("wi/")] == []

    def test_nothing_is_left_to_commit(self, landed: Outcome, ready: Path, repo: FakeGit) -> None:
        assert repo.uncommitted(ready) == []


class TestALandWithATaskNotCompleted:
    @pytest.fixture
    def refused(self, started: Path, repo: FakeGit) -> tuple[Outcome, str]:
        before = repo.heads["main"]
        return fgraph(LAND, started, repo), before

    def test_land_exits_with_two(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].status == 2

    def test_land_names_the_task_to_complete_first(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].err.splitlines()[-1:] == [
            "fgraph: error: S-0001 has Tasks to complete first: T-0001"
        ]

    def test_nothing_is_merged(
        self, refused: tuple[Outcome, str], started: Path, repo: FakeGit
    ) -> None:
        assert (repo.heads["main"], repo.uncommitted(started)) == (refused[1], [])

    def test_the_branch_stays(
        self, refused: tuple[Outcome, str], started: Path, repo: FakeGit
    ) -> None:
        assert [name for name in repo.heads if name.startswith("wi/")] == [BRANCH]


def test_a_land_in_a_checkout_that_is_not_on_main_exits_with_two_and_names_it(
    ready: Path, tmp_path: Path, repo: FakeGit
) -> None:
    outcome = fgraph(LAND, tmp_path / WORKTREE, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0001 lands on main: {tmp_path / WORKTREE} is on {BRANCH}"],
    )


def test_a_land_of_a_story_without_a_branch_exits_with_two_and_names_it(
    ready: Path, repo: FakeGit
) -> None:
    fgraph(ADD_OTHER, ready, repo)
    outcome = fgraph(["land", "S-0002", "--message", "feat: land another"], ready, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: S-0002 has no branch wi/S-0002-* to land"],
    )


def test_a_land_outside_a_git_work_tree_exits_with_two_and_names_the_record(
    tmp_path: Path, repo: FakeGit
) -> None:
    enable_development(tmp_path)
    fgraph(ADD_STORY, tmp_path, repo)
    outcome = fgraph(LAND, tmp_path, repo)
    record = tmp_path / ".fgraph"
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0001 cannot land: {record} is not inside a git work tree"],
    )


def test_a_land_of_a_task_exits_with_two(ready: Path, repo: FakeGit) -> None:
    outcome = fgraph(["land", "T-0001", "--message", "feat: land a Task"], ready, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: 'T-0001' is no Story, Upkeep, Bug, Spike or Risk id"],
    )
