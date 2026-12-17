"""The catch-up of a record push: a commit that changes no file is carried and never counted.

A main that takes pull requests alone holds two commits of the record its remote lacks and the
remote gains a commit of its own. The first run catches main up, which makes a merge commit, and
leaves its record-pull-request open; the run after it carries the two commits of the record and
that merge, and says two. Run on the fakes of git and of the tracker; no socket is opened and no
token of a tracker is read.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_record_push import RECORD_PUSH, ahead, configured, run
from tests.functional.test_record_push_open import URL, merging
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

DEVELOPER = '[delivery]\nmain = "pull-request"\n[development]\napprover = "developer"\n'


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker, which completes a pull request and never merges it."""
    return FakeTracker()


@pytest.fixture
def first(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    checkout = ahead(configured(tmp_path, repo), repo, tracker, count=2)
    repo.commit_on_origin("other.txt", "from the remote", "feat: a commit of the remote")
    return run(RECORD_PUSH, checkout, repo, tracker)


@pytest.fixture
def second(repo: FakeGit, tracker: FakeTracker, first: Outcome) -> Outcome:
    merging(repo, tracker)
    return run(RECORD_PUSH, repo.checkout, repo, tracker)


def test_the_first_run_leaves_the_pull_request_open_with_the_two_commits(first: Outcome) -> None:
    line = (
        f"the record-pull-request {URL} is open: 2 commits of the record wait for its merge"
        " -- run fgraph record push again once it is merged\n"
    )
    assert first == Outcome(0, line, "")


def test_the_run_after_it_carries_two_commits_and_not_the_merge_of_the_catch_up(
    second: Outcome, repo: FakeGit
) -> None:
    merge = repo.remote().heads["main"][:7]
    line = f"carried 2 commits of the record to main by its record-pull-request {URL} at {merge}\n"
    assert second == Outcome(0, line, "")


def test_main_holding_nothing_but_the_merge_of_the_catch_up_carries_none(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = configured(tmp_path, repo)
    theirs = repo.commits[repo.commit_on_origin("other.txt", "from the remote", "feat: a remote")]
    repo.commit(checkout, "Merge branch 'main' of origin", dict(theirs.tree), theirs)
    merging(repo, tracker)
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    merge = repo.remote().heads["main"][:7]
    line = f"carried 0 commits of the record to main by its record-pull-request {URL} at {merge}\n"
    assert outcome == Outcome(0, line, "")


class TestUnderTheDeveloper:
    @pytest.fixture
    def later(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        checkout = ahead(configured(tmp_path, repo, DEVELOPER), repo, tracker, count=2)
        repo.commit_on_origin("other.txt", "from the remote", "feat: a commit of the remote")
        run(RECORD_PUSH, checkout, repo, tracker)
        repo.commit_on_origin("more.txt", "from the remote", "feat: a second commit of the remote")
        return run(RECORD_PUSH, checkout, repo, tracker)

    def test_the_open_pull_request_names_the_two_commits_and_not_the_merge_of_the_catch_up(
        self, later: Outcome
    ) -> None:
        assert later.out.endswith(
            f"the record-pull-request {URL} is open: 2 commits of the record wait for its merge"
            " -- run fgraph record push again once it is merged\n"
        )
