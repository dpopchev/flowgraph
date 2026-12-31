"""The criterion of S-0335, its fourth invariant, and a carry that fails after the completion.

A record-pull-request not merged within the wait bound leaves the landing completed, names that
pull request and fgraph record push, exit 0. A carry git refuses keeps every line of the landing,
says on the error output that the work item is landed and its record not carried, names fgraph
record push and ends with the status 2; a rerun of the landing lands nothing twice. Run on the
fakes of git and of the tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import PullRequestAsked
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import PULLS, RECORD, merging, takes_pull_requests
from tests.tracker.landing import BRANCH, LAND, UNCHECKED_WARNING, fgraph
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

OPEN = (
    f"the record-pull-request {PULLS}/2 is open: 1 commit of the record waits for its merge"
    " -- run fgraph record push again once it is merged"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def unmerged_record(repo: FakeGit) -> FakeTracker:
    """A tracker that merges the pull request of the work item and leaves the record-pull-request
    completed and still read active, as a build the policy requires keeps it."""
    tracker = FakeTracker()

    def merges(asked: PullRequestAsked) -> str:
        if asked.source == RECORD:
            tracker.lags = 1000
            return "0" * 40
        return repo.merge_on_origin(asked.source, "Merge")

    tracker.merges = merges
    return tracker


class TestLeftOpen:
    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        return unmerged_record(repo)

    @pytest.fixture
    def landed(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        return fgraph(LAND, takes_pull_requests(tmp_path, repo, tracker), repo, tracker)

    def test_it_names_the_pull_request_and_the_command_and_exits_with_zero(
        self, landed: Outcome
    ) -> None:
        said = (landed.status, landed.out.splitlines()[-1], landed.err)
        assert said == (0, OPEN, UNCHECKED_WARNING)

    def test_the_work_item_stays_completed(
        self, landed: Outcome, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        shown = fgraph(["show", "S-0001"], repo.checkout, repo, tracker).out
        assert "bucket       completed" in shown


class TestRefused:
    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        return merging(repo)

    @pytest.fixture
    def landed(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        checkout = takes_pull_requests(tmp_path, repo, tracker)
        repo.refused_pushes.add(RECORD)
        return fgraph(LAND, checkout, repo, tracker)

    def test_the_lines_of_the_landing_are_kept_and_the_status_is_two(self, landed: Outcome) -> None:
        lines = landed.out.splitlines()
        assert (landed.status, lines[4].startswith("landed S-0001 at "), lines[5:]) == (
            2,
            True,
            ["run: an action -> another", f"deleted {BRANCH} from origin"],
        )

    def test_the_error_says_it_is_landed_and_names_fgraph_record_push(
        self, landed: Outcome
    ) -> None:
        at = landed.out.splitlines()[4].removeprefix("landed S-0001 at ")
        assert landed.err == (
            f"{UNCHECKED_WARNING}fgraph: error: git push --quiet origin"
            f" refs/heads/main:refs/heads/{RECORD} failed:"
            f" the remote refused it -- {RECORD} is not pushed and no record-pull-request is"
            f" opened -- S-0001 is landed at {at}, its record is not carried -- run fgraph"
            " record push\n"
        )

    def test_a_rerun_lands_nothing_twice(
        self, landed: Outcome, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        heads = dict(repo.heads)
        again = fgraph(LAND, repo.checkout, repo, tracker)
        assert (again.status, again.err.splitlines()[-1], repo.heads, len(tracker.asked)) == (
            2,
            "fgraph: error: S-0001 is completed already",
            heads,
            1,
        )
