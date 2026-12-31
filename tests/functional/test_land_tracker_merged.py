"""The criterion of S-0282, its third rule: a landing run again once its pull request is merged.

The tracker answers the pull request completed at its merge commit: main is caught up from the
remote it tracks, the work item is completed at the short sha of that commit, its worktree and
its branch are removed, and its counterpart is stepped to the completed state. Run end to end
on the fakes of git and of the tracker, as tests/functional/test_land_tracker_open.py does.
"""

from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import (
    BRANCH,
    LAND,
    UNCHECKED_WARNING,
    URL,
    WORKTREE,
    fgraph,
    pushed,
)
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional


@dataclass(frozen=True)
class Landed:
    """The landing once the pull request is merged, and the short sha of its merge commit."""

    outcome: Outcome
    at: str


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker the record is pushed to."""
    return FakeTracker()


@pytest.fixture
def checkout(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout once its pull request is opened, then merged on the origin."""
    path = pushed(tmp_path, repo, tracker)
    fgraph(LAND, path, repo, tracker)
    merge = repo.merge_on_origin(BRANCH, "Merge pull request 1")
    tracker.pulls[0] = Completed(URL, merge)
    return path


@pytest.fixture
def landed(checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Landed:
    at = repo.remote().heads["main"][:7]
    return Landed(fgraph(LAND, checkout, repo, tracker), at)


def test_land_says_the_story_is_landed_at_the_merge_commit(landed: Landed) -> None:
    said = f"landed S-0001 at {landed.at}\nrun: an action -> another\n"
    said += f"deleted {BRANCH} from origin\n"
    assert landed.outcome == Outcome(0, said, UNCHECKED_WARNING)


def test_main_is_caught_up_with_the_origin_before_the_write_that_completes(
    landed: Landed, repo: FakeGit
) -> None:
    assert repo.at("main^").sha[:7] == landed.at


def test_the_story_is_completed_at_the_merge_commit(
    landed: Landed, checkout: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    status = fgraph(["status"], checkout, repo, tracker).out.splitlines()
    assert f"  S-0001  {landed.at}  Raise the Stories fgraph lists from 0 to 1" in status


def test_the_branch_and_its_worktree_are_removed(
    landed: Landed, repo: FakeGit, tmp_path: Path
) -> None:
    assert (BRANCH in repo.heads, (tmp_path / WORKTREE).exists()) == (False, False)


def test_the_counterpart_is_stepped_once_to_the_completed_state(
    landed: Landed, tracker: FakeTracker
) -> None:
    done = [step.name for step in tracker.stepped if step.state == "Done"]
    assert done == ["AB#1"]


def test_land_merges_the_origin_into_a_main_holding_a_record_commit_the_origin_lacks(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = pushed(tmp_path, repo, tracker)
    fgraph(LAND, checkout, repo, tracker)
    (checkout / "record.txt").write_text("a record commit\n", encoding="utf-8")
    local = repo.commit_all(checkout, "chore: a record commit", "record.txt")
    merge = repo.merge_on_origin(BRANCH, "Merge pull request 1")
    tracker.pulls[0] = Completed(URL, merge)
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (outcome.status, repo.holds("main", local), repo.holds("main", merge)) == (0, True, True)
