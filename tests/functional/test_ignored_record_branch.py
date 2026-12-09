"""The criterion of a branch on an ignored record: `fgraph start` makes the branch of the Story.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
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
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
MESSAGE = "feat: land the first Story"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def enable_development(project: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of the project."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A git repository on main whose `.gitignore` names the record, holding a Story with a Task.

    The config.toml of the record turns the development on, ignored as the rest of it.
    """
    path = repo.checkout
    (path / ".gitignore").write_text(".fgraph/\n", encoding="utf-8")
    repo.commit_all(path, "first")
    repo.ignore(".fgraph/")
    enable_development(path)
    fgraph(ADD_STORY, path, repo, **UNCHECKED)
    fgraph(ADD_TASK, path, repo, **UNCHECKED)
    return path


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """Where the worktree of the branch of the Story is checked out."""
    return tmp_path / WORKTREE


class TestAStoryStartedOnMainOnARecordGitIgnores:
    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0001"], checkout, repo, **UNCHECKED)

    def test_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_start_names_the_branch_and_its_worktree(
        self, started: Outcome, worktree: Path
    ) -> None:
        assert started.out == f"started S-0001\nbranch {BRANCH} in {worktree}\n"

    def test_start_warns_of_nothing(self, started: Outcome) -> None:
        assert started.err == ""

    def test_the_branch_is_checked_out_in_its_worktree(
        self, started: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert repo.worktrees[worktree] == BRANCH

    def test_the_branch_is_at_the_head_of_main(
        self, started: Outcome, checkout: Path, worktree: Path, repo: FakeGit
    ) -> None:
        assert repo.head(worktree).sha == repo.head(checkout).sha

    def test_no_commit_is_made(self, started: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 1

    def test_a_task_of_the_story_is_started_in_the_checkout_of_main(
        self, started: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        outcome = fgraph(["start", "T-0001"], checkout, repo, **UNCHECKED)
        assert (outcome.status, outcome.out) == (0, "started T-0001 of S-0001\n")


class TestAStoryLandedOnARecordGitIgnores:
    @pytest.fixture
    def landed(self, checkout: Path, worktree: Path, repo: FakeGit) -> Outcome:
        fgraph(["start", "S-0001"], checkout, repo, **UNCHECKED)
        fgraph(["start", "T-0001"], checkout, repo, **UNCHECKED)
        (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
        done = repo.commit_all(worktree, "feat: do the work")
        fgraph(["complete", "T-0001", "--commit", done], checkout, repo, **UNCHECKED)
        return fgraph(["land", "S-0001", "--message", MESSAGE], checkout, repo, **UNCHECKED)

    def test_land_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_land_names_the_merge_commit(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        head = repo.head(checkout).sha[:7]
        assert landed.out == f"landed S-0001 at {head}\nrun: an action -> another\n"

    def test_the_merge_commit_is_the_last_of_main_under_the_message(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == MESSAGE

    def test_the_record_is_not_committed(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert len([sha for sha in repo.head(checkout).after if sha]) + 1 == 3

    def test_status_lists_the_story_under_completed_with_the_merge_commit(
        self, landed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        sha = repo.head(checkout).sha[:7]
        assert fgraph(["status"], checkout, repo, **UNCHECKED).out.splitlines()[-2:] == [
            "Completed (1)",
            f"  S-0001  {sha}  Raise the Stories fgraph lists from 0 to 1",
        ]

    def test_the_branch_is_removed(self, landed: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert [name for name in repo.heads if name.startswith("wi/")] == []

    def test_the_worktree_is_removed(self, landed: Outcome, worktree: Path) -> None:
        assert not worktree.exists()


def test_a_story_started_off_main_on_a_record_git_ignores_names_main(
    checkout: Path, repo: FakeGit
) -> None:
    repo.switch(checkout, "a-feature")
    outcome = fgraph(["start", "S-0001"], checkout, repo, **UNCHECKED)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0001 starts on main: {checkout} is on a-feature"],
    )
