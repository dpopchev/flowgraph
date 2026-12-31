"""The criterion of S-0335: a landing on a main that takes pull requests alone.

With delivery.main = "pull-request", delivery.push = true, the merge through a pull request, the
tracker set and the agent approving, the remote refusing every push of main, fgraph land lands a
started Story, completes it and carries its completion to the remote main by one
record-pull-request, exit 0, with no push of main. Run on the fakes of git and of the tracker; no
socket is opened and no token of a tracker is read.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import (
    PULLS,
    RECORD,
    carried,
    merging,
    takes_pull_requests,
)
from tests.functional.land_setup import under_agent
from tests.tracker.landing import BRANCH, CRITERION, LAND, UNCHECKED_WARNING, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

LANDED = (
    f"pushed {BRANCH} to origin\nopened its pull request: {PULLS}/1\n"
    "approved its pull request\ncompleted its pull request\n"
    f"landed S-0001 at {{at}}\nrun: an action -> another\ndeleted {BRANCH} from origin\n"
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
    return fgraph(LAND, takes_pull_requests(tmp_path, repo, tracker), repo, tracker)


def test_the_landing_completes_and_carries_its_completion_in_one_line(
    landed: Outcome, repo: FakeGit
) -> None:
    merge = repo.commits[repo.remote().heads["main"]]
    at = merge.parents[0][:7]
    said = LANDED.format(at=at) + carried(1, 2, merge.sha[:7])
    assert landed == Outcome(0, said, UNCHECKED_WARNING)


def test_no_push_of_main_is_made(landed: Outcome, repo: FakeGit) -> None:
    assert repo.pushes == [(BRANCH, BRANCH), ("main", RECORD)]


def test_the_remote_main_holds_the_completion(landed: Outcome, repo: FakeGit) -> None:
    assert repo.ahead("main") == []


def test_the_work_item_is_completed(landed: Outcome, repo: FakeGit, tracker: FakeTracker) -> None:
    shown = fgraph(["show", "S-0001"], repo.checkout, repo, tracker).out
    assert "bucket       completed" in shown


def test_a_record_commit_the_pull_request_lacks_is_carried_beside_the_completion(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = takes_pull_requests(tmp_path, repo, tracker)
    fgraph(["add", "story", "Another Story", *CRITERION], checkout, repo, tracker)
    outcome = fgraph(LAND, checkout, repo, tracker)
    last = outcome.out.splitlines()[-1]
    by = f"by its record-pull-request {PULLS}/2 at {repo.remote().heads['main'][:7]}"
    # The count is left out: a merge of the catch-up changes no file, so B-0218 does not count it.
    assert (outcome.status, last.startswith("carried "), last.endswith(by), repo.ahead("main")) == (
        0,
        True,
        True,
        [],
    )


def test_with_delivery_main_left_out_main_is_pushed_as_before(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8") + "[delivery]\npush = true\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: push main", ".fgraph/config.toml")
    repo.track("main")
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (outcome.status, repo.pushes[1:], tracker.asked[1:]) == (0, [("main", "main")] * 2, [])


def test_a_later_record_push_opens_a_second_record_pull_request(
    landed: Outcome, repo: FakeGit, tracker: FakeTracker
) -> None:
    fgraph(["add", "story", "Another Story", *CRITERION], repo.checkout, repo, tracker)
    outcome = fgraph(["record", "push"], repo.checkout, repo, tracker)
    line = carried(1, 3, repo.remote().heads["main"][:7])
    assert (outcome, [asked.source for asked in tracker.asked]) == (
        Outcome(0, line, ""),
        [BRANCH, RECORD, RECORD],
    )


def test_with_delivery_push_false_nothing_is_carried_or_pushed(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    unpushed = '[delivery]\npush = false\nmain = "pull-request"\n'
    checkout = takes_pull_requests(tmp_path, repo, tracker, unpushed)
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (outcome.status, repo.pushes, [asked.source for asked in tracker.asked]) == (
        0,
        [(BRANCH, BRANCH)],
        [BRANCH],
    )
