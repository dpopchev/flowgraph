"""The criterion of S-0282, its fourth rule: a landing whose pull request was abandoned.

The tracker answers the pull request abandoned: the landing exits 2 naming it, with nothing
merged, pushed or written, and the work item stays in progress. Run end to end on the fakes of
git and of the tracker, as tests/functional/test_land_tracker_open.py does.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Abandoned
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_land_tracker_open import BRANCH, LAND, URL, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

REFUSED = (
    f"fgraph: error: S-0001 cannot land: its pull request {URL} is abandoned"
    " -- reactivate it and run fgraph land S-0001 again"
)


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
    """The checkout once its pull request is opened, then abandoned in the tracker."""
    path = pushed(tmp_path, repo, tracker)
    fgraph(LAND, path, repo, tracker)
    tracker.pulls[0] = Abandoned(URL)
    return path


class TestALandingWhosePullRequestIsAbandoned:
    @pytest.fixture
    def before(self, checkout: Path, repo: FakeGit) -> tuple[str, str, str]:
        origin = repo.remote()
        return repo.heads["main"], origin.heads["main"], origin.heads[BRANCH]

    @pytest.fixture
    def refused(
        self, checkout: Path, before: tuple[str, str, str], repo: FakeGit, tracker: FakeTracker
    ) -> Outcome:
        return fgraph(LAND, checkout, repo, tracker)

    def test_land_exits_with_two_naming_the_pull_request(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1]) == (2, REFUSED)

    def test_nothing_is_merged_pushed_or_written(
        self, refused: Outcome, repo: FakeGit, before: tuple[str, str, str]
    ) -> None:
        origin = repo.remote()
        after = (repo.heads["main"], origin.heads["main"], origin.heads[BRANCH])
        assert (after, repo.held, repo.uncommitted(repo.checkout)) == (before, None, [])

    def test_the_tracker_is_asked_for_no_second_pull_request(
        self, refused: Outcome, tracker: FakeTracker
    ) -> None:
        assert len(tracker.asked) == 1

    def test_the_story_stays_in_progress(
        self, refused: Outcome, checkout: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        shown = fgraph(["show", "S-0001"], checkout, repo, tracker).out.splitlines()[1]
        assert shown == "  bucket       in-progress"
