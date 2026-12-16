"""The criterion of S-0337: fgraph record push under development.approver = developer.

The pull request on the host is merged by the developer, which is the approval: the command
opens the record-pull-request, names it, and approves, completes or waits for nothing. Run on
the fakes of git and of the tracker; no socket is opened and no token of a tracker is read.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

CONFIG = '[delivery]\nmain = "pull-request"\n[development]\napprover = "developer"\n'
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD_PUSH = ["record", "push"]
URL = "https://dev.azure.com/org/Proj/_git/project/pullrequest/1"
URL_2 = "https://dev.azure.com/org/Proj/_git/project/pullrequest/2"
BRANCH = "fgraph/record"


def asked(url: str) -> str:
    """The line that asks the developer to merge the pull request with a merge commit."""
    return (
        f"merge the record-pull-request {url} with a merge commit: a squash or a rebase leaves"
        " main holding its commits, which the next record-pull-request carries again\n"
    )


def open_line(url: str, count: int) -> str:
    """The line that names the record-pull-request open with that many commits."""
    waits = "waits" if count == 1 else "wait"
    return (
        f"the record-pull-request {url} is open: {count} commit{'' if count == 1 else 's'} of"
        f" the record {waits} for its merge -- run fgraph record push again once it is merged\n"
    )


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git and the fake tracker, the configuration read."""
    return fgraph_on_fake(
        argv, cwd, repo, record=False, load_config=read_config, open_tracker=tracker.open
    )


def add_stories(checkout: Path, repo: FakeGit, tracker: FakeTracker, *titles: str) -> None:
    """Add a Story of each title, each a commit of the record on main."""
    for title in titles:
        run(["add", "story", title, *CRITERION], checkout, repo, tracker)


def merged(repo: FakeGit, tracker: FakeTracker, number: int) -> None:
    """The developer merges the pull request with a merge commit, on the host."""
    sha = repo.merge_on_origin(BRANCH, "Merge pr")
    tracker.pulls[number - 1] = Completed(tracker.pulls[number - 1].url, sha)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker, which never merges a pull request by itself."""
    return FakeTracker()


@pytest.fixture
def checkout(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout of main with two commits of the record its remote lacks, every push of main
    refused by the remote."""
    top = repo.checkout
    config = top / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{CONFIG}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(top, "chore: set the configuration")
    repo.track("main")
    add_stories(top, repo, tracker, "Story 0", "Story 1")
    repo.refused_pushes.add("main")
    return top


class TestFirstRun:
    @pytest.fixture
    def first(self, checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        return run(RECORD_PUSH, checkout, repo, tracker)

    def test_it_asks_for_a_merge_commit_names_the_pull_request_and_exits_with_zero(
        self, first: Outcome
    ) -> None:
        assert first == Outcome(0, asked(URL) + open_line(URL, 2), "")

    def test_it_opens_one_pull_request_from_the_branch_of_the_record(
        self, first: Outcome, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        assert ([each.source for each in tracker.asked], repo.pushes) == (
            [BRANCH],
            [("main", BRANCH)],
        )

    def test_it_approves_completes_and_waits_for_nothing(
        self, first: Outcome, tracker: FakeTracker
    ) -> None:
        assert tracker.calls == []


class TestRunWhileOpen:
    @pytest.fixture
    def again(self, checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        run(RECORD_PUSH, checkout, repo, tracker)
        add_stories(checkout, repo, tracker, "Story 2")
        return run(RECORD_PUSH, checkout, repo, tracker)

    def test_it_names_the_same_pull_request_again_with_the_later_commit(
        self, again: Outcome
    ) -> None:
        assert again == Outcome(0, asked(URL) + open_line(URL, 3), "")

    def test_it_opens_no_second_pull_request(self, again: Outcome, tracker: FakeTracker) -> None:
        assert len(tracker.asked) == 1

    def test_it_brings_the_later_commit_to_the_branch_and_approves_nothing(
        self, again: Outcome, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        assert (repo.pushes, tracker.calls) == ([("main", BRANCH)] * 2, [])


class TestRunAfterTheMerge:
    @pytest.fixture
    def after(self, checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        run(RECORD_PUSH, checkout, repo, tracker)
        merged(repo, tracker, 1)
        return run(RECORD_PUSH, checkout, repo, tracker)

    def test_it_says_nothing_is_left_to_carry_and_exits_with_zero(self, after: Outcome) -> None:
        line = "nothing to carry: main holds no commit its remote lacks\n"
        assert after == Outcome(0, line, "")

    def test_main_then_holds_nothing_its_remote_lacks(self, after: Outcome, repo: FakeGit) -> None:
        assert repo.ahead("main") == []

    def test_it_opens_no_new_pull_request(self, after: Outcome, tracker: FakeTracker) -> None:
        assert len(tracker.asked) == 1


class TestHostDeletedTheBranchAtTheMerge:
    @pytest.fixture
    def later(self, checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        run(RECORD_PUSH, checkout, repo, tracker)
        merged(repo, tracker, 1)
        del repo.remote().heads[BRANCH]
        add_stories(checkout, repo, tracker, "Story 2")
        return run(RECORD_PUSH, checkout, repo, tracker)

    def test_the_next_run_names_a_new_pull_request_with_the_commit_made_since(
        self, later: Outcome
    ) -> None:
        assert later == Outcome(0, asked(URL_2) + open_line(URL_2, 1), "")

    def test_it_opened_a_second_pull_request_and_approved_nothing(
        self, later: Outcome, tracker: FakeTracker
    ) -> None:
        assert (len(tracker.asked), tracker.calls) == (2, [])

    def test_once_the_developer_merges_it_main_holds_nothing_its_remote_lacks(
        self, later: Outcome, repo: FakeGit, tracker: FakeTracker, checkout: Path
    ) -> None:
        merged(repo, tracker, 2)
        run(RECORD_PUSH, checkout, repo, tracker)
        assert repo.ahead("main") == []
