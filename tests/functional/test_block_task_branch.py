"""The criterion of the block and the unblock of a Task of a started Story: made in its worktree.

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
    "an output",
    "--check",
    "make test",
]
START_TASK = ["start", "T-0001"]
BLOCK = ["block", "T-0001", "--reason", "no key", "--waiting-on", "developer"]
UNBLOCK = ["unblock", "T-0001"]
BLOCK_ADDED = ["block", "T-0002", "--reason", "no key", "--waiting-on", "developer"]
UNBLOCK_ADDED = ["unblock", "T-0002"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with one Task, started on its worktree branch."""
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo)
    return repo.checkout


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / WORKTREE


@pytest.mark.parametrize(
    ("setup", "command"),
    [
        pytest.param((START_TASK, BLOCK), UNBLOCK, id="unblock-of-one-blocked-there"),
        pytest.param((START_TASK, BLOCK), BLOCK, id="block-of-one-blocked-there"),
        pytest.param((START_TASK,), BLOCK, id="block-of-one-started-there"),
        pytest.param((START_TASK,), UNBLOCK, id="unblock-of-one-started-there"),
        pytest.param((), BLOCK, id="block-of-one-in-backlog"),
        pytest.param((), UNBLOCK, id="unblock-of-one-in-backlog"),
        pytest.param((ADD_TASK,), BLOCK_ADDED, id="block-of-one-added-there"),
        pytest.param((ADD_TASK,), UNBLOCK_ADDED, id="unblock-of-one-added-there"),
    ],
)
def test_a_block_or_an_unblock_of_a_task_on_main_is_refused_naming_the_worktree_and_writes_nothing(
    checkout: Path,
    worktree: Path,
    setup: Sequence[Sequence[str]],
    command: Sequence[str],
    repo: FakeGit,
) -> None:
    for argv in setup:
        fgraph(argv, worktree, repo)
    outcome = fgraph(command, checkout, repo)
    assert (
        outcome.status,
        outcome.err.splitlines()[-1:],
        repo.uncommitted(checkout),
        repo.head(checkout).message,
    ) == (
        2,
        [f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"],
        [],
        "fgraph: start S-0001 in the record",
    )


def test_a_block_of_a_task_started_in_its_worktree_is_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    outcome = fgraph(BLOCK, worktree, repo)
    assert (outcome.status, outcome.out) == (0, "blocked T-0001 of S-0001\n")


def test_a_block_in_its_worktree_is_committed_there(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    fgraph(BLOCK, worktree, repo)
    assert repo.head(worktree).message == "fgraph: block T-0001 of S-0001 in the record"


def test_an_unblock_of_a_task_blocked_in_its_worktree_is_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    fgraph(BLOCK, worktree, repo)
    outcome = fgraph(UNBLOCK, worktree, repo)
    assert (outcome.status, outcome.out) == (0, "unblocked T-0001 of S-0001\n")


def test_an_unblock_in_its_worktree_is_committed_there(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    fgraph(BLOCK, worktree, repo)
    fgraph(UNBLOCK, worktree, repo)
    assert repo.head(worktree).message == ("fgraph: unblock T-0001 of S-0001 in the record")


def test_a_block_with_the_dir_of_the_worktree_record_is_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    outcome = fgraph(["--dir", str(worktree / ".fgraph"), *BLOCK], checkout, repo)
    assert (outcome.status, outcome.out) == (0, "blocked T-0001 of S-0001\n")


def test_a_start_block_and_unblock_on_main_without_a_worktree_are_written(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    repo.remove_worktree(worktree)
    outcomes = tuple(fgraph(argv, checkout, repo).out for argv in (START_TASK, BLOCK, UNBLOCK))
    assert outcomes == (
        "started T-0001 of S-0001\n",
        "blocked T-0001 of S-0001\n",
        "unblocked T-0001 of S-0001\n",
    )


def test_a_blocked_task_in_its_worktree_shows_in_the_status_of_main(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(START_TASK, worktree, repo)
    fgraph(BLOCK, worktree, repo)
    out = fgraph(["status"], checkout, repo).out
    assert "    !  T-0001  a task title\n       waiting on developer: no key\n" in out


def test_an_unblock_of_a_story_blocked_in_its_worktree_on_main_says_it_is_not_blocked(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(["block", "S-0001", "--reason", "no key", "--waiting-on", "developer"], worktree, repo)
    outcome = fgraph(["unblock", "S-0001"], checkout, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: S-0001 is not blocked"],
    )
