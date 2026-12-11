"""The criterion of S-0283, its first rule: one landing opens, approves and completes.

With `approver = "agent"` and the tracker set, `fgraph land` opens the pull request, asks the
tracker to approve it and then to complete it, reads it again as merged and completes the work
item at the merge commit. Run on the fakes of git and of the tracker, as
tests/functional/test_land_tracker_open.py does.
"""

from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_land_tracker_open import (
    BRANCH,
    LAND,
    PULL,
    URL,
    WORKTREE,
    fgraph,
    pushed,
)
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

AGENT = PULL.replace("developer", "agent")


@dataclass(frozen=True)
class Landed:
    """The landing in one run, and the short sha of the merge commit."""

    outcome: Outcome
    at: str


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges a pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1"))


def _under_agent(checkout: Path, repo: FakeGit) -> None:
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8").replace(PULL, AGENT), encoding="utf-8")
    repo.commit_all(checkout, "chore: the agent approves", ".fgraph/config.toml")
    repo.track("main")


@pytest.fixture
def landed(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Landed:
    checkout = pushed(tmp_path, repo, tracker)
    _under_agent(checkout, repo)
    outcome = fgraph(LAND, checkout, repo, tracker)
    return Landed(outcome, repo.remote().heads["main"][:7])


def test_land_says_the_open_the_approval_the_completion_and_the_landing(landed: Landed) -> None:
    assert landed.outcome == Outcome(
        0,
        f"pushed {BRANCH} to origin\nopened its pull request: {URL}\n"
        "approved its pull request\ncompleted its pull request\n"
        f"landed S-0001 at {landed.at}\nrun: an action -> another\n",
        "",
    )


def test_the_tracker_is_asked_to_approve_then_to_complete(
    landed: Landed, tracker: FakeTracker
) -> None:
    assert tracker.calls == ["approve", "complete"]


def test_the_branch_and_its_worktree_are_removed(
    landed: Landed, repo: FakeGit, tmp_path: Path
) -> None:
    assert (BRANCH in repo.heads, (tmp_path / WORKTREE).exists()) == (False, False)


def test_the_counterpart_is_stepped_once_to_the_completed_state(
    landed: Landed, tracker: FakeTracker
) -> None:
    done = [step.name for step in tracker.stepped if step.state == "Done"]
    assert done == ["AB#1"]


def test_under_the_developer_nothing_is_approved_or_completed(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = pushed(tmp_path, repo, tracker)
    fgraph(LAND, checkout, repo, tracker)
    assert tracker.calls == []
