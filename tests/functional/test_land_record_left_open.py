"""A landing on a main that takes pull requests alone, under the developer as approver (S-0337).

The landing, once the developer merged the pull request of its work item, completes the work
item, pushes nothing to main, opens one record-pull-request, ends with the two lines that ask
for its merge and name it as open, exit 0, and approves, completes and waits for nothing. Run on
the fakes of git and of the tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import (
    PULLS,
    RECORD,
    TAKES_PULL_REQUESTS,
    merging,
    taking_pull_requests,
)
from tests.tracker.landing import BRANCH, LAND, UNCHECKED_WARNING, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

URL = f"{PULLS}/2"
ENDS = (
    f"merge the record-pull-request {URL} with a merge commit: a squash or a rebase leaves main"
    " holding its commits, which the next record-pull-request carries again\n"
    f"the record-pull-request {URL} is open: 1 commit of the record waits for its merge"
    " -- run fgraph record push again once it is merged\n"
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


def test_it_ends_with_the_two_lines_and_exits_with_zero(landed: Outcome) -> None:
    lines = landed.out.splitlines(keepends=True)
    assert (landed.status, "".join(lines[-2:]), landed.err) == (0, ENDS, UNCHECKED_WARNING)


def test_the_work_item_is_completed(landed: Outcome, repo: FakeGit, tracker: FakeTracker) -> None:
    shown = fgraph(["show", "S-0001"], repo.checkout, repo, tracker).out
    assert "bucket       completed" in shown


def test_nothing_is_pushed_to_main_and_one_record_pull_request_is_opened(
    landed: Outcome, repo: FakeGit, tracker: FakeTracker
) -> None:
    assert (
        [push for push in repo.pushes if push[1] == "main"],
        [asked.source for asked in tracker.asked],
    ) == ([], [BRANCH, RECORD])


def test_nothing_is_approved_or_completed(landed: Outcome, tracker: FakeTracker) -> None:
    assert [call for call in tracker.calls if call in ("approve", "complete")] == []
