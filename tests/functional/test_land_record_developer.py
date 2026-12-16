"""A landing on a main that takes pull requests alone, under the developer as approver.

S-0337 builds the record-pull-request the developer approves; until then the landing, once the
pull request of its work item is merged, completes the work item, pushes nothing to main, opens
no record-pull-request and says so in one [WARN] line, exit 0. Run on the fakes of git and of the
tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import (
    PULLS,
    TAKES_PULL_REQUESTS,
    merging,
    taking_pull_requests,
)
from tests.tracker.landing import BRANCH, LAND, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

NOT_YET = (
    "[WARN] not implemented yet: the record-pull-request of a landing under delivery.main ="
    ' "pull-request" and development.approver = developer -- main is not pushed, run fgraph'
    " record push once the developer approves\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges each pull request on the origin when it is completed."""
    return merging(repo)


@pytest.fixture
def landed(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """The rerun of the landing once the developer merged the pull request of S-0001."""
    checkout = pushed(tmp_path, repo, tracker)
    taking_pull_requests(checkout, repo, TAKES_PULL_REQUESTS)
    fgraph(LAND, checkout, repo, tracker)
    tracker.pulls[0] = Completed(f"{PULLS}/1", repo.merge_on_origin(BRANCH, "Merge pr 1"))
    return fgraph(LAND, checkout, repo, tracker)


def test_it_warns_in_one_line_and_exits_with_zero(landed: Outcome) -> None:
    assert (landed.status, landed.err) == (0, NOT_YET)


def test_the_work_item_is_completed(landed: Outcome, repo: FakeGit, tracker: FakeTracker) -> None:
    shown = fgraph(["show", "S-0001"], repo.checkout, repo, tracker).out
    assert "bucket       completed" in shown


def test_nothing_is_pushed_to_main_and_no_record_pull_request_is_opened(
    landed: Outcome, repo: FakeGit, tracker: FakeTracker
) -> None:
    assert ([push for push in repo.pushes if push[0] == "main"], len(tracker.asked)) == ([], 1)
