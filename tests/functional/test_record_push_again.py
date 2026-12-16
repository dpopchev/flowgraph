"""A second record-pull-request, opened once the first one is merged.

The everyday case of a main that takes pull requests alone: fgraph record push carries three
commits of the record, the first record-pull-request is merged, two more commits of the record
are written, and the next run opens a second pull request from the same branch fgraph/record,
carries the two and leaves main holding nothing its remote lacks. Run on the fakes of git and of
the tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_record_push import RECORD_PUSH, ahead, configured, run
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

PULLS = "https://dev.azure.com/org/Proj/_git/project/pullrequest"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges each pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge"))


@pytest.fixture
def again(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    checkout = ahead(configured(tmp_path, repo), repo, tracker)
    run(RECORD_PUSH, checkout, repo, tracker)
    ahead(checkout, repo, tracker, count=2)
    return run(RECORD_PUSH, checkout, repo, tracker)


def test_it_carries_the_later_commits_by_a_second_pull_request(
    again: Outcome, repo: FakeGit
) -> None:
    merge = repo.remote().heads["main"][:7]
    by = f"by its record-pull-request {PULLS}/2 at {merge}"
    line = f"carried 2 commits of the record to main {by}\n"
    assert again == Outcome(0, line, "")


def test_both_are_opened_from_the_branch_of_the_record(
    again: Outcome, tracker: FakeTracker
) -> None:
    assert [asked.source for asked in tracker.asked] == ["fgraph/record"] * 2


def test_main_then_holds_nothing_its_remote_lacks(again: Outcome, repo: FakeGit) -> None:
    assert repo.ahead("main") == []
