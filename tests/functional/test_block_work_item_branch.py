"""The criterion of S-0138 with the development on: a work item is blocked in its worktree.

The block is one commit of the branch of the work item; main lists it blocked, refuses the block
written there, counts it against development.parallel and refuses its landing. Run end to end
through `run` on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1).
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
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]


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
        *("--output", "work.txt", "--check", "make test"),
    ]


BLOCK = ["block", "S-0001", "--reason", "no key", "--waiting-on", "developer"]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
STORY_FILE = ".fgraph/items/S-0001.toml"


def turn_development_on(repo: FakeGit) -> None:
    """Commit the development on, one work item at once, as the config.toml of the record."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(
        "[development]\nenabled = true\nparallel = 1\n", encoding="utf-8"
    )
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 started on its worktree branch, S-0002 in Backlog."""
    turn_development_on(repo)
    for argv in (ADD_STORY, task("S-0001"), ADD_OTHER, task("S-0002"), ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo, **UNCHECKED)
    return repo.checkout


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


@pytest.fixture
def blocked(worktree: Path, repo: FakeGit) -> Outcome:
    """The block of S-0001 run in its worktree."""
    return fgraph(BLOCK, worktree, repo, **UNCHECKED)


def test_the_block_in_the_worktree_is_one_commit_of_its_branch_holding_its_file_alone(
    blocked: Outcome, worktree: Path, repo: FakeGit
) -> None:
    head = repo.head(worktree)
    assert (blocked.status, head.message, repo.changed_files(head.sha)) == (
        0,
        "fgraph: block S-0001 in the record",
        [STORY_FILE],
    )


def test_status_on_main_lists_it_blocked(blocked: Outcome, checkout: Path, repo: FakeGit) -> None:
    assert f"! S-0001  0/1 T  {TITLE}\n  waiting on developer: no key\n" in (
        fgraph(["status"], checkout, repo, **UNCHECKED).out
    )


def test_the_block_on_main_is_refused_naming_the_worktree_and_writes_nothing(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    outcome = fgraph(BLOCK, checkout, repo, **UNCHECKED)
    assert (
        outcome.status,
        outcome.err.splitlines()[-1:],
        repo.uncommitted(checkout),
    ) == (
        2,
        [f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"],
        [],
    )


def test_a_start_beside_it_is_refused_under_development_parallel(
    blocked: Outcome, checkout: Path, repo: FakeGit
) -> None:
    outcome = fgraph(["start", "S-0002"], checkout, repo, **UNCHECKED)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: S-0002 cannot start: development.parallel = 1, started already: S-0001"],
    )


def test_its_landing_is_refused_naming_the_block_and_merges_nothing(
    blocked: Outcome, checkout: Path, repo: FakeGit
) -> None:
    outcome = fgraph(LAND, checkout, repo, **UNCHECKED)
    assert (
        outcome.status,
        outcome.err.splitlines()[-1:],
        repo.uncommitted(checkout),
        BRANCH in repo.heads,
    ) == (2, ["fgraph: error: S-0001 is blocked: unblock it first"], [], True)


def test_once_unblocked_in_its_worktree_with_its_task_completed_it_lands(
    blocked: Outcome, checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(LAND, checkout, repo, **UNCHECKED)
    fgraph(["unblock", "S-0001"], worktree, repo, **UNCHECKED)
    fgraph(["start", "T-0001"], worktree, repo, **UNCHECKED)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo, **UNCHECKED)
    assert fgraph(LAND, checkout, repo, **UNCHECKED).status == 0
