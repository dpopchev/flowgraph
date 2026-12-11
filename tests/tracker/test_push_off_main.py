"""fgraph tracker push runs on main alone: off main it is refused before the tracker is opened.

Run in the worktree of S-0001 it exits 2 naming main, so it creates no counterpart it could not
keep the name of, and makes no commit (B-0162).
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import BRANCH, PUSH, run, started, worktree

pytestmark = pytest.mark.command


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository with F-0001 and S-0001 started, nothing pushed."""
    return started(tmp_path)


@pytest.fixture
def tracker() -> FakeTracker:
    """The tracker the push in the worktree is run with."""
    return FakeTracker()


@pytest.fixture
def heads(repo: FakeGit) -> tuple[str, str]:
    """The heads of main and of the branch of S-0001 before the push."""
    return repo.heads["main"], repo.heads[BRANCH]


@pytest.fixture
def refused(repo: FakeGit, tracker: FakeTracker, heads: tuple[str, str]) -> Outcome:
    """The outcome of the push run in the worktree of S-0001."""
    return run(PUSH, worktree(repo), repo, tracker)


def test_the_push_in_a_worktree_exits_2_naming_main(refused: Outcome, repo: FakeGit) -> None:
    here = f"{worktree(repo)} is on {BRANCH}"
    line = f"fgraph: error: fgraph tracker push runs on main, in {repo.checkout}: {here}"
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [line])


def test_the_push_in_a_worktree_opens_no_tracker(refused: Outcome, tracker: FakeTracker) -> None:
    assert tracker.opened == []


def test_the_push_in_a_worktree_creates_no_counterpart(
    refused: Outcome, tracker: FakeTracker
) -> None:
    assert tracker.created == []


def test_the_push_in_a_worktree_moves_no_head_of_main(
    refused: Outcome, repo: FakeGit, heads: tuple[str, str]
) -> None:
    assert repo.heads["main"] == heads[0]


def test_the_push_in_a_worktree_moves_no_head_of_the_branch(
    refused: Outcome, repo: FakeGit, heads: tuple[str, str]
) -> None:
    assert repo.heads[BRANCH] == heads[1]
