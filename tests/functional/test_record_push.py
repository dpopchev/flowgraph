"""The criterion of S-0334: fgraph record push carries the record commits by one pull request.

A main whose remote refuses every push of it, with delivery.main = "pull-request", the tracker
set and the agent approving, holds three commits of the record its remote lacks. Run on the
fakes of git and of the tracker; no socket is opened and no token of a tracker is read.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import MergeKind, PullRequestAsked, Repository
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

PULL_REQUEST = '[delivery]\nmain = "pull-request"\n'
PUSH = "[delivery]\n"
DEVELOPER = '[development]\napprover = "developer"\n'
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD_PUSH = ["record", "push"]
URL = "https://dev.azure.com/org/Proj/_git/project/pullrequest/1"
ASKED = PullRequestAsked(
    Repository("org", "Proj", "project"),
    "fgraph/record",
    "main",
    "fgraph: the commits of the record",
    None,
)


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git and the fake tracker, the configuration read."""
    return fgraph_on_fake(
        argv, cwd, repo, record=False, load_config=read_config, open_tracker=tracker.open
    )


def configured(tmp_path: Path, repo: FakeGit, table: str = PULL_REQUEST) -> Path:
    """The checkout of main, its configuration committed and on the origin, main tracking it.

    The tracker is mapped, its token a made-up one in a file outside the checkout.
    """
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{table}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    return checkout


def ahead(checkout: Path, repo: FakeGit, tracker: FakeTracker, count: int = 3) -> Path:
    """The checkout with that many commits of the record its remote lacks, every push of main
    refused by the remote."""
    for number in range(count):
        run(["add", "story", f"Story {number}", *CRITERION], checkout, repo, tracker)
    repo.refused_pushes.add("main")
    return checkout


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges a pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1"))


@pytest.fixture
def carried(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    checkout = ahead(configured(tmp_path, repo), repo, tracker)
    return run(RECORD_PUSH, checkout, repo, tracker)


def test_one_line_names_the_count_the_pull_request_and_the_merge_commit(
    carried: Outcome, repo: FakeGit
) -> None:
    merge = repo.remote().heads["main"][:7]
    line = f"carried 3 commits of the record to main by its record-pull-request {URL} at {merge}\n"
    assert carried == Outcome(0, line, "")


def test_main_then_holds_nothing_its_remote_lacks(carried: Outcome, repo: FakeGit) -> None:
    assert repo.ahead("main") == []


def test_no_push_of_main_is_made_and_main_goes_to_the_branch_of_the_record(
    carried: Outcome, repo: FakeGit
) -> None:
    assert repo.pushes == [("main", "fgraph/record")]


def test_one_pull_request_to_main_is_opened_linked_to_no_work_item(
    carried: Outcome, tracker: FakeTracker
) -> None:
    assert tracker.asked == [ASKED]


def test_it_is_approved_then_completed_with_a_merge_commit(
    carried: Outcome, tracker: FakeTracker
) -> None:
    assert (tracker.calls, tracker.kinds) == (["approve", "complete"], [MergeKind.MERGE_COMMIT])


class TestNothingToCarry:
    @pytest.fixture
    def nothing(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        return run(RECORD_PUSH, configured(tmp_path, repo), repo, tracker)

    def test_it_says_so_in_one_line_and_exits_with_zero(self, nothing: Outcome) -> None:
        line = "nothing to carry: main holds no commit its remote lacks\n"
        assert nothing == Outcome(0, line, "")

    def test_it_opens_no_tracker_and_pushes_nothing(
        self, nothing: Outcome, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        assert (tracker.opened, repo.pushes) == ([], [])


@pytest.mark.parametrize(
    ("table", "why"),
    [
        (
            PUSH,
            "fgraph record push carries the record by a pull request where main takes pull"
            ' requests alone: delivery.main is "push" -- run fgraph config set delivery.main'
            " pull-request",
        ),
    ],
    ids=["main-takes-a-push"],
)
def test_a_main_that_takes_a_push_is_refused_naming_the_key(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker, table: str, why: str
) -> None:
    checkout = ahead(configured(tmp_path, repo, table), repo, tracker)
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    assert (outcome.status, outcome.err.splitlines()[-1], repo.pushes) == (
        2,
        f"fgraph: error: {why}",
        [],
    )


def test_a_record_with_no_tracker_is_refused_naming_tracker_name(
    repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(PULL_REQUEST, encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    outcome = run(RECORD_PUSH, ahead(checkout, repo, tracker), repo, tracker)
    assert (outcome.status, outcome.err.splitlines()[-1], tracker.opened) == (
        2,
        "fgraph: error: no tracker is set: set tracker.name with fgraph config set",
        [],
    )


def test_a_run_off_main_is_refused_naming_main(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = ahead(configured(tmp_path, repo), repo, tracker)
    repo.switch(checkout, "other")
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    assert (outcome.status, outcome.err.splitlines()[-1], repo.pushes) == (
        2,
        f"fgraph: error: fgraph record push runs on main: {checkout} is on other",
        [],
    )


def test_under_the_developer_it_warns_that_it_is_not_implemented_and_pushes_nothing(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = ahead(configured(tmp_path, repo, f"{PULL_REQUEST}{DEVELOPER}"), repo, tracker)
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    warning = (
        "[WARN] not implemented yet: fgraph record push under development.approver = developer"
        " -- nothing is pushed\n"
    )
    assert (outcome, repo.pushes, tracker.opened) == (Outcome(0, "", warning), [], [])
