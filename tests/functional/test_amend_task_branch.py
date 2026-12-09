"""The criterion of S-0144, with the development on: where the amend of a Task is written.

In the worktree of a started work item, as one commit of its branch; on main it is refused naming
that worktree. Run end to end through `run` on the fake of the port of git,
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
AMEND_SECOND = ["amend", "T-0002", "--title", "a new title"]
AMEND_THIRD = ["amend", "T-0003", "--title", "a new title"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
STORY_FILE = ".fgraph/items/S-0001.toml"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def task(parent: str) -> list[str]:
    """The command that adds a Task with a check to that work item."""
    return [
        *("add", "task", "a task title", "--parent", parent),
        *("--output", "an output", "--check", "make test"),
    ]


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with T-0001 and T-0002 started, S-0002 with T-0003."""
    path = repo.checkout
    turn_development_on(repo)
    adds = (ADD_STORY, task("S-0001"), task("S-0001"), ADD_OTHER, task("S-0002"))
    for argv in (*adds, ["start", "S-0001"]):
        fgraph(argv, path, repo, **UNCHECKED)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


def test_the_amend_in_the_worktree_is_one_commit_of_its_branch_holding_its_file_alone(
    worktree: Path,
    repo: FakeGit,
) -> None:
    outcome = fgraph(AMEND_SECOND, worktree, repo, **UNCHECKED)
    head = repo.head(worktree)
    assert (outcome.status, outcome.out, head.message, repo.changed_files(head.sha)) == (
        0,
        "amended T-0002 of S-0001\n",
        "fgraph: amend T-0002 of S-0001 in the record",
        [STORY_FILE],
    )


class TestTheAmendOfATaskOfAStartedWorkItemOnMain:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(AMEND_SECOND, checkout, repo, **UNCHECKED)

    def test_it_is_refused_naming_the_worktree(self, refused: Outcome, worktree: Path) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (
            2,
            [
                "fgraph: error: S-0001 is started: its Tasks are written in its worktree,"
                f" {worktree}"
            ],
        )

    def test_nothing_is_written_on_main(
        self, refused: Outcome, checkout: Path, worktree: Path, repo: FakeGit
    ) -> None:
        assert (
            refused.err.splitlines()[-1:],
            repo.uncommitted(checkout),
            repo.head(checkout).message,
        ) == (
            [
                "fgraph: error: S-0001 is started: its Tasks are written in its worktree,"
                f" {worktree}"
            ],
            [],
            "fgraph: start S-0001 in the record",
        )


def test_the_amend_on_main_of_a_task_of_a_work_item_in_backlog_is_written(
    checkout: Path, repo: FakeGit
) -> None:
    outcome = fgraph(AMEND_THIRD, checkout, repo, **UNCHECKED)
    assert (outcome.status, outcome.out, repo.head(checkout).message) == (
        0,
        "amended T-0003 of S-0002\n",
        "fgraph: amend T-0003 of S-0002 in the record",
    )


def test_the_amend_in_the_worktree_of_a_task_of_another_work_item_is_refused(
    worktree: Path,
    repo: FakeGit,
) -> None:
    outcome = fgraph(AMEND_THIRD, worktree, repo, **UNCHECKED)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: S-0002 is not written here: the branch {BRANCH} writes S-0001 alone"],
    )
