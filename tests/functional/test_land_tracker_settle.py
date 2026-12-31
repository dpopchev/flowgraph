"""The criterion of B-0172, its settle (decision B-0172#1): a queued completion merges later.

Under approver agent Azure DevOps answers a completion queued and merges the pull request a few
seconds after it. One fgraph land re-reads the pull request each second until it is merged,
bounded by 10 s of the clock and by 10 reads, and lands at the merge commit; past the bound it
says the completion is not yet merged and waits. The clock and the wait are fakes that the test
moves itself, so no test sleeps.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import under_agent
from tests.tracker.landing import BRANCH, LAND, UNCHECKED_WARNING, URL, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, 12, tzinfo=UTC)
WAITS = "S-0001 is not completed: it waits for the merge of its pull request"


@dataclass
class Clock:
    """A clock the waits move: now reads it, and each wait adds its seconds and is kept."""

    at: datetime = START
    waits: list[float] = field(default_factory=list)

    def now(self) -> datetime:
        """The time the clock reads."""
        return self.at

    def wait(self, seconds: float) -> None:
        """Move the clock on by the seconds given, keeping the wait."""
        self.waits.append(seconds)
        self.at += timedelta(seconds=seconds)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def clock() -> Clock:
    """The clock of the test, at its start."""
    return Clock()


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


def test_land_lands_once_the_completion_merges_a_queue_later(
    tmp_path: Path, repo: FakeGit, clock: Clock
) -> None:
    tracker = FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1"))
    tracker.lags = 3
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    outcome = land(checkout, repo, tracker, clock)
    at = repo.remote().heads["main"][:7]
    assert (outcome, clock.waits) == (
        Outcome(
            0,
            f"pushed {BRANCH} to origin\nopened its pull request: {URL}\n"
            f"approved its pull request\ncompleted its pull request\n"
            f"landed S-0001 at {at}\nrun: an action -> another\ndeleted {BRANCH} from origin\n",
            UNCHECKED_WARNING,
        ),
        [1, 1, 1],
    )


def test_land_waits_past_the_bound_for_a_completion_never_merged(
    tmp_path: Path, repo: FakeGit, clock: Clock
) -> None:
    tracker = FakeTracker()
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    outcome = land(checkout, repo, tracker, clock)
    waits = f"{WAITS} -- run fgraph land S-0001 again once it is merged\n"
    said = (
        f"pushed {BRANCH} to origin\nopened its pull request: {URL}\n"
        f"approved its pull request\ncompleted its pull request\n"
        f"its completion is not yet merged: the pull request {URL} is open\n"
    )
    assert (outcome, len(clock.waits)) == (Outcome(0, said + waits, ""), 9)
