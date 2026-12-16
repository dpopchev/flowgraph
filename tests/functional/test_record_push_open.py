"""The criterion of S-0334, its fifth invariant: a record-pull-request not merged in time is open.

The pull request is read again every 10 s, bounded by 300 s of the injected clock and by 30
reads; past the bound it is named as open, exit 0, and the next run takes up that same pull
request, opens no second one, brings the later commits to it and carries all. Run on the fakes
of git and of the tracker; no socket is opened and no token of a tracker is read.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Abandoned, MergeKind, PolicyRefusedError
from tests.functional.command import NOW, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

PULL_REQUEST = '[delivery]\nmain = "pull-request"\n'
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD_PUSH = ["record", "push"]
URL = "https://dev.azure.com/org/Proj/_git/project/pullrequest/1"
OPEN = (
    f"the record-pull-request {URL} is open: 3 commits of the record wait for its merge"
    " -- run fgraph record push again once it is merged\n"
)


@dataclass
class Clock:
    """The injected clock: each wait asked is kept, and moves the clock on by `step` seconds."""

    step: float = 0
    at: datetime = NOW
    waits: list[float] = field(default_factory=list[float])
    then: Callable[[], object] = lambda: None
    """What happens in the world during each wait."""

    def now(self) -> datetime:
        """The time now."""
        return self.at

    def wait(self, seconds: float) -> None:
        """Keep the wait, and move the clock on by the step."""
        self.waits.append(seconds)
        self.at += timedelta(seconds=self.step)
        self.then()


def run(cwd: Path, repo: FakeGit, tracker: FakeTracker, clock: Clock | None = None) -> Outcome:
    """Run fgraph record push in cwd on the fake git and tracker, at the clock given."""
    held = clock or Clock()
    return fgraph_on_fake(
        RECORD_PUSH,
        cwd,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        now=held.now,
        wait=held.wait,
    )


def add_stories(checkout: Path, repo: FakeGit, tracker: FakeTracker, *titles: str) -> None:
    """Add a Story of each title, each a commit of the record on main."""
    for title in titles:
        fgraph_on_fake(
            ["add", "story", title, *CRITERION],
            checkout,
            repo,
            record=False,
            load_config=read_config,
            open_tracker=tracker.open,
        )


def ahead(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout of main, three commits of the record its remote lacks, every push of main
    refused by the remote."""
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{PULL_REQUEST}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    add_stories(checkout, repo, tracker, "Story 0", "Story 1", "Story 2")
    repo.refused_pushes.add("main")
    return checkout


def merging(repo: FakeGit, tracker: FakeTracker) -> None:
    """Make the tracker merge a pull request on the origin when it is completed."""
    tracker.merges = lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker, which completes a pull request and never merges it."""
    return FakeTracker()


def test_past_the_bound_the_pull_request_is_named_as_open_and_exits_with_zero(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    assert run(ahead(tmp_path, repo, tracker), repo, tracker) == Outcome(0, OPEN, "")


def test_with_the_clock_still_it_reads_the_pull_request_30_times_10_s_apart(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock()
    run(ahead(tmp_path, repo, tracker), repo, tracker, clock)
    assert clock.waits == [10] * 29


def test_it_waits_no_longer_than_300_s_of_the_injected_clock(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock(step=20)
    run(ahead(tmp_path, repo, tracker), repo, tracker, clock)
    assert clock.waits == [10] * 15


class TestTheNextRun:
    @pytest.fixture
    def again(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
        checkout = ahead(tmp_path, repo, tracker)
        run(checkout, repo, tracker)
        add_stories(checkout, repo, tracker, "Story 3")
        merging(repo, tracker)
        return run(checkout, repo, tracker)

    def test_it_carries_every_commit_by_that_same_pull_request(
        self, again: Outcome, repo: FakeGit
    ) -> None:
        merge = repo.remote().heads["main"][:7]
        by = f"by its record-pull-request {URL} at {merge}"
        line = f"carried 4 commits of the record to main {by}\n"
        assert again == Outcome(0, line, "")

    def test_it_opens_no_second_pull_request(self, again: Outcome, tracker: FakeTracker) -> None:
        assert len(tracker.asked) == 1

    def test_it_brings_the_later_commits_to_the_branch_of_the_record(
        self, again: Outcome, repo: FakeGit
    ) -> None:
        assert repo.pushes == [("main", "fgraph/record")] * 2

    def test_main_then_holds_nothing_its_remote_lacks(self, again: Outcome, repo: FakeGit) -> None:
        assert repo.ahead("main") == []


def test_a_completion_a_policy_refuses_is_asked_again_at_the_next_read(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = ahead(tmp_path, repo, tracker)
    merging(repo, tracker)
    tracker.refuses["complete"] = PolicyRefusedError("a build is required")
    clock = Clock(then=tracker.refuses.clear)
    outcome = run(checkout, repo, tracker, clock)
    merge = repo.remote().heads["main"][:7]
    line = f"carried 3 commits of the record to main by its record-pull-request {URL} at {merge}\n"
    assert (outcome, tracker.kinds) == (Outcome(0, line, ""), [MergeKind.MERGE_COMMIT])


def test_an_abandoned_pull_request_is_refused_by_name_and_nothing_is_pushed(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = ahead(tmp_path, repo, tracker)
    run(checkout, repo, tracker)
    tracker.pulls[0] = Abandoned(URL)
    outcome = run(checkout, repo, tracker)
    why = (
        f"the record-pull-request {URL} is abandoned -- reactivate it and run fgraph record"
        " push again"
    )
    assert (outcome.status, outcome.err.splitlines()[-1], len(repo.pushes)) == (
        2,
        f"fgraph: error: {why}",
        1,
    )


def test_a_refused_push_of_the_branch_says_nothing_is_pushed_and_no_pull_request_opened(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = ahead(tmp_path, repo, tracker)
    repo.refused_pushes.add("fgraph/record")
    outcome = run(checkout, repo, tracker)
    why = (
        "git push --quiet origin refs/heads/main:refs/heads/fgraph/record failed: the remote"
        " refused it -- fgraph/record is not pushed and no record-pull-request is opened"
    )
    assert (outcome.status, outcome.err.splitlines()[-1], tracker.asked) == (
        2,
        f"fgraph: error: {why}",
        [],
    )
