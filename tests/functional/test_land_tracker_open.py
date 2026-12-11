"""The criterion of S-0282, its first rule: a landing through a pull request opens it.

With `[development] merge = "pull-request"`, `approver = "developer"` and the tracker set, the
first `fgraph land` publishes the branch, opens one pull request from it to main linked to the
counterpart of the work item, prints its url, says it waits for the merge and leaves the work
item in progress. Run end to end on the fake of the port of git, tests/functional/fake_git.py,
and the fake of the port of the tracker, tests/tracker/pushed.py; no socket is opened.
"""

from pathlib import Path
from typing import NoReturn

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import (
    ExternalName,
    PullRequestAsked,
    Repository,
    TrackerAccess,
    TrackerError,
)
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import (
    BRANCH,
    LAND,
    OPENED,
    TITLE,
    WORKTREE,
    fgraph,
    pushed,
)
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional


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
    """The checkout ready to land through a pull request in the tracker."""
    return pushed(tmp_path, repo, tracker)


class TestTheFirstLandingThroughTheTracker:
    @pytest.fixture
    def before(self, checkout: Path, repo: FakeGit) -> str:
        return repo.heads["main"]

    @pytest.fixture
    def landed(self, checkout: Path, before: str, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        return fgraph(LAND, checkout, repo, tracker)

    def test_land_says_the_branch_pushed_the_pull_request_opened_and_the_wait(
        self, landed: Outcome
    ) -> None:
        assert landed == Outcome(0, OPENED, "")

    def test_the_tracker_is_asked_once_for_the_pull_request_of_the_branch(
        self, landed: Outcome, tracker: FakeTracker
    ) -> None:
        assert tracker.asked == [
            PullRequestAsked(
                Repository("org", "Proj", "project"),
                BRANCH,
                "main",
                f"S-0001 {TITLE}",
                ExternalName("AB#1"),
            )
        ]

    def test_the_origin_holds_the_branch_at_the_commit_of_the_worktree(
        self, landed: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        assert repo.remote().heads[BRANCH] == repo.head(tmp_path / WORKTREE).sha

    def test_main_is_where_it_was(self, landed: Outcome, repo: FakeGit, before: str) -> None:
        assert (landed.status, repo.heads["main"]) == (0, before)

    def test_the_story_stays_in_progress(
        self, landed: Outcome, checkout: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        shown = fgraph(["show", "S-0001"], checkout, repo, tracker).out.splitlines()[1]
        assert shown == "  bucket       in-progress"


def test_a_tracker_that_cannot_be_opened_leaves_the_branch_unpushed(
    checkout: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    def refused(access: TrackerAccess) -> NoReturn:
        raise TrackerError("the tracker cannot be reached")

    fgraph_on_fake(
        LAND, checkout, repo, record=False, load_config=read_config, open_tracker=refused
    )
    assert BRANCH not in repo.remote().heads
