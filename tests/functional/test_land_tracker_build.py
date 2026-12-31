"""The criterion of B-0227: a landing under a required build waits for it and completes in one run.

Under approver agent a completion a policy refuses while a required build is queued or runs is
asked again every 10 s for about 5 minutes, as fgraph record push does, and the landing completes
the pull request in the same run. A policy that waits for a person or a build that failed is said
at once, with no wait. The clock and the wait are fakes the test moves itself; no test sleeps.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Completed, Policy, PolicyRefusedError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import under_agent
from tests.tracker.landing import BRANCH, LAND, UNCHECKED_WARNING, URL, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, 12, tzinfo=UTC)
HEAD = (
    f"pushed {BRANCH} to origin\nopened its pull request: {URL}\napproved its pull request\n"
    "its completion was refused by a policy of the repository: build must succeed\n"
)
DELETED = f"deleted {BRANCH} from origin\n"
BUILD = "S-0001 is not completed: the build the repository requires of its pull request"
STILL = f"{BUILD} has not succeeded yet -- run fgraph land S-0001 again once it has succeeded\n"
FAILED = f"{BUILD} failed -- run fgraph land S-0001 again once it has succeeded\n"
REVIEW = (
    "S-0001 is not completed: its pull request needs a review the repository requires"
    " -- run fgraph land S-0001 again once a reviewer has approved it\n"
)
OTHER = (
    "S-0001 is not completed: a policy of the repository holds its pull request"
    " -- run fgraph land S-0001 again once the policy is met\n"
)
COMPLETED = "completed its pull request\n"


@dataclass
class Clock:
    """A clock the waits move, each kept; what happens in the world during each wait is `then`."""

    at: datetime = START
    waits: list[float] = field(default_factory=list[float])
    then: Callable[[], object] = lambda: None

    def now(self) -> datetime:
        """The time the clock reads."""
        return self.at

    def wait(self, seconds: float) -> None:
        """Move the clock on by the seconds, keep the wait, and let the world move."""
        self.waits.append(seconds)
        self.at += timedelta(seconds=seconds)
        self.then()


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges a pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1"))


def land(checkout: Path, repo: FakeGit, tracker: FakeTracker, clock: Clock) -> Outcome:
    """Run fgraph land on the fakes, the clock and its wait given."""
    return fgraph_on_fake(
        LAND,
        checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
        now=clock.now,
        wait=clock.wait,
    )


def refused(tracker: FakeTracker, policy: Policy) -> None:
    """Make the tracker refuse each completion for a policy waiting for that."""
    tracker.refuses["complete"] = PolicyRefusedError("build must succeed", policy)


def landing(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker, policy: Policy, clock: Clock
) -> Outcome:
    """Land under approver agent while a policy refuses the completion."""
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    refused(tracker, policy)
    return land(checkout, repo, tracker, clock)


class TestTheBuildSucceedsWhileTheLandingWaits:
    @pytest.fixture
    def clock(self, tracker: FakeTracker) -> Clock:
        return Clock(then=lambda: tracker.refuses.clear() if len(tracker.calls) > 6 else None)

    @pytest.fixture
    def outcome(self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker, clock: Clock) -> Outcome:
        return landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)

    def test_one_run_completes_the_pull_request_and_lands_the_work_item(
        self, outcome: Outcome, repo: FakeGit
    ) -> None:
        at = repo.remote().heads["main"][:7]
        said = f"{HEAD}{COMPLETED}landed S-0001 at {at}\nrun: an action -> another\n{DELETED}"
        assert outcome == Outcome(0, said, UNCHECKED_WARNING)

    def test_it_reads_the_pull_request_every_10_s(self, outcome: Outcome, clock: Clock) -> None:
        assert set(clock.waits) == {10}


def test_a_build_that_passes_between_the_refusal_and_the_next_ask_lands_in_the_same_run(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock(then=tracker.refuses.clear)
    outcome = landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)
    at = repo.remote().heads["main"][:7]
    said = f"{HEAD}{COMPLETED}landed S-0001 at {at}\nrun: an action -> another\n{DELETED}"
    assert (outcome, clock.waits) == (Outcome(0, said, UNCHECKED_WARNING), [10])


def test_a_pull_request_merged_meanwhile_is_not_said_completed_by_the_run(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    def merged() -> None:
        tracker.pulls[0] = Completed(URL, repo.merge_on_origin(BRANCH, "Merge pr 1"))

    clock = Clock(then=merged)
    outcome = landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)
    at = repo.remote().heads["main"][:7]
    said = f"{HEAD}landed S-0001 at {at}\nrun: an action -> another\n{DELETED}"
    assert (outcome, clock.waits) == (Outcome(0, said, UNCHECKED_WARNING), [10])


def test_a_build_that_never_succeeds_ends_at_300_s_naming_the_build(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock()
    outcome = landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)
    assert (outcome, len(clock.waits)) == (Outcome(0, HEAD + STILL, ""), 29)


def test_it_waits_no_longer_than_300_s_of_the_clock(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock()
    clock.then = lambda: setattr(clock, "at", clock.at + timedelta(seconds=20))
    landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)
    assert clock.waits == [10] * 10


@pytest.mark.parametrize(
    ("policy", "line"),
    [(Policy.BUILD_FAILED, FAILED), (Policy.REVIEW, REVIEW), (Policy.OTHER, OTHER)],
)
def test_a_policy_no_wait_answers_is_said_at_once(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker, policy: Policy, line: str
) -> None:
    clock = Clock()
    outcome = landing(tmp_path, repo, tracker, policy, clock)
    assert (outcome, clock.waits) == (Outcome(0, HEAD + line, ""), [])


def test_a_build_that_fails_while_waiting_ends_the_wait(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    clock = Clock(then=lambda: refused(tracker, Policy.BUILD_FAILED))
    outcome = landing(tmp_path, repo, tracker, Policy.BUILD_PENDING, clock)
    assert (outcome, clock.waits) == (Outcome(0, HEAD + FAILED, ""), [10])


def test_a_run_cut_short_in_the_wait_is_taken_up_by_the_next_run(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    def cut() -> None:
        raise KeyboardInterrupt

    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    refused(tracker, Policy.BUILD_PENDING)
    with pytest.raises(KeyboardInterrupt):
        land(checkout, repo, tracker, Clock(then=cut))
    tracker.refuses.clear()
    again = land(checkout, repo, tracker, Clock())
    assert (again.status, len(tracker.asked)) == (0, 1)
