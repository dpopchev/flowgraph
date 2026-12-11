"""The criterion of S-0282, its second rule: a landing run again while its pull request is open.

The pull request of the branch is read before anything is merged: one that is open is said, and
none is opened, nothing is merged or pushed, and the work item stays in progress. Run end to end
on the fakes of git and of the tracker, as tests/functional/test_land_tracker_open.py does.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.development.commit import OpenGit, WorkTree
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit, refuses
from tests.functional.test_land_tracker_open import LAND, URL, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

WAITS = f"its pull request {URL} is open: S-0001 waits for its merge\n"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker the record is pushed to."""
    return FakeTracker()


@pytest.fixture
def opened(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout once a first landing opened the pull request of the Story."""
    checkout = pushed(tmp_path, repo, tracker)
    fgraph(LAND, checkout, repo, tracker)
    return checkout


def refusing(repo: FakeGit, step: str) -> OpenGit:
    """The open_git of the repository, the step of a landing named refusing whatever it is asked."""

    def open_git(directory: Path) -> WorkTree | None:
        work_tree = repo.open_git(directory)
        if work_tree is None:
            return None
        steps = replace(work_tree.landing, **{step: refuses(f"git {step} was run")})
        return replace(work_tree, landing=steps)

    return open_git


def landed_but(checkout: Path, repo: FakeGit, tracker: FakeTracker, step: str) -> Outcome:
    """The landing run again, the step of the landing named refusing whatever it is asked."""
    return fgraph_on_fake(
        LAND,
        checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        open_git=refusing(repo, step),
    )


class TestALandingRunAgainWhileThePullRequestIsOpen:
    @pytest.fixture
    def again(self, opened: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        return fgraph(LAND, opened, repo, tracker)

    def test_land_says_the_pull_request_is_open_and_waits(self, again: Outcome) -> None:
        assert again == Outcome(0, WAITS, "")

    def test_the_tracker_holds_one_pull_request(self, again: Outcome, tracker: FakeTracker) -> None:
        assert len(tracker.asked) == 1

    def test_the_story_stays_in_progress(
        self, again: Outcome, opened: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        shown = fgraph(["show", "S-0001"], opened, repo, tracker).out.splitlines()[1]
        assert shown == "  bucket       in-progress"


def test_a_landing_run_again_holds_no_merge(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    assert landed_but(opened, repo, tracker, "merge") == Outcome(0, WAITS, "")


def test_a_landing_run_again_pushes_nothing(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    assert landed_but(opened, repo, tracker, "publish") == Outcome(0, WAITS, "")
